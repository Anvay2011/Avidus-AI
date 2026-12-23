import os
import sys

from dotenv import load_dotenv
from PyQt6.QtWidgets import QApplication, QStackedWidget, QStyleFactory, QVBoxLayout, QWidget

from textbook import APP_DIR
from ui.chapter_viewer import ChapterViewer
from ui.flashcards import FlashcardGenerator
from ui.home import HomePage
from ui.quiz import QuizApp

load_dotenv(os.path.join(APP_DIR, ".env"))

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Avidus.ai")
        self.selected_pdf = None
        self.stack = QStackedWidget()
        self.pages = {}
        self.set_page("home", HomePage(self))
        layout = QVBoxLayout()
        layout.addWidget(self.stack)
        self.setLayout(layout)

    def open_chapter(self, pdf_file):
        """Start a chapter with fresh pages, so nothing is left from the last one."""
        self.selected_pdf = pdf_file
        self.set_page("pdf_viewer", ChapterViewer(self))
        self.set_page("flashcards", FlashcardGenerator(self))
        self.set_page("quiz", QuizApp(self))
        self.switch_page("pdf_viewer")

    def set_page(self, page_name, page):
        old_page = self.pages.get(page_name)
        if old_page:
            self.stack.removeWidget(old_page)
            old_page.deleteLater()
        self.pages[page_name] = page
        self.stack.addWidget(page)

    def switch_page(self, page_name):
        if page_name == "quiz":
            self.set_page("quiz", QuizApp(self))  # a new quiz each time
        self.stack.setCurrentWidget(self.pages[page_name])

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle(QStyleFactory.create('Fusion'))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
