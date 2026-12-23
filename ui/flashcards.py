import os
import re

from fpdf import FPDF
from PyQt6.QtWidgets import (
    QFileDialog, QLabel, QMessageBox, QPushButton, QScrollArea, QTextEdit, QVBoxLayout, QWidget
)

from gemini_client import ask_gemini
from textbook import APP_DIR, extract_text_from_pdf, pdf_path
from ui.worker import Worker

def parse_flashcards(text):
    pattern = r"Question:\s*(.*?)\s*Answer:\s*(.*?)(?=Question:|$)"
    matches = re.findall(pattern, text, re.DOTALL | re.IGNORECASE)
    flashcards = [(q.strip(), a.strip()) for q, a in matches]
    return flashcards[:10]

class FlashcardGenerator(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.setWindowTitle("📝 Notes & Flashcards")
        self.resize(800, 600)
        self.notes_text = ""
        self.flashcards = []
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        self.info_label = QLabel("Click Generate to create notes and flashcards.")
        layout.addWidget(self.info_label)

        self.generate_button = QPushButton("⚡ Generate Notes & Flashcards")
        self.generate_button.clicked.connect(self.generate_content)
        layout.addWidget(self.generate_button)

        self.home_button = QPushButton("🏠 Home")
        self.home_button.clicked.connect(lambda: self.main_window.switch_page("home"))
        layout.addWidget(self.home_button)

        self.loading_label = QLabel("")
        layout.addWidget(self.loading_label)

        self.notes_display = QTextEdit()
        self.notes_display.setReadOnly(True)
        layout.addWidget(self.notes_display)

        self.flashcard_area = QScrollArea()
        self.flashcard_widget = QWidget()
        self.flashcard_layout = QVBoxLayout(self.flashcard_widget)
        self.flashcard_area.setWidgetResizable(True)
        self.flashcard_area.setWidget(self.flashcard_widget)
        layout.addWidget(self.flashcard_area)

        self.save_pdf_button = QPushButton("💾 Save Notes + Flashcards PDF")
        self.save_pdf_button.clicked.connect(self.save_pdf)
        self.save_pdf_button.setEnabled(False)
        layout.addWidget(self.save_pdf_button)

    def generate_content(self):
        path = pdf_path(self.main_window.selected_pdf)
        if not os.path.isfile(path):
            QMessageBox.critical(self, "Error", f"'{self.main_window.selected_pdf}' not found.")
            return

        self.loading_label.setText("⏳ Generating, please wait...")
        self.generate_button.setEnabled(False)
        Worker(lambda: self.write_notes_and_flashcards(path), self.show_content, self.show_error)

    @staticmethod
    def write_notes_and_flashcards(path):
        text = extract_text_from_pdf(path)

        notes = ask_gemini(f"""
        You are a helpful study assistant. Generate structured, concise notes based on the following:

        Text:
        {text}
        """)

        flashcards = ask_gemini(
            "You are a helpful flashcard generator. Generate EXACTLY 10 flashcards.\n"
            "Each must be in this format:\n"
            "Question: [your question]\n"
            "Answer: [your answer]\n"
            "Do NOT include any extra text, headers, or explanations.\n\n"
            f"Text:\n{text}"
        )
        return notes.strip().replace("#", "").replace("**", ""), parse_flashcards(flashcards)

    def show_content(self, content):
        self.notes_text, self.flashcards = content
        self.notes_display.setText(self.notes_text)
        self.display_flashcards()
        self.save_pdf_button.setEnabled(bool(self.flashcards))
        self.finish_loading()

    def show_error(self, message):
        self.finish_loading()
        QMessageBox.critical(self, "Error", message)

    def finish_loading(self):
        self.loading_label.setText("")
        self.generate_button.setEnabled(True)

    def display_flashcards(self):
        for i in reversed(range(self.flashcard_layout.count())):
            widget = self.flashcard_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        for q, a in self.flashcards:
            q_label = QLabel(f"Q: {q}")
            a_label = QLabel(f"A: {a}")
            q_label.setStyleSheet("font-weight: bold; margin-bottom: 5px;")
            card = QWidget()
            card_layout = QVBoxLayout()
            card_layout.addWidget(q_label)
            card_layout.addWidget(a_label)
            card.setLayout(card_layout)
            card.setStyleSheet("""
                background: white;
                border: 1px solid #ccc;
                padding: 10px;
                border-radius: 6px;
                margin-bottom: 10px;
            """)
            self.flashcard_layout.addWidget(card)

    def save_pdf(self):
        output_path, _ = QFileDialog.getSaveFileName(self, "Save PDF", "notes_flashcards.pdf", "PDF Files (*.pdf)")
        if not output_path:
            return

        try:
            pdf = FPDF(format='A4')
            pdf.add_font("DejaVu", "", os.path.join(APP_DIR, "DejaVuSans.ttf"))
            pdf.add_font("DejaVu", "B", os.path.join(APP_DIR, "DejaVuSans-Bold.ttf"))
            next_line = {"new_x": "LMARGIN", "new_y": "NEXT"}
            pdf.set_font("DejaVu", size=12)
            pdf.add_page()
            pdf.multi_cell(0, 10, self.notes_text, **next_line)

            for i, (q, a) in enumerate(self.flashcards):
                pdf.ln(5)
                pdf.set_font("DejaVu", style="B", size=12)
                pdf.multi_cell(0, 10, f"Q{i+1}: {q}", **next_line)
                pdf.set_font("DejaVu", style="", size=12)
                pdf.multi_cell(0, 10, f"A{i+1}: {a}", **next_line)

            pdf.output(output_path)
            QMessageBox.information(self, "Saved", f"PDF saved to:\n{output_path}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))
