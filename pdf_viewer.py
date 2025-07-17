# chapter_viewer.py
import sys
import fitz  # PyMuPDF
import google.generativeai as genai
import speech_recognition as sr
import pyttsx3

from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QScrollArea,
    QLineEdit, QHBoxLayout, QTextEdit, QPushButton
)
from PyQt6.QtGui import QPixmap, QImage
from PyQt6.QtCore import Qt

# Configure Gemini API
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-2.0-flash-lite")

# Text-to-speech engine
engine = pyttsx3.init()
def speak_text(text):
    engine.say(text)
    engine.runAndWait()

class ChapterViewer(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Chapter 1: Electric Charges and Fields")
        self.resize(1200, 800)
        self.pdf_text = ""
        self.setup_ui("leph101.pdf")

    def setup_ui(self, pdf_path):
        outer_layout = QHBoxLayout()
        outer_layout.setSpacing(0)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        # Left: PDF Display
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("background-color: white;")

        content_widget = QWidget()
        content_layout = QVBoxLayout()
        content_layout.setSpacing(10)
        content_layout.setContentsMargins(0, 0, 0, 0)

        try:
            doc = fitz.open(pdf_path)
            for i, page in enumerate(doc):
                text = page.get_text()
                self.pdf_text += text + "\n"

                zoom = 1.0
                mat = fitz.Matrix(zoom, zoom)
                pix = page.get_pixmap(matrix=mat)
                img_bytes = pix.tobytes("png")
                image = QImage.fromData(img_bytes, "PNG")

                label = QLabel()
                label.setPixmap(QPixmap.fromImage(image))
                label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
                content_layout.addWidget(label)

        except Exception as e:
            error_label = QLabel(f"❌ Error loading PDF: {e}")
            error_label.setStyleSheet("color: red;")
            content_layout.addWidget(error_label)

        content_widget.setLayout(content_layout)
        scroll_area.setWidget(content_widget)

        # Right: Chat Box
        chat_layout = QVBoxLayout()
        chat_layout.setSpacing(10)

        self.chat_area = QVBoxLayout()
        chat_scroll = QScrollArea()
        chat_container = QWidget()
        chat_container.setLayout(self.chat_area)
        chat_scroll.setWidgetResizable(True)
        chat_scroll.setWidget(chat_container)
        chat_layout.addWidget(chat_scroll)

        input_layout = QHBoxLayout()
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Enter the question")
        self.input_field.returnPressed.connect(self.ask_question)  # Use Enter key
        self.input_field.setMinimumHeight(50)
        input_layout.addWidget(self.input_field)

        speak_btn = QPushButton("Speak")
        speak_btn.clicked.connect(self.speak_question)
        input_layout.addWidget(speak_btn)

        chat_layout.addLayout(input_layout)

        outer_layout.addWidget(scroll_area, 3)
        outer_layout.addLayout(chat_layout, 2)
        self.setLayout(outer_layout)

    def ask_question(self):
        question = self.input_field.text().strip()
        if question:
            self.display_message(question, is_user=True)
            self.input_field.clear()
            full_prompt = f"Answer the following question based only on the content of this textbook chapter:\n\n{self.pdf_text}\n\nQuestion: {question}\n\nAnswer in under 100 words and include relevant formulas or examples if needed."
            response = model.generate_content(full_prompt)
            answer = response.text.strip().replace("*", "")
            self.display_message(answer, is_user=False)

    def speak_question(self):
        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            try:
                audio = recognizer.listen(source, timeout=5)
                text = recognizer.recognize_google(audio)
                self.input_field.setText(text)
                self.ask_question()
            except Exception as e:
                self.display_message("Speech recognition failed.", is_user=False)

    def display_message(self, text, is_user):
        msg_box = QHBoxLayout()
        label = QLabel(text)
        label.setWordWrap(True)
        label.setMaximumWidth(350)
        label.setStyleSheet(
            "background-color: #DCF8C6; border-radius: 10px; padding: 10px;"
            if is_user else
            "background-color: #E4E6EB; border-radius: 10px; padding: 10px;"
        )

        if not is_user:
            speak_btn = QPushButton("🔊")
            speak_btn.setFixedSize(30, 30)
            speak_btn.clicked.connect(lambda _, t=text: speak_text(t))
            msg_box.addWidget(speak_btn)

        msg_box.addWidget(label)
        msg_box.setAlignment(Qt.AlignmentFlag.AlignRight if is_user else Qt.AlignmentFlag.AlignLeft)
        self.chat_area.addLayout(msg_box)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    viewer = ChapterViewer()
    viewer.show()
    sys.exit(app.exec())
