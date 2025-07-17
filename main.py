from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QComboBox,
    QPushButton, QVBoxLayout, QHBoxLayout, QFormLayout, QScrollArea, QToolBar, QTextEdit
)
from PyQt6.QtGui import QFont, QIcon, QAction
from PyQt6.QtCore import Qt
import sys
import os
import speech_recognition as sr
import pyttsx3
import google.generativeai as genai
import fitz  # PyMuPDF
from PyQt6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsPixmapItem
from PyQt6.QtGui import QPixmap, QImage

# Initialize Gemini API
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-2.0-flash-lite")

# Initialize TTS engine
engine = pyttsx3.init()

def speak_text(text):
    engine.say(text)
    engine.runAndWait()

# Map chapters to their corresponding PDF files
chapter_file_map = {
    "Chapter 1: Electric Charges and Fields": "leph101.pdf",
    "Chapter 2: Electrostatic Potential and Capacitance": "leph102.pdf",
    "Chapter 3: Current Electricity": "leph103.pdf",
    "Chapter 4: Moving Charges and Magnetism": "leph104.pdf",
    "Chapter 5: Magnetism and Matter": "leph105.pdf",
    "Chapter 6: Electromagnetic Induction": "leph106.pdf",
    "Chapter 7: Alternating Current": "leph107.pdf",
    "Chapter 8: Electromagnetic Waves": "leph108.pdf"
}

class PhysicsCompanion(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Physics Companion")
        self.setFixedSize(600, 600)
        self.setStyleSheet("background-color: #f0f4fa;")
        self.setup_ui()

    def setup_ui(self):
        title_font = QFont("Segoe UI", 20, QFont.Weight.Bold)
        label_font = QFont("Segoe UI", 12)

        header = QLabel("\U0001F9EA Welcome to Physics Companion!")
        header.setFont(title_font)
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setStyleSheet("margin-bottom: 20px;")

        form_layout = QFormLayout()
        form_layout.setSpacing(15)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter your name")
        self.name_input.setFont(label_font)
        self.name_input.setStyleSheet(self.input_style())
        form_layout.addRow("Name:", self.name_input)

        self.grade_dropdown = QComboBox()
        self.grade_dropdown.addItem("12th Grade")
        self.grade_dropdown.setEnabled(False)
        self.grade_dropdown.setFont(label_font)
        self.grade_dropdown.setStyleSheet(self.dropdown_style())
        form_layout.addRow("Grade:", self.grade_dropdown)

        self.class_input = QLineEdit()
        self.class_input.setPlaceholderText("Enter your class or section")
        self.class_input.setFont(label_font)
        self.class_input.setStyleSheet(self.input_style())
        form_layout.addRow("Class/Section:", self.class_input)

        self.subject_label = QLabel("Physics")
        self.subject_label.setFont(label_font)
        form_layout.addRow("Subject:", self.subject_label)

        self.concept_dropdown = QComboBox()
        self.concept_dropdown.addItems(chapter_file_map.keys())
        self.concept_dropdown.setFont(label_font)
        self.concept_dropdown.setStyleSheet(self.dropdown_style())
        form_layout.addRow("Concept:", self.concept_dropdown)

        start_button = QPushButton("Start Learning")
        start_button.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        start_button.setCursor(Qt.CursorShape.PointingHandCursor)
        start_button.setStyleSheet(self.button_style())
        start_button.clicked.connect(self.start_learning)

        main_layout = QVBoxLayout()
        main_layout.addWidget(header)
        main_layout.addLayout(form_layout)
        main_layout.addSpacing(30)
        main_layout.addWidget(start_button, alignment=Qt.AlignmentFlag.AlignCenter)
        main_layout.setContentsMargins(40, 40, 40, 40)

        self.setLayout(main_layout)

    def input_style(self):
        return """
            QLineEdit {
                border: 2px solid #cccccc;
                border-radius: 10px;
                padding: 8px;
                background-color: #ffffff;
            }
            QLineEdit:focus {
                border: 2px solid #0078d7;
            }
        """

    def dropdown_style(self):
        return """
            QComboBox {
                border: 2px solid #cccccc;
                border-radius: 10px;
                padding: 6px;
                background-color: #ffffff;
            }
            QComboBox:disabled {
                background-color: #eeeeee;
                color: gray;
            }
        """

    def button_style(self):
        return """
            QPushButton {
                background-color: #0078d7;
                color: white;
                padding: 10px 25px;
                border-radius: 15px;
                border: none;
            }
            QPushButton:hover {
                background-color: #005bb5;
            }
        """

    def start_learning(self):
        chapter = self.concept_dropdown.currentText()
        pdf_filename = chapter_file_map.get(chapter)
        if not pdf_filename:
            print("Chapter PDF not found.")
            return

        self.show_chapter_window(chapter, pdf_filename)

    def show_chapter_window(self, title, pdf_path):
        self.chapter_window = QWidget()
        self.chapter_window.setWindowTitle(title)
        self.chapter_window.resize(1000, 700)

        main_layout = QHBoxLayout()

        # PDF Section
        left_layout = QVBoxLayout()

        pdf_view = QGraphicsView()
        pdf_scene = QGraphicsScene()
        pdf_view.setScene(pdf_scene)

        try:
            doc = fitz.open(pdf_path)
            for page_number in range(len(doc)):
                page = doc.load_page(page_number)
                pix = page.get_pixmap()
                qimg = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGBA8888)
                pixmap = QPixmap.fromImage(qimg)
                item = QGraphicsPixmapItem(pixmap)
                item.setFlags(QGraphicsPixmapItem.GraphicsItemFlag.ItemIsSelectable)
                pdf_scene.addItem(item)
        except Exception as e:
            error_label = QLabel(f"Failed to load PDF: {e}")
            left_layout.addWidget(error_label)
        else:
            left_layout.addWidget(pdf_view)

        # Chat Box Section
        right_layout = QVBoxLayout()
        right_layout.addWidget(QLabel("Chat box"))

        self.chat_area = QVBoxLayout()
        self.chat_area.setSpacing(10)
        chat_scroll = QScrollArea()
        chat_scroll.setWidgetResizable(True)
        chat_widget = QWidget()
        chat_widget.setLayout(self.chat_area)
        chat_scroll.setWidget(chat_widget)
        right_layout.addWidget(chat_scroll)

        input_row = QHBoxLayout()
        self.chat_input = QLineEdit()
        input_row.addWidget(self.chat_input)

        ask_button = QPushButton("Enter the question")
        ask_button.clicked.connect(self.send_question)
        input_row.addWidget(ask_button)

        voice_button = QPushButton("Speak")
        voice_button.clicked.connect(self.voice_input)
        input_row.addWidget(voice_button)

        right_layout.addLayout(input_row)

        main_layout.addLayout(left_layout, 2)
        main_layout.addLayout(right_layout, 1)

        self.chapter_window.setLayout(main_layout)
        self.chapter_window.show()

    def send_question(self):
        user_question = self.chat_input.text()
        if not user_question.strip():
            return

        self.display_message(user_question, is_user=True)
        self.chat_input.clear()

        try:
            response = model.generate_content(user_question)
            answer = response.text.strip()
        except Exception as e:
            answer = f"Error: {str(e)}"

        self.display_message(answer, is_user=False)

    def voice_input(self):
        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            try:
                audio = recognizer.listen(source, timeout=5)
                query = recognizer.recognize_google(audio)
                self.chat_input.setText(query)
                self.send_question()
            except Exception as e:
                self.display_message("Could not understand audio", is_user=False)

    def display_message(self, text, is_user=True):
        container = QHBoxLayout()
        label = QLabel(text)
        label.setWordWrap(True)
        label.setStyleSheet("background-color: #ffffff; padding: 8px; border-radius: 10px;")

        if is_user:
            container.addStretch()
            container.addWidget(label)
        else:
            container.addWidget(label)
            speak_btn = QPushButton("🔊")
            speak_btn.setFixedSize(30, 30)
            speak_btn.clicked.connect(lambda _, t=text: speak_text(t))
            container.addWidget(speak_btn)
            container.addStretch()

        self.chat_area.addLayout(container)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PhysicsCompanion()
    window.show()
    sys.exit(app.exec())
