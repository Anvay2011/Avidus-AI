import sys
import fitz  # PyMuPDF
import google.generativeai as genai
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QPushButton, QHBoxLayout,
    QStyleFactory, QProgressBar, QStackedLayout, QSizePolicy
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
import re

# Gemini API setup
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")

class GeminiThread(QThread):
    questions_ready = pyqtSignal(list)
    def __init__(self, text):
        super().__init__()
        self.text = text

    def run(self):
        try:
            prompt = (
                "Generate 10 multiple choice questions based only on the following text.\n"
                "Format strictly as:\n\n"
                "Q1: <question text>\n"
                "A) Option A\n"
                "B) Option B\n"
                "C) Option C\n"
                "D) Option D\n"
                "Answer: A\n"
                "Explanation: <short explanation under 100 words>\n\n"
                f"{self.text[:3000]}"
            )
            response = model.generate_content(prompt)
            print("\n🔍 Gemini raw output:\n", response.text)
            questions = QuizApp.parse_questions_static(response.text)
            self.questions_ready.emit(questions)
        except Exception as e:
            print("❌ Gemini thread error:", e)
            self.questions_ready.emit([])

class QuizApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Gemini Quiz")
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

        flashcards_button = QPushButton("📇 Flashcards")
        flashcards_button.setStyleSheet(self.button_style("#FFEB3B", "#FDD835"))
        flashcards_button.setFixedHeight(50)
        flashcards_button.clicked.connect(lambda: print("Flashcards clicked"))

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)

        # ✅ Additional Home and Textbook buttons on start screen
        home_button = QPushButton("🏠 Home")
        home_button.setStyleSheet(self.button_style("#2196F3", "#1976D2"))
        home_button.setFixedHeight(40)
        home_button.clicked.connect(lambda: print("Home clicked"))

        textbook_button = QPushButton("📖 Textbook")
        textbook_button.setStyleSheet(self.button_style("#FF9800", "#F57C00"))
        textbook_button.setFixedHeight(40)
        textbook_button.clicked.connect(lambda: print("Textbook clicked"))

        bottom_buttons_layout = QHBoxLayout()
        bottom_buttons_layout.addWidget(home_button)
        bottom_buttons_layout.addWidget(textbook_button)

        layout.addStretch()
        layout.addWidget(title)
        layout.addSpacing(30)
        layout.addWidget(start_button, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addSpacing(20)
        layout.addWidget(flashcards_button, alignment=Qt.AlignmentFlag.AlignCenter)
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

        # End screen buttons (hidden until quiz ends)
        self.home_button = QPushButton("🏠 Home")
        self.home_button.setFont(QFont("Segoe UI", 12))
        self.home_button.setFixedHeight(40)
        self.home_button.setStyleSheet(self.button_style("#2196F3", "#1976D2"))
        self.home_button.clicked.connect(lambda: print("Home clicked"))
        self.home_button.hide()

        self.textbook_button = QPushButton("📖 Textbook")
        self.textbook_button.setFont(QFont("Segoe UI", 12))
        self.textbook_button.setFixedHeight(40)
        self.textbook_button.setStyleSheet(self.button_style("#FF9800", "#F57C00"))
        self.textbook_button.clicked.connect(lambda: print("Textbook clicked"))
        self.textbook_button.hide()

        end_buttons_layout = QHBoxLayout()
        end_buttons_layout.addWidget(self.home_button)
        end_buttons_layout.addWidget(self.textbook_button)
        layout.addLayout(end_buttons_layout)

        self.quiz_screen.setLayout(layout)

    def start_quiz(self):
        self.progress_bar.setVisible(True)
        self.correct_answers = 0
        self.wrong_answers = 0
        self.current_question_index = 0
        self.load_pdf_and_start_thread("leph101.pdf")
        self.stacked_layout.setCurrentWidget(self.quiz_screen)

    def load_pdf_and_start_thread(self, path):
        try:
            doc = fitz.open(path)
            text = "\n".join([page.get_text() for page in doc])
            print("✅ PDF loaded successfully.")
            self.thread = GeminiThread(text)
            self.thread.questions_ready.connect(self.replace_with_gemini_questions)
            self.thread.start()
        except Exception as e:
            print("❌ PDF loading failed:", e)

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
        questions = []
        blocks = re.split(r'\n\s*\n', text.strip())
        q = None

        for block in blocks:
            lines = block.strip().split('\n')
            for line in lines:
                line = line.strip()
                if re.match(r'^(Q\d*[:.]|[\d]+[.)])', line, re.IGNORECASE):
                    if q and len(q.get("options", [])) == 4:
                        questions.append(q)
                    q = {"question": line, "options": [], "correct": "", "explanation": ""}
                elif re.match(r'^[ABCD][).]', line):
                    if q is not None:
                        q["options"].append(line)
                elif line.lower().startswith("answer"):
                    if q is not None:
                        match = re.search(r'([ABCD])', line.upper())
                        if match:
                            q["correct"] = match.group(1)
                elif line.lower().startswith("explanation"):
                    if q is not None:
                        q["explanation"] = line.split(":", 1)[-1].strip()

        if q and len(q.get("options", [])) == 4:
            questions.append(q)

        print(f"✅ Parsed {len(questions)} questions.")
        return questions[:10]

    def display_question(self):
        if self.current_question_index >= len(self.questions):
            total = self.correct_answers + self.wrong_answers
            percent = int((self.correct_answers / total) * 100) if total > 0 else 0
            self.question_label.setText(
                f"🎉 Quiz Completed!\n\n✅ Correct: {self.correct_answers}\n❌ Incorrect: {self.wrong_answers}\n📊 Score: {percent}%"
            )
            for btn in self.option_buttons:
                btn.hide()
            self.explanation_label.setText("Thank you for using the Gemini Quiz App!")
            self.progress_label.setText("")
            self.next_button.setEnabled(False)
            self.home_button.show()
            self.textbook_button.show()
            return

        self.home_button.hide()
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
        correct_index = ord(q["correct"]) - ord("A")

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

if __name__ == "__main__":
    try:
        app = QApplication(sys.argv)
        app.setStyle(QStyleFactory.create('Fusion'))
        print("🚀 Launching Quiz Application...")
        quiz = QuizApp()
        quiz.show()
        sys.exit(app.exec())
    except Exception as e:
        print("❌ Application failed to launch:", e)
