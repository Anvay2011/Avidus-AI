import os

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QComboBox, QFileDialog, QFormLayout, QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget
)

from textbook import CHAPTER_FILES, pdf_path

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

        self.grade_dropdown = QComboBox()
        self.grade_dropdown.addItem("12th Grade")
        self.grade_dropdown.setEnabled(False)
        self.grade_dropdown.setFont(label_font)
        self.grade_dropdown.setStyleSheet(self.dropdown_style())
        form_layout.addRow("Grade:", self.grade_dropdown)

        self.subject_label = QLabel("Physics")
        self.subject_label.setFont(label_font)
        form_layout.addRow("Subject:", self.subject_label)

        self.concept_dropdown = QComboBox()
        self.concept_dropdown.addItems(CHAPTER_FILES.keys())
        self.concept_dropdown.setFont(label_font)
        self.concept_dropdown.setStyleSheet(self.dropdown_style())
        form_layout.addRow("Concept:", self.concept_dropdown)

        start_button = QPushButton("Start Learning")
        start_button.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        start_button.setCursor(Qt.CursorShape.PointingHandCursor)
        start_button.setStyleSheet(self.button_style())
        start_button.clicked.connect(self.start_learning)

        browse_button = QPushButton("Open another PDF…")
        browse_button.setFont(label_font)
        browse_button.setCursor(Qt.CursorShape.PointingHandCursor)
        browse_button.setStyleSheet("border: none; color: #0078d7; padding: 6px;")
        browse_button.clicked.connect(self.open_other_pdf)

        main_layout = QVBoxLayout()
        main_layout.addWidget(header)
        main_layout.addLayout(form_layout)
        main_layout.addSpacing(30)
        main_layout.addWidget(start_button, alignment=Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(browse_button, alignment=Qt.AlignmentFlag.AlignCenter)
        main_layout.setContentsMargins(40, 40, 40, 40)

        self.setLayout(main_layout)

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
        pdf_file = CHAPTER_FILES[self.concept_dropdown.currentText()]
        if not os.path.isfile(pdf_path(pdf_file)):
            QMessageBox.information(
                self, "Chapter not found",
                f"Download {pdf_file} from ncert.nic.in into the app folder, "
                "or use \"Open another PDF…\" to try the app with any PDF.")
            return
        self.main_window.open_chapter(pdf_file)

    def open_other_pdf(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open a PDF", "", "PDF Files (*.pdf)")
        if path:
            self.main_window.open_chapter(path)
