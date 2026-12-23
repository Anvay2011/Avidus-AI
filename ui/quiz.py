import json
import re

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QHBoxLayout, QLabel, QMessageBox, QProgressBar, QPushButton, QSizePolicy, QStackedLayout,
    QVBoxLayout, QWidget
)

from gemini_client import ask_gemini
from textbook import extract_text_from_pdf, pdf_path
from ui.worker import Worker

def write_quiz(path):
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
        f"TEXT:\n{extract_text_from_pdf(path)}"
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
        path = pdf_path(self.main_window.selected_pdf)
        self.start_button.setEnabled(False)
        self.progress_bar.setVisible(True)
        Worker(lambda: write_quiz(path), self.show_quiz, self.show_error)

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
