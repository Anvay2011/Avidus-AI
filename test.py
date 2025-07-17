from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QComboBox,
    QPushButton, QVBoxLayout, QHBoxLayout, QFormLayout, QTextEdit, QScrollArea
)
from PyQt6.QtGui import QFont, QImage, QPixmap
from PyQt6.QtCore import Qt
from PyPDF2 import PdfReader
import fitz  # PyMuPDF for rendering PDFs
import sys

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

        layout = QVBoxLayout()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content_widget = QWidget()
        content_layout = QVBoxLayout()

        try:
            doc = fitz.open(pdf_path)
            for page in doc:
                zoom = 1.5  # scale factor
                mat = fitz.Matrix(zoom, zoom)
                pix = page.get_pixmap(matrix=mat)
                img_data = pix.tobytes("ppm")
                image = QImage.fromData(img_data)
                pixmap = QPixmap.fromImage(image)

                label = QLabel()
                label.setPixmap(pixmap)
                label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                content_layout.addWidget(label)
        except Exception as e:
            error_label = QLabel(f"Failed to load PDF visually: {e}")
            content_layout.addWidget(error_label)

        content_widget.setLayout(content_layout)
        scroll.setWidget(content_widget)
        layout.addWidget(scroll)
        self.chapter_window.setLayout(layout)
        self.chapter_window.show()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PhysicsCompanion()
    window.show()
    sys.exit(app.exec())