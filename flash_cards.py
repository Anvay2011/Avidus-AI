import sys
import os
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

import fitz  # PyMuPDF
from fpdf import FPDF

import google.generativeai as genai

# =============== Gemini API Setup ===============
genai.configure(api_key="YOUR_GEMINI_API_KEY")
model = genai.GenerativeModel("gemini-2.0-flash-lite")

# =============== PDF Text Extraction with fitz (PyMuPDF) ===============
def extract_text_from_pdf(pdf_path):
    text = ""
    doc = fitz.open(pdf_path)
    for page in doc:
        text += page.get_text()
    return text

# =============== Improved Flashcard Parser ===============
def parse_flashcards(text):
    pattern = r"Question:\s*(.*?)\s*Answer:\s*(.*?)(?=Question:|$)"
    matches = re.findall(pattern, text, re.DOTALL | re.IGNORECASE)
    flashcards = [(q.strip(), a.strip()) for q, a in matches]
    return flashcards[:10]  # ✅ Take up to 10

# =============== Create Flashcards PDF ===============
def create_flashcard_pdf(flashcards, output_path):
    pdf = FPDF(format='A4')
    pdf.add_font("DejaVu", "", "DejaVuSans.ttf", uni=True)
    pdf.add_font("DejaVu", "", "DejaVuSans-Bold.ttf", uni=True)

    width, height = 210, 297  # A4 in mm
    box_height = height / 4   # 4 per page

    # Questions pages
    pdf.add_page()
    for i, (question, _) in enumerate(flashcards):
        y_position = (i % 4) * box_height
        if i > 0 and i % 4 == 0:
            pdf.add_page()
        pdf.set_xy(10, y_position + 10)
        pdf.set_font("DejaVu", "", 14)
        pdf.multi_cell(w=190, h=10, txt=f"Q{i + 1}: {question}", border=1)

    # Answers pages
    pdf.add_page()
    for i, (_, answer) in enumerate(flashcards):
        y_position = (i % 4) * box_height
        if i > 0 and i % 4 == 0:
            pdf.add_page()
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

        self.info_label = QLabel("This app will generate 10 flashcards automatically.")
        self.layout.addWidget(self.info_label)

        # New buttons: Home and Quiz
        self.home_button = QPushButton("🏠 Home")
        self.home_button.clicked.connect(lambda: self.handle_nav("Home"))
        self.layout.addWidget(self.home_button)

        self.quiz_button = QPushButton("📝 Quiz")
        self.quiz_button.clicked.connect(lambda: self.handle_nav("Quiz"))
        self.layout.addWidget(self.quiz_button)

        self.generate_button = QPushButton("⚡ Generate Flashcards")
        self.generate_button.clicked.connect(self.generate_flashcards)
        self.layout.addWidget(self.generate_button)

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

    def handle_nav(self, name):
        print(f"{name} button pressed")

    def generate_flashcards(self):
        pdf_path = os.path.join(os.getcwd(), "leph101.pdf")

        if not os.path.isfile(pdf_path):
            QMessageBox.critical(
                self, "Error", f"'leph101.pdf' not found in:\n{os.getcwd()}"
            )
            return

        self.loading_label.setText("⏳ Generating flashcards, please wait...")
        QApplication.processEvents()

        try:
            text = extract_text_from_pdf(pdf_path)

            prompt = (
                "You are a helpful flashcard generator.\n"
                "Generate EXACTLY 10 flashcards.\n"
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
