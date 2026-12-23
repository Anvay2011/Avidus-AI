import pymupdf
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QHBoxLayout, QLabel, QPushButton, QScrollArea, QTextEdit, QVBoxLayout, QWidget
)

from gemini_client import ask_gemini
from speech import listen_for_question, speak_text
from textbook import pdf_path
from ui.worker import Worker

class ChapterViewer(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.setWindowTitle("Chapter Viewer")
        self.resize(1200, 800)
        self.pdf_text = ""
        self.reading_aloud = False
        self.setup_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout()
        self.home_btn = QPushButton("Home")
        self.quiz_btn = QPushButton("Quiz")
        self.flashcards_btn = QPushButton("Flashcards")
        self.home_btn.setFixedSize(80, 30)
        self.quiz_btn.setFixedSize(80, 30)
        self.flashcards_btn.setFixedSize(100, 30)
        self.home_btn.clicked.connect(lambda: self.main_window.switch_page("home"))
        self.quiz_btn.clicked.connect(lambda: self.main_window.switch_page("quiz"))
        self.flashcards_btn.clicked.connect(lambda: self.main_window.switch_page("flashcards"))
        self.button_layout = QHBoxLayout()
        self.button_layout.setContentsMargins(0, 0, 0, 0)
        self.button_layout.setSpacing(10)
        self.button_layout.addStretch()
        self.button_layout.addWidget(self.home_btn)
        self.button_layout.addWidget(self.quiz_btn)
        self.button_layout.addWidget(self.flashcards_btn)
        self.button_widget = QWidget()
        self.button_widget.setStyleSheet("background-color: white;")
        self.button_widget.setLayout(self.button_layout)
        button_layout_wrapper = QHBoxLayout()
        button_layout_wrapper.setContentsMargins(0, 0, 0, 0)
        button_layout_wrapper.addWidget(self.button_widget)
        main_layout.addLayout(button_layout_wrapper)
        outer_layout = QHBoxLayout()
        outer_layout.setSpacing(0)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("background-color: white;")
        content_widget = QWidget()
        content_layout = QVBoxLayout()
        content_layout.setSpacing(10)
        content_layout.setContentsMargins(0, 0, 0, 0)
        try:
            doc = pymupdf.open(pdf_path(self.main_window.selected_pdf))
            for i, page in enumerate(doc):
                text = page.get_text()
                self.pdf_text += text + "\n"
                zoom = 1.0
                mat = pymupdf.Matrix(zoom, zoom)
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
        chat_layout = QVBoxLayout()
        chat_layout.setSpacing(10)
        self.chat_area = QVBoxLayout()
        chat_scroll = QScrollArea()
        chat_container = QWidget()
        chat_container.setLayout(self.chat_area)
        chat_scroll.setWidgetResizable(True)
        chat_scroll.setWidget(chat_container)
        chat_layout.addWidget(chat_scroll)
        input_row_layout = QHBoxLayout()
        self.input_field = QTextEdit()
        self.input_field.setPlaceholderText("Enter the question")
        self.input_field.setMinimumHeight(50)
        self.input_field.setMaximumHeight(80)
        self.input_field.setFixedWidth(400)
        self.input_field.keyPressEvent = self.handle_key_press
        self.speak_btn = QPushButton("Speak")
        self.speak_btn.setFixedSize(80, 30)
        self.speak_btn.clicked.connect(self.speak_question)
        input_row_layout.addWidget(self.input_field)
        input_row_layout.addWidget(self.speak_btn)
        chat_layout.addLayout(input_row_layout)
        outer_layout.addWidget(scroll_area, 3)
        outer_layout.addLayout(chat_layout, 2)
        main_layout.addLayout(outer_layout)
        self.setLayout(main_layout)

    def handle_key_press(self, event):
        if event.key() == Qt.Key.Key_Return and not event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.ask_question()
        else:
            QTextEdit.keyPressEvent(self.input_field, event)

    def ask_question(self):
        question = self.input_field.toPlainText().strip()
        if question:
            self.display_message(question, is_user=True)
            self.input_field.clear()
            full_prompt = f"Answer the following question based only on the content of this textbook chapter:\n\n{self.pdf_text}\n\nQuestion: {question}\n\nAnswer in under 100 words and include relevant formulas or examples if needed."
            Worker(lambda: ask_gemini(full_prompt), self.show_answer, self.show_error)

    def show_answer(self, answer):
        self.display_message(answer.strip().replace("*", ""), is_user=False)

    def show_error(self, message):
        self.display_message(f"❌ {message}", is_user=False)

    def speak_question(self):
        self.speak_btn.setEnabled(False)
        self.speak_btn.setText("Listening")
        Worker(listen_for_question, self.use_spoken_question, self.speech_failed)

    def use_spoken_question(self, text):
        self.reset_speak_button()
        self.input_field.setText(text)
        self.ask_question()

    def speech_failed(self, message):
        self.reset_speak_button()
        print("❌ Speech recognition error:", message)
        self.display_message("Speech recognition failed. Check that a microphone and PyAudio are available.", is_user=False)

    def reset_speak_button(self):
        self.speak_btn.setEnabled(True)
        self.speak_btn.setText("Speak")

    def read_aloud(self, text):
        if self.reading_aloud:
            return  # one answer at a time
        self.reading_aloud = True
        Worker(lambda: speak_text(text), self.reading_done, self.reading_failed)

    def reading_done(self, _):
        self.reading_aloud = False

    def reading_failed(self, message):
        self.reading_aloud = False
        self.show_error(f"Read-aloud isn't available: {message}")

    def display_message(self, text, is_user):
        msg_box = QHBoxLayout()
        label = QLabel(text)
        label.setWordWrap(True)
        label.setMaximumWidth(400)
        label.setStyleSheet(
            "background-color: #DCF8C6; border-radius: 10px; padding: 10px;"
            if is_user else
            "background-color: #E4E6EB; border-radius: 10px; padding: 10px;"
        )
        if not is_user:
            speak_btn = QPushButton("🔊")
            speak_btn.setFixedSize(30, 30)
            speak_btn.clicked.connect(lambda _, t=text: self.read_aloud(t))
            msg_box.addWidget(speak_btn)
        msg_box.addWidget(label)
        msg_box.setAlignment(Qt.AlignmentFlag.AlignRight if is_user else Qt.AlignmentFlag.AlignLeft)
        self.chat_area.addLayout(msg_box)
