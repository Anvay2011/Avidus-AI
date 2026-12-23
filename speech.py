"""Voice in (microphone to text) and voice out (read-aloud)."""

import subprocess
import sys

import speech_recognition as sr

def listen_for_question():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        audio = recognizer.listen(source, timeout=5, phrase_time_limit=20)
    return recognizer.recognize_google(audio)

def speak_text(text):
    """Read text aloud and wait until it ends.

    It runs this file as a separate program, because on a Mac the speech engine
    is not reliable outside a program's main thread.
    """
    result = subprocess.run([sys.executable, __file__], input=text.encode("utf-8"),
                            stderr=subprocess.PIPE)
    if result.returncode != 0:
        lines = result.stderr.decode("utf-8", "replace").strip().splitlines()
        raise RuntimeError(lines[-1] if lines else "the speech engine stopped")

if __name__ == "__main__":
    import pyttsx3

    engine = pyttsx3.init()
    engine.say(sys.stdin.buffer.read().decode("utf-8"))
    engine.runAndWait()
