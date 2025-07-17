import sys
import fitz  # PyMuPDF
import google.generativeai as genai
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QPushButton, QHBoxLayout,
    QStyleFactory, QProgressBar, QStackedLayout
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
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
        self.setGeometry(100, 100, 800, 600)

        self.current_question_index = 0
        self.questions = []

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
        title = QLabel("Welcome to the Gemini Quiz")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        start_button = QPushButton("Start Quiz")
        start_button.clicked.connect(self.start_quiz)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # Infinite loading
        self.progress_bar.setVisible(False)

        layout.addStretch()
        layout.addWidget(title)
        layout.addWidget(start_button)
        layout.addWidget(self.progress_bar)
        layout.addStretch()

        self.start_screen.setLayout(layout)

    def setup_quiz_screen(self):
        layout = QVBoxLayout()

        self.question_label = QLabel("🔄 Generating questions... Please wait.")
        self.question_label.setWordWrap(True)
        layout.addWidget(self.question_label)

        self.option_buttons = [QPushButton() for _ in range(4)]
        options_layout = QHBoxLayout()
        left_options = QVBoxLayout()
        right_options = QVBoxLayout()
        left_options.addWidget(self.option_buttons[0])
        left_options.addWidget(self.option_buttons[2])
        right_options.addWidget(self.option_buttons[1])
        right_options.addWidget(self.option_buttons[3])
        options_layout.addLayout(left_options)
        options_layout.addLayout(right_options)

        for btn in self.option_buttons:
            btn.clicked.connect(self.handle_option_click)
            btn.setEnabled(False)

        layout.addLayout(options_layout)

        self.explanation_label = QLabel("")
        layout.addWidget(self.explanation_label)

        self.next_button = QPushButton("Next")
        self.next_button.setEnabled(False)
        self.next_button.clicked.connect(self.next_question)
        layout.addWidget(self.next_button, alignment=Qt.AlignmentFlag.AlignRight)

        self.quiz_screen.setLayout(layout)

    def start_quiz(self):
        self.progress_bar.setVisible(True)
        self.load_pdf_and_start_thread("leph101.pdf")
        self.current_question_index = 0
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
            self.question_label.setText("✅ Quiz completed!")
            for btn in self.option_buttons:
                btn.hide()
            self.explanation_label.setText("")
            self.next_button.setEnabled(False)
            return

        q = self.questions[self.current_question_index]
        self.question_label.setText(q["question"])
        self.explanation_label.setText("")

        for i, btn in enumerate(self.option_buttons):
            btn.setText(q["options"][i])
            btn.setStyleSheet("background-color: none")
            btn.setEnabled(True)

        self.next_button.setEnabled(False)

    def handle_option_click(self):
        sender = self.sender()
        q = self.questions[self.current_question_index]
        correct_index = ord(q["correct"]) - ord("A")

        for i, btn in enumerate(self.option_buttons):
            btn.setEnabled(False)
            if i == correct_index:
                btn.setStyleSheet("background-color: lightgreen")
            elif btn == sender:
                btn.setStyleSheet("background-color: lightcoral")

        self.explanation_label.setText("Explanation: " + q["explanation"])
        self.next_button.setEnabled(True)

    def next_question(self):
        self.current_question_index += 1
        self.display_question()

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
