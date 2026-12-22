# Avidus.ai: AI study companion for Class 12 Physics

A desktop study app for the NCERT Class 12 Physics syllabus. Pick a chapter and Avidus.ai gives you the textbook, AI-generated flashcards and quizzes, and voice input and read-aloud.

**Winner, Cybernautica** (July 2025), the inter-school tech competition hosted by National Public School HSR Layout.

> Built 17–22 July 2025 for the competition. The Gemini library and models were updated in December 2026. Published to GitHub in December 2026.

<p align="center"><img src="docs/images/home.png" width="49%" alt="Avidus.ai home screen"> <img src="docs/images/pdf_viewer.png" width="49%" alt="Chapter viewer with the question box"></p>
<p align="center"><sub>Home screen and chapter viewer.</sub></p>

## Features

- **Chapter viewer:** all 14 chapters of NCERT Class 12 Physics
- **Flashcards:** generated from the chapter by Google Gemini
- **Quizzes:** multiple-choice questions with scoring
- **Voice:** ask by speaking (speech recognition) and listen to answers (text-to-speech)
- **Export:** save notes as PDF

## How it's built

The whole app is one file, `main.py`:

| Screen | Class | What it does |
|---|---|---|
| Home | `HomePage` | Chapter list and navigation |
| Chapter viewer | `ChapterViewer` | Renders the NCERT PDF (PyMuPDF), answers questions about the chapter with Gemini, voice in and read-aloud out |
| Notes and flashcards | `FlashcardGenerator` | Gemini writes notes and 10 question/answer cards from the chapter, saved together as a PDF |
| Quiz | `QuizApp` | Gemini writes multiple-choice questions from the whole chapter; the app scores your answers |

Gemini and the microphone run in background threads, so the window stays responsive.

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Tech

Python, PyQt6, PyMuPDF, Google Gemini API, SpeechRecognition, pyttsx3, fpdf2.

## Setup

1. `pip install -r requirements.txt`. To ask questions by voice, also `pip install pyaudio` (needs PortAudio: `brew install portaudio` on a Mac, `apt install portaudio19-dev` on Ubuntu). Read-aloud on Linux needs `espeak-ng`.
2. Get a Gemini API key from Google AI Studio, copy `.env.example` to `.env` and put the key in it
3. Download the free NCERT Class 12 Physics chapter PDFs (`leph101.pdf` … `leph206.pdf`) from [ncert.nic.in](https://ncert.nic.in/textbook.php) into the app folder. They aren't included here because they're NCERT's copyright.
4. `python main.py`

## Author

**Anvay Varshney** ([@Anvay2011](https://github.com/Anvay2011))

## Licence

[MIT](LICENSE) © 2025 Anvay Varshney
