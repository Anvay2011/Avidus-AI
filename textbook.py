"""The chapters, and the PDF files they are read from."""

import os

import pymupdf

APP_DIR = os.path.dirname(os.path.abspath(__file__))

CHAPTER_FILES = {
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

def pdf_path(pdf_file):
    """Full path of a chapter's file name. A path that is already full stays as it is."""
    return os.path.join(APP_DIR, pdf_file)

def extract_text_from_pdf(pdf_path):
    text = ""
    doc = pymupdf.open(pdf_path)
    for page in doc:
        text += page.get_text()
    return text
