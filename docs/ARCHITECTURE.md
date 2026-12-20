# Architecture

```
NCERT chapter PDF ─► PyMuPDF (text + pages)
                        │
                        ├─► Chapter viewer ◄─► Gemini (questions about the chapter)
                        │        └─ SpeechRecognition (voice in), pyttsx3 (read-aloud)
                        ├─► Flashcards ─► Gemini ─► FPDF export
                        └─► Quiz ─► Gemini (QThread, so the window doesn't freeze) ─► score
```

- **UI:** PyQt6, one main window with a page for each feature.
- **AI:** Google Gemini through `google-generativeai`. All features use `gemini-3.5-flash-lite`. (The July 2025 version used `gemini-2.0-flash-lite` and `gemini-1.5-flash`, which Google has since deprecated.)
- **Key:** `GEMINI_API_KEY`, read from the environment or a `.env` file.
- **Textbook:** the NCERT PDFs aren't included because of copyright. Download them from ncert.nic.in.
