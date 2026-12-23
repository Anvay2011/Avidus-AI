# Architecture

```
NCERT chapter PDF ─► PyMuPDF (text + pages)
                        │
                        ├─► Chapter viewer ◄─► Gemini (questions about the chapter)
                        │        └─ SpeechRecognition (voice in), pyttsx3 (read-aloud)
                        ├─► Notes and flashcards ─► Gemini ─► PDF export
                        └─► Quiz ─► Gemini ─► score
```

- **UI:** PyQt6, one main window with a page for each feature. Slow work (Gemini, the microphone, read-aloud) runs in a `QThread` (`Worker` in `ui/worker.py`), so the window doesn't freeze. Read-aloud is also a separate small program (`speech.py`), because the Mac speech engine is not reliable outside a program's main thread. Opening a chapter makes new pages, so nothing is left from the previous one.
- **AI:** Google Gemini through `google-genai`. All features use `gemini-3.5-flash-lite`. (The July 2025 version used `gemini-2.0-flash-lite` and `gemini-1.5-flash`, which Google has since deprecated.)
- **Key:** `GEMINI_API_KEY`, read from the environment or a `.env` file.
- **Textbook:** the NCERT PDFs aren't included because of copyright. Download them from ncert.nic.in.
