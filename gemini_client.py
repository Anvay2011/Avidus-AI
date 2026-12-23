"""One call to Google Gemini, used by the viewer, the flashcards and the quiz."""

import os

from google import genai

GEMINI_MODEL = "gemini-3.5-flash-lite"

def ask_gemini(prompt):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Add your GEMINI_API_KEY to the .env file first (see the README).")
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
    if not response.text:
        raise RuntimeError("Gemini sent back an empty answer. Please try again.")
    return response.text
