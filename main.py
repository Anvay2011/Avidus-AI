import sys
import os
import re
import fitz  # PyMuPDF
import google.generativeai as genai
import speech_recognition as sr
import pyttsx3
from fpdf import FPDF
import pyaudio
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QComboBox, QPushButton, QVBoxLayout, QFormLayout, QHBoxLayout, QTextEdit, QScrollArea, QFileDialog, QMessageBox, QFrame, QStackedWidget, QStyleFactory, QProgressBar, QStackedLayout, QSizePolicy
)
from PyQt6.QtGui import QFont, QPixmap, QImage
from PyQt6.QtCore import Qt, QThread, pyqtSignal
import json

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
genai.configure(api_key="YOUR_GEMINI_API_KEY")
flashcard_model = genai.GenerativeModel("gemini-2.0-flash-lite")

def extract_text_from_pdf(pdf_path):
    text = ""
    doc = fitz.open(pdf_path)
    for page in doc:
        text += page.get_text()
    return text

def parse_flashcards(text):
    pattern = r"Question:\s*(.*?)\s*Answer:\s*(.*?)(?=Question:|$)"
    matches = re.findall(pattern, text, re.DOTALL | re.IGNORECASE)
    flashcards = [(q.strip(), a.strip()) for q, a in matches]
    return flashcards[:10]

def create_flashcard_pdf(flashcards, output_path):
    pdf = FPDF(format='A4')
    pdf.add_font("DejaVu", "", "DejaVuSans.ttf", uni=True)
    pdf.add_font("DejaVu", "", "DejaVuSans-Bold.ttf", uni=True)
    width, height = 210, 297
    box_height = height / 4
    pdf.add_page()
    for i, (question, _) in enumerate(flashcards):
        y_position = (i % 4) * box_height
        if i > 0 and i % 4 == 0:
            pdf.add_page()
        pdf.set_xy(10, y_position + 10)
        pdf.set_font("DejaVu", "", 14)
        pdf.multi_cell(w=190, h=10, txt=f"Q{i + 1}: {question}", border=1)
    pdf.add_page()
    for i, (_, answer) in enumerate(flashcards):
        y_position = (i % 4) * box_height
        if i > 0 and i % 4 == 0:
            pdf.add_page()
        pdf.set_xy(10, y_position + 10)
        pdf.set_font("DejaVu", "", 12)
        pdf.multi_cell(w=190, h=10, txt=f"A{i + 1}: {answer}", border=1)
    pdf.output(output_path)

class FlashcardGenerator(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.setWindowTitle("📘 Flashcard Generator")
        self.resize(700, 700)
        self.flashcards = []
        self.setup_ui()

    def setup_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(20, 20, 20, 20)
        self.layout.setSpacing(15)

        # Header
        header = QLabel("📝 Flashcard Generator")
        header.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setStyleSheet("color: #0078d7;")
        self.layout.addWidget(header)

        # Toolbar buttons
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        home_button = QPushButton("🏠 Home")
        home_button.setCursor(Qt.CursorShape.PointingHandCursor)
        home_button.setStyleSheet(self.button_style("#2196F3", "#1976D2"))
        home_button.clicked.connect(lambda: self.main_window.switch_page("home"))
        toolbar.addWidget(home_button)

        quiz_button = QPushButton("📝 Quiz")
        quiz_button.setCursor(Qt.CursorShape.PointingHandCursor)
        quiz_button.setStyleSheet(self.button_style("#4CAF50", "#388E3C"))
        quiz_button.clicked.connect(lambda: self.main_window.switch_page("quiz"))
        toolbar.addWidget(quiz_button)

        generate_button = QPushButton("⚡ Generate")
        generate_button.setCursor(Qt.CursorShape.PointingHandCursor)
        generate_button.setStyleSheet(self.button_style("#FF9800", "#F57C00"))
        generate_button.clicked.connect(self.generate_flashcards)
        toolbar.addWidget(generate_button)

        save_button = QPushButton("💾 Save PDF")
        save_button.setCursor(Qt.CursorShape.PointingHandCursor)
        save_button.setStyleSheet(self.button_style("#9C27B0", "#7B1FA2"))
        save_button.clicked.connect(self.save_flashcards_pdf)
        save_button.setEnabled(False)
        toolbar.addWidget(save_button)

        self.save_button = save_button  # to enable later

        self.layout.addLayout(toolbar)

        # Info label
        self.info_label = QLabel("This app will generate exactly 10 flashcards automatically.")
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layout.addWidget(self.info_label)

        # Loading label
        self.loading_label = QLabel("")
        self.loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layout.addWidget(self.loading_label)

        # Flashcards scroll area
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.flashcard_container = QWidget()
        self.flashcard_layout = QVBoxLayout(self.flashcard_container)
        self.flashcard_layout.setSpacing(15)
        self.flashcard_layout.setContentsMargins(10, 10, 10, 10)
        self.scroll_area.setWidget(self.flashcard_container)
        self.layout.addWidget(self.scroll_area)

    def button_style(self, base, hover):
        return f"""
            QPushButton {{
                background-color: {base};
                color: white;
                border: none;
                border-radius: 10px;
                padding: 8px 16px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {hover};
            }}
        """

    def generate_flashcards(self):
        pdf_path = os.path.join(os.getcwd(), self.main_window.selected_pdf)
        if not os.path.isfile(pdf_path):
            QMessageBox.critical(self, "Error", f"'{self.main_window.selected_pdf}' not found in:\n{os.getcwd()}")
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
            response = flashcard_model.generate_content(prompt)
            self.flashcards = parse_flashcards(response.text)
            self.display_flashcards()
            if self.flashcards:
                self.save_button.setEnabled(True)
            else:
                QMessageBox.warning(self, "No Flashcards", "No flashcards were generated.\nCheck the raw response in your terminal.")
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

        for idx, (q, a) in enumerate(self.flashcards, start=1):
            card = QWidget()
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(15, 15, 15, 15)
            card_layout.setSpacing(10)

            q_label = QLabel(f"Q{idx}: {q}")
            q_label.setWordWrap(True)
            q_label.setStyleSheet("font-weight: bold; font-size: 14px; color: #333333;")

            a_label = QLabel(f"A{idx}: {a}")
            a_label.setWordWrap(True)
            a_label.setStyleSheet("background-color: #f0f0f0; border-radius: 8px; padding: 8px;")

            card_layout.addWidget(q_label)
            card_layout.addWidget(a_label)

            card.setStyleSheet("""
                QWidget {
                    background-color: white;
                    border: 1px solid #cccccc;
                    border-radius: 12px;
                }
            """)
            card.setGraphicsEffect(self.shadow_effect())

            self.flashcard_layout.addWidget(card)

    def shadow_effect(self):
        from PyQt6.QtWidgets import QGraphicsDropShadowEffect
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(15)
        shadow.setOffset(0, 4)
        shadow.setColor(Qt.GlobalColor.gray)
        return shadow

    def save_flashcards_pdf(self):
        output_path, _ = QFileDialog.getSaveFileName(self, "Save Flashcards PDF", "flashcards.pdf", "PDF Files (*.pdf)")
        if output_path:
            try:
                create_flashcard_pdf(self.flashcards, output_path)
                QMessageBox.information(self, "Success", f"Flashcards PDF saved to:\n{output_path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

# =============== PDF Viewer ===============
pdfviewer_gemini_api_key = "YOUR_GEMINI_API_KEY"
genai.configure(api_key=pdfviewer_gemini_api_key)
pdfviewer_model = genai.GenerativeModel("gemini-2.0-flash-lite")
engine = pyttsx3.init()
def speak_text(text):
    engine.say(text)
    engine.runAndWait()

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
            pdf_path = os.path.join(os.getcwd(), self.main_window.selected_pdf)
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
            response = pdfviewer_model.generate_content(full_prompt)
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
        label.setMaximumWidth(400)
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

# =============== Quiz ===============
quiz_gemini_api_key = "YOUR_GEMINI_API_KEY"
genai.configure(api_key=quiz_gemini_api_key)
model = genai.GenerativeModel("gemini-1.5-flash")

class GeminiThread(QThread):
    questions_ready = pyqtSignal(list)

    def __init__(self, text):
        super().__init__()
        self.text = text

    def run(self):
        try:
            prompt = (
                "Generate exactly 10 multiple choice questions from the text below.\n"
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
                f"TEXT:\n{self.text[:3000]}"
            )
            response = model.generate_content(prompt)
            print("\n🔍 Gemini raw output:\n", response.text)
            questions = QuizApp.parse_questions_static(response.text)
            self.questions_ready.emit(questions)
        except Exception as e:
            print("❌ Gemini thread error:", e)
            self.questions_ready.emit([])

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

        start_button = QPushButton("🚀 Start Quiz")
        start_button.setStyleSheet(self.button_style())
        start_button.setFixedHeight(50)
        start_button.clicked.connect(self.start_quiz)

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
        layout.addWidget(start_button, alignment=Qt.AlignmentFlag.AlignCenter)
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

        self.question_label = QLabel("🔄 Generating questions... Please wait.")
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
        self.progress_bar.setVisible(True)
        self.correct_answers = 0
        self.wrong_answers = 0
        self.current_question_index = 0
        pdf_path = os.path.join(os.getcwd(), self.main_window.selected_pdf)
        self.load_pdf_and_start_thread(pdf_path)

    def load_pdf_and_start_thread(self, path):
        try:
            doc = fitz.open(path)
            text = "\n".join([page.get_text() for page in doc])
            print("✅ PDF loaded successfully.")
            self.thread = GeminiThread(text)
            self.thread.questions_ready.connect(self.replace_with_gemini_questions)
            self.thread.start()
            self.stacked_layout.setCurrentWidget(self.quiz_screen)
        except Exception as e:
            self.question_label.setText(f"❌ PDF loading failed: {e}")

    def replace_with_gemini_questions(self, questions):
        self.progress_bar.setVisible(False)
        if questions:
            self.questions = questions
            print(f"✅ Loaded {len(questions)} questions from Gemini.")
        else:
            self.question_label.setText("❌ Failed to generate questions. Please try again.")
            for btn in self.option_buttons:
                btn.hide()
            self.next_button.setEnabled(False)
            return

        self.current_question_index = 0
        self.display_question()

    @staticmethod
    def parse_questions_static(text):
        try:
            json_match = re.search(r'\[.*\]', text, re.DOTALL)
            if json_match:
                json_text = json_match.group(0)
                data = json.loads(json_text)
                questions = []
                for item in data:
                    questions.append({
                        "question": item.get("question", ""),
                        "options": item.get("options", []),
                        "correct": item.get("answer", ""),
                        "explanation": item.get("explanation", "")
                    })
                print(f"✅ Parsed {len(questions)} questions from JSON.")
                return questions[:10]
            else:
                print("❌ No JSON array found in Gemini output.")
                return []
        except Exception as e:
            print("❌ JSON parsing failed:", e)
            print("🔍 Gemini raw output for debugging:\n", text)
            return []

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