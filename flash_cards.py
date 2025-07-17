import sys
import os
import uuid
import re

from PyQt6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QScrollArea
)
from PyQt6.QtCore import Qt

from PyPDF2 import PdfReader
from fpdf import FPDF

import google.generativeai as genai

# =============== Gemini API Setup ===============
genai.configure(api_key="YOUR_GEMINI_API_KEY")
model = genai.GenerativeModel("gemini-2.0-flash-lite")

# =============== PDF Text Extraction ===============
def extract_text_from_pdf(pdf_path):
    reader = PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text

# =============== Improved Flashcard Parser ===============
def parse_flashcards(text):
    pattern = r"Question:\s*(.*?)\s*Answer:\s*(.*?)(?=Question:|$)"
    matches = re.findall(pattern, text, re.DOTALL | re.IGNORECASE)
    flashcards = [(q.strip(), a.strip()) for q, a in matches]
    return flashcards[:4]

# =============== Create Flashcards PDF ===============
def create_flashcard_pdf(flashcards, output_path):
    pdf = FPDF(format='A4')
    pdf.add_font("DejaVu", "", "DejaVuSans.ttf", uni=True)
    pdf.add_font("DejaVu", "B", "DejaVuSans-Bold.ttf", uni=True)

    width, height = 210, 297  # A4 size in mm
    box_height = height / 4   # 4 flashcards per page

    # Page 1: Questions
    pdf.add_page()
    for i, (question, _) in enumerate(flashcards):
        y_position = i * box_height
        pdf.set_xy(10, y_position + 10)
        pdf.set_font("DejaVu", "", 14)
        pdf.multi_cell(w=190, h=10, txt=f"Q{i + 1}: {question}", border=1)

    # Page 2: Answers
    pdf.add_page()
    for i, (_, answer) in enumerate(flashcards):
        y_position = i * box_height
        pdf.set_xy(10, y_position + 10)
        pdf.set_font("DejaVu", "", 12)
        pdf.multi_cell(w=190, h=10, txt=f"A{i + 1}: {answer}", border=1)

    pdf.output(output_path)

# =============== PyQt6 Application ===============
class FlashcardGenerator(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("📘 Flashcard Generator")
        self.resize(600, 600)

        self.flashcards = []

        self.setup_ui()

    def setup_ui(self):
        self.layout = QVBoxLayout(self)

        self.info_label = QLabel("Select a PDF to generate flashcards:")
        self.layout.addWidget(self.info_label)

        self.select_button = QPushButton("📂 Select PDF")
        self.select_button.clicked.connect(self.select_pdf)
        self.layout.addWidget(self.select_button)

        self.loading_label = QLabel("")
        self.layout.addWidget(self.loading_label)

        self.scroll_area = QScrollArea()
        self.flashcard_container = QWidget()
        self.flashcard_layout = QVBoxLayout(self.flashcard_container)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setWidget(self.flashcard_container)
        self.layout.addWidget(self.scroll_area)

        self.save_button = QPushButton("💾 Save Flashcards PDF")
        self.save_button.clicked.connect(self.save_flashcards_pdf)
        self.save_button.setEnabled(False)
        self.layout.addWidget(self.save_button)

    def select_pdf(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open PDF", "", "PDF Files (*.pdf)"
        )
        if file_path:
            self.generate_flashcards(file_path)

    def generate_flashcards(self, file_path):
        self.loading_label.setText("⏳ Generating flashcards, please wait...")
        QApplication.processEvents()

        try:
            text = extract_text_from_pdf(file_path)

            prompt = (
                "You are a helpful flashcard generator.\n"
                "Generate EXACTLY 4 flashcards.\n"
                "Each must be in this format:\n"
                "Question: [your question]\n"
                "Answer: [your answer]\n"
                "Do NOT include any extra text, headers, or explanations.\n\n"
                f"Text:\n{text}"
            )

            response = model.generate_content(prompt)

            # Debug: show Gemini raw output
            print("===== Gemini Raw Response =====")
            print(response.text)
            print("===============================")

            self.flashcards = parse_flashcards(response.text)

            self.display_flashcards()

            if self.flashcards:
                self.save_button.setEnabled(True)
            else:
                QMessageBox.warning(
                    self, "No Flashcards",
                    "No flashcards were generated.\nCheck the raw response in your terminal."
                )
                self.save_button.setEnabled(False)

        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))
            self.save_button.setEnabled(False)

        finally:
            self.loading_label.setText("")

    def display_flashcards(self):
        # Clear previous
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

            card.setStyleSheet(
                """
                background: white;
                border: 1px solid #ccc;
                padding: 10px;
                border-radius: 6px;
                margin-bottom: 10px;
                """
            )

            self.flashcard_layout.addWidget(card)

    def save_flashcards_pdf(self):
        output_path, _ = QFileDialog.getSaveFileName(
            self, "Save Flashcards PDF", "flashcards.pdf", "PDF Files (*.pdf)"
        )
        if output_path:
            try:
                create_flashcard_pdf(self.flashcards, output_path)
                QMessageBox.information(
                    self, "Success", f"Flashcards PDF saved to:\n{output_path}"
                )
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))


# =============== Run the App ===============
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = FlashcardGenerator()
    window.show()
    sys.exit(app.exec())
