import json
import os
import re
import sys

import pymupdf
import pyttsx3
import speech_recognition as sr
from dotenv import load_dotenv
from fpdf import FPDF
from google import genai
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QComboBox, QPushButton, QVBoxLayout, QFormLayout, QHBoxLayout, QTextEdit, QScrollArea, QFileDialog, QMessageBox, QStackedWidget, QStyleFactory, QProgressBar, QStackedLayout, QSizePolicy
)
from PyQt6.QtGui import QFont, QPixmap, QImage
from PyQt6.QtCore import Qt, QThread, pyqtSignal

APP_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(APP_DIR, ".env"))

# =============== Gemini ===============
GEMINI_MODEL = "gemini-3.5-flash-lite"

def ask_gemini(prompt):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Add your GEMINI_API_KEY to the .env file first (see the README).")
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
    if not response.text:
        raise RuntimeError("Gemini sent back an empty answer. Please try again.")
    return response.text

class Worker(QThread):
    """Runs slow work in the background so the window doesn't freeze."""
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)
    running = set()  # keeps a worker alive if its page is closed before it ends

    def __init__(self, work, on_success, on_failure):
        super().__init__()
        self.work = work
        self.succeeded.connect(on_success)
        self.failed.connect(on_failure)
        self.finished.connect(self.forget)
        Worker.running.add(self)
        self.start()

    def run(self):
        try:
            self.succeeded.emit(self.work())
        except Exception as e:
            self.failed.emit(str(e))

    def forget(self):
        Worker.running.discard(self)

# =============== Home Page ===============
chapter_file_map = {
    "Chapter 1: Electric Charges and Fields": "leph101.pdf",
    "Chapter 2: Electrostatic Potential and Capacitance": "leph102.pdf",
    "Chapter 3: Current Electricity": "leph103.pdf",
    "Chapter 4: Moving Charges and Magnetism": "leph104.pdf",
    "Chapter 5: Magnetism and Matter": "leph105.pdf",
    "Chapter 6: Electromagnetic Induction": "leph106.pdf",
    "Chapter 7: Alternating Current": "leph107.pdf",
    "Chapter 8: Electromagnetic Waves": "leph108.pdf",
    "Chapter 9: Ray Optics and Optical Instruments":"leph201.pdf",
    "Chapter 10: Wave Optics": "leph202.pdf",
    "Chapter 11: Dual Nature of Radiation and Matter":"leph203.pdf",
    "Chapter 12: Atoms":"leph204.pdf",
    "Chapter 13: Nuclei":"leph205.pdf",
    "Chapter 14: Semiconductor Electronics":"leph206.pdf"
}

class HomePage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.setWindowTitle("Avidus.ai")
        self.setFixedSize(1000, 600)
        self.setStyleSheet("background-color: #f0f4fa;")
        self.setup_ui()

    def setup_ui(self):
        title_font = QFont("Segoe UI", 20, QFont.Weight.Bold)
        label_font = QFont("Segoe UI", 12)

        header = QLabel("\U0001F9EA Welcome to Avidus.ai")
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
        pdf_file = chapter_file_map[chapter]
        self.main_window.selected_pdf = pdf_file
        self.main_window.switch_page("pdf_viewer")

# =============== Flashcard Generator ===============
def extract_text_from_pdf(pdf_path):
    text = ""
    doc = pymupdf.open(pdf_path)
    for page in doc:
        text += page.get_text()
    return text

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
        pdf_path = os.path.join(APP_DIR, self.main_window.selected_pdf)
        if not os.path.isfile(pdf_path):
            QMessageBox.critical(self, "Error", f"'{self.main_window.selected_pdf}' not found.")
            return

        self.loading_label.setText("⏳ Generating, please wait...")
        self.generate_button.setEnabled(False)
        Worker(lambda: self.write_notes_and_flashcards(pdf_path), self.show_content, self.show_error)

    @staticmethod
    def write_notes_and_flashcards(pdf_path):
        text = extract_text_from_pdf(pdf_path)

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

# =============== PDF Viewer ===============
def speak_text(text):
    engine = pyttsx3.init()
    engine.say(text)
    engine.runAndWait()

def listen_for_question():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        audio = recognizer.listen(source, timeout=5, phrase_time_limit=20)
    return recognizer.recognize_google(audio)

class ChapterViewer(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.setWindowTitle("Chapter Viewer")
        self.resize(1200, 800)
        self.pdf_text = ""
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
            pdf_path = os.path.join(APP_DIR, self.main_window.selected_pdf)
            doc = pymupdf.open(pdf_path)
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
        try:
            speak_text(text)
        except Exception as e:
            self.show_error(f"Read-aloud isn't available: {e}")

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

# =============== Quiz ===============
def write_quiz(pdf_path):
    prompt = (
        "Generate exactly 10 multiple choice questions from the text below.\n"
        "Cover the whole text, not only its beginning.\n"
        "Respond ONLY with a valid JSON array as shown. No explanation, no markdown.\n\n"
        "[\n"
        "  {\n"
        "    \"question\": \"<question text>\",\n"
        "    \"options\": [\"Option A\", \"Option B\", \"Option C\", \"Option D\"],\n"
        "    \"answer\": \"A\",\n"
        "    \"explanation\": \"<short explanation under 100 words>\"\n"
        "  },\n"
        "  ...\n"
        "]\n\n"
        f"TEXT:\n{extract_text_from_pdf(pdf_path)}"
    )
    questions = parse_questions(ask_gemini(prompt))
    if not questions:
        raise RuntimeError("Gemini's questions could not be read. Please try again.")
    return questions

def parse_questions(text):
    json_match = re.search(r'\[.*\]', text, re.DOTALL)
    if not json_match:
        return []
    questions = []
    for item in json.loads(json_match.group(0)):
        options = item.get("options", [])
        correct = str(item.get("answer", "")).strip().upper()[:1]
        if len(options) != 4 or correct not in ("A", "B", "C", "D"):
            continue  # a question that can't be shown or scored
        questions.append({
            "question": item.get("question", ""),
            "options": options,
            "correct": correct,
            "explanation": item.get("explanation", "")
        })
    return questions[:10]

class QuizApp(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.setWindowTitle("Quiz")
        self.setGeometry(200, 100, 900, 600)

        self.current_question_index = 0
        self.questions = []
        self.correct_answers = 0
        self.wrong_answers = 0

        self.stacked_layout = QStackedLayout()
        self.start_screen = QWidget()
        self.quiz_screen = QWidget()

        self.setup_start_screen()
        self.setup_quiz_screen()

        self.stacked_layout.addWidget(self.start_screen)
        self.stacked_layout.addWidget(self.quiz_screen)
        self.setLayout(self.stacked_layout)

    def setup_start_screen(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(80, 60, 80, 60)

        title = QLabel("🧠 Welcome to the Gemini Quiz")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))

        self.start_button = QPushButton("🚀 Start Quiz")
        self.start_button.setStyleSheet(self.button_style())
        self.start_button.setFixedHeight(50)
        self.start_button.clicked.connect(self.start_quiz)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)

        # Home and Textbook buttons for the start screen
        home_button = QPushButton("🏠 Home")
        home_button.setStyleSheet(self.button_style("#2196F3", "#1976D2"))
        home_button.setFixedHeight(40)
        home_button.clicked.connect(lambda: self.main_window.switch_page("home"))
        textbook_button = QPushButton("📖 Textbook")
        textbook_button.setStyleSheet(self.button_style("#FF9800", "#F57C00"))
        textbook_button.setFixedHeight(40)
        textbook_button.clicked.connect(lambda: self.main_window.switch_page("pdf_viewer"))
        bottom_buttons_layout = QHBoxLayout()
        bottom_buttons_layout.addWidget(home_button)
        bottom_buttons_layout.addWidget(textbook_button)

        layout.addStretch()
        layout.addWidget(title)
        layout.addSpacing(30)
        layout.addWidget(self.start_button, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addSpacing(20)
        layout.addWidget(self.progress_bar)
        layout.addSpacing(20)
        layout.addLayout(bottom_buttons_layout)
        layout.addStretch()

        self.start_screen.setLayout(layout)

    def setup_quiz_screen(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(60, 40, 60, 40)
        layout.setSpacing(20)

        self.progress_label = QLabel("")
        self.progress_label.setFont(QFont("Segoe UI", 14))
        layout.addWidget(self.progress_label)

        self.question_label = QLabel("")
        self.question_label.setWordWrap(True)
        self.question_label.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        self.question_label.setStyleSheet("background-color: #f5f5f5; padding: 20px; border-radius: 10px;")
        layout.addWidget(self.question_label)

        self.option_buttons = [QPushButton() for _ in range(4)]
        options_layout = QVBoxLayout()
        for btn in self.option_buttons:
            btn.setFont(QFont("Segoe UI", 14))
            btn.setStyleSheet(self.button_style())
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.setFixedHeight(50)
            btn.clicked.connect(self.handle_option_click)
            btn.setEnabled(False)
            options_layout.addWidget(btn)

        layout.addLayout(options_layout)

        self.explanation_label = QLabel("")
        self.explanation_label.setWordWrap(True)
        self.explanation_label.setFont(QFont("Segoe UI", 13))
        layout.addWidget(self.explanation_label)

        self.next_button = QPushButton("Next ➡️")
        self.next_button.setFont(QFont("Segoe UI", 13))
        self.next_button.setFixedHeight(40)
        self.next_button.setStyleSheet(self.button_style("#4CAF50", "#388E3C"))
        self.next_button.setEnabled(False)
        self.next_button.clicked.connect(self.next_question)
        layout.addWidget(self.next_button, alignment=Qt.AlignmentFlag.AlignRight)

        self.quiz_screen.setLayout(layout)

    def start_quiz(self):
        pdf_path = os.path.join(APP_DIR, self.main_window.selected_pdf)
        self.start_button.setEnabled(False)
        self.progress_bar.setVisible(True)
        Worker(lambda: write_quiz(pdf_path), self.show_quiz, self.show_error)

    def show_quiz(self, questions):
        self.questions = questions
        self.correct_answers = 0
        self.wrong_answers = 0
        self.current_question_index = 0
        self.finish_loading()
        self.stacked_layout.setCurrentWidget(self.quiz_screen)
        self.display_question()

    def show_error(self, message):
        self.finish_loading()
        QMessageBox.critical(self, "Quiz", f"The quiz could not be made.\n\n{message}")

    def finish_loading(self):
        self.progress_bar.setVisible(False)
        self.start_button.setEnabled(True)

    def display_question(self):
        if self.current_question_index >= len(self.questions):
            total = self.correct_answers + self.wrong_answers
            percent = int((self.correct_answers / total) * 100) if total > 0 else 0
            self.question_label.setText(
                f"🎉 Quiz Completed!\n\n✅ Correct: {self.correct_answers}\n❌ Incorrect: {self.wrong_answers}\n📊 Score: {percent}%"
            )
            for btn in self.option_buttons:
                btn.hide()
            self.explanation_label.setText("Thank you for using the Quiz App!")
            self.progress_label.setText("")
            self.next_button.setEnabled(False)
            # Home and Textbook buttons for the end screen
            self.home_button = QPushButton("🏠 Home")
            self.home_button.setFont(QFont("Segoe UI", 12))
            self.home_button.setFixedHeight(40)
            self.home_button.setStyleSheet(self.button_style("#2196F3", "#1976D2"))
            self.home_button.clicked.connect(lambda: self.main_window.switch_page("home"))
            self.textbook_button = QPushButton("📖 Textbook")
            self.textbook_button.setFont(QFont("Segoe UI", 12))
            self.textbook_button.setFixedHeight(40)
            self.textbook_button.setStyleSheet(self.button_style("#FF9800", "#F57C00"))
            self.textbook_button.clicked.connect(lambda: self.main_window.switch_page("pdf_viewer"))
            end_buttons_layout = QHBoxLayout()
            end_buttons_layout.addWidget(self.home_button)
            end_buttons_layout.addWidget(self.textbook_button)
            # Remove any previous end buttons
            if hasattr(self, 'end_buttons_widget'):
                self.quiz_screen.layout().removeWidget(self.end_buttons_widget)
                self.end_buttons_widget.deleteLater()
            self.end_buttons_widget = QWidget()
            self.end_buttons_widget.setLayout(end_buttons_layout)
            self.quiz_screen.layout().addWidget(self.end_buttons_widget)
            return
        # Remove end buttons if present
        if hasattr(self, 'end_buttons_widget'):
            self.quiz_screen.layout().removeWidget(self.end_buttons_widget)
            self.end_buttons_widget.deleteLater()
            del self.end_buttons_widget
        if hasattr(self, 'home_button'):
            self.home_button.hide()
        if hasattr(self, 'textbook_button'):
            self.textbook_button.hide()
        q = self.questions[self.current_question_index]
        self.progress_label.setText(f"Question {self.current_question_index + 1} of {len(self.questions)}")
        self.question_label.setText(q["question"])
        self.explanation_label.setText("")
        for i, btn in enumerate(self.option_buttons):
            btn.setText(q["options"][i])
            btn.setStyleSheet(self.button_style())
            btn.setEnabled(True)
            btn.show()
        self.next_button.setEnabled(False)

    def handle_option_click(self):
        sender = self.sender()
        q = self.questions[self.current_question_index]
        correct_index = ord(q["correct"].upper()) - ord("A")
        for i, btn in enumerate(self.option_buttons):
            btn.setEnabled(False)
            if i == correct_index:
                btn.setStyleSheet(self.button_style("#C8E6C9", "#81C784"))  # green
            elif btn == sender:
                btn.setStyleSheet(self.button_style("#FFCDD2", "#E57373"))  # red
        if self.option_buttons[correct_index] == sender:
            self.correct_answers += 1
        else:
            self.wrong_answers += 1
        self.explanation_label.setText("📝 Explanation: " + q["explanation"])
        self.next_button.setEnabled(True)

    def next_question(self):
        self.current_question_index += 1
        self.display_question()

    def button_style(self, base="#E0E0E0", hover="#BDBDBD"):
        return f"""
            QPushButton {{
                background-color: {base};
                border: 1px solid #999;
                border-radius: 8px;
                padding: 8px 16px;
            }}
            QPushButton:hover {{
                background-color: {hover};
            }}
        """

# =============== Main Window ===============
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Avidus.ai")
        self.selected_pdf = "leph101.pdf"  # Default
        self.stack = QStackedWidget()
        self.home_page = HomePage(self)
        self.flashcards_page = FlashcardGenerator(self)
        self.pdf_viewer_page = ChapterViewer(self)
        self.quiz_page = QuizApp(self)
        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.pdf_viewer_page)
        self.stack.addWidget(self.flashcards_page)
        self.stack.addWidget(self.quiz_page)
        layout = QVBoxLayout()
        layout.addWidget(self.stack)
        self.setLayout(layout)
        self.page_map = {
            "home": self.home_page,
            "pdf_viewer": self.pdf_viewer_page,
            "flashcards": self.flashcards_page,
            "quiz": self.quiz_page
        }
        self.switch_page("home")

    def switch_page(self, page_name):
        if page_name == "pdf_viewer":
            # Recreate PDF viewer to reload PDF
            self.stack.removeWidget(self.pdf_viewer_page)
            self.pdf_viewer_page = ChapterViewer(self)
            self.stack.insertWidget(1, self.pdf_viewer_page)
            self.page_map["pdf_viewer"] = self.pdf_viewer_page
            self.stack.setCurrentWidget(self.pdf_viewer_page)
        elif page_name == "flashcards":
            self.stack.setCurrentWidget(self.flashcards_page)
        elif page_name == "quiz":
            self.stack.removeWidget(self.quiz_page)
            self.quiz_page = QuizApp(self)
            self.stack.insertWidget(3, self.quiz_page)
            self.page_map["quiz"] = self.quiz_page
            self.stack.setCurrentWidget(self.quiz_page)
        elif page_name == "home":
            self.stack.setCurrentWidget(self.home_page)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle(QStyleFactory.create('Fusion'))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())