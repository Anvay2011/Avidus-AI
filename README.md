# Avidus.ai: AI study companion for Class 12 Physics

A desktop study app for the NCERT Class 12 Physics syllabus. Pick a chapter and Avidus.ai gives you the textbook, AI-generated flashcards and quizzes, and voice input and read-aloud.

**Winner, Cybernautica** (July 2025), the inter-school tech competition hosted by National Public School HSR Layout.

> Built in five days, 17–22 July 2025, for the competition. Published to GitHub in December 2026.

<p align="center"><img src="docs/images/home.png" width="49%" alt="Avidus.ai home screen"> <img src="docs/images/pdf_viewer.png" width="49%" alt="Chapter viewer with the question box"></p>
<p align="center"><sub>Home screen and chapter viewer.</sub></p>

## Features

- **Chapter viewer:** all 14 chapters of NCERT Class 12 Physics
- **Flashcards:** generated from the chapter by Google Gemini
- **Quizzes:** multiple-choice questions with scoring
- **Voice:** ask by speaking (speech recognition) and listen to answers (text-to-speech)
- **Export:** save notes as PDF

## How it's built

| Screen | File | What it does |
|---|---|---|
| Home | `home_page.py` | Chapter list and navigation |
| Chapter viewer | `pdf_viewer.py` | Renders the NCERT PDF (PyMuPDF), answers questions about the chapter with Gemini, voice in and read-aloud out |
| Flashcards | `flash_cards.py` | Extracts the chapter text, asks Gemini for question/answer pairs, exports them as a PDF |
| Quiz | `quiz.py` | Gemini writes multiple-choice questions in a background thread; the app scores your answers |
| App shell | `main.py` | One window that combines all the screens |

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Tech

Python, PyQt6, PyMuPDF, Google Gemini API, SpeechRecognition, pyttsx3, FPDF.

## Setup

1. `pip install -r requirements.txt`
2. Get a Gemini API key from Google AI Studio, copy `.env.example` to `.env` and put the key in it
3. Download the free NCERT Class 12 Physics chapter PDFs (`leph101.pdf` … `leph206.pdf`) from [ncert.nic.in](https://ncert.nic.in/textbook.php) into the app folder. They aren't included here because they're NCERT's copyright.
4. `python main.py`

## Author

**Anvay Varshney** ([@Anvay2011](https://github.com/Anvay2011))

## Licence

[MIT](LICENSE) © 2025 Anvay Varshney
