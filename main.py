
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import pytesseract
import mss
import json
import os
import re
import difflib

# Tesseract Windows installation
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

HISTORY_FILE = "question_history.json"


def clean_text(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9 ]", " ", text)
    return " ".join(text.split())


class FreeScanner(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Free Practice Scanner V4")
        self.geometry("850x720")

        self.screenshot = None
        self.photo = None
        self.history = self.load_history()

        ctk.CTkLabel(
            self,
            text="FREE PRACTICE SCANNER V4",
            font=("Arial", 25, "bold")
        ).pack(pady=12)

        self.status = ctk.CTkLabel(
            self,
            text="Ready - Free OCR, no API key"
        )
        self.status.pack(pady=5)

        ctk.CTkButton(
            self,
            text="📸 TAKE SCREENSHOT",
            height=45,
            command=self.take_screenshot
        ).pack(pady=10)

        self.preview = ctk.CTkLabel(
            self,
            text="Screenshot preview"
        )
        self.preview.pack(pady=8)

        ctk.CTkLabel(
            self,
            text="Text detected from screenshot:"
        ).pack()

        self.detected = ctk.CTkTextbox(
            self,
            height=110,
            width=760
        )
        self.detected.pack(pady=8)

        ctk.CTkButton(
            self,
            text="Read Screenshot",
            command=self.read_screenshot
        ).pack(pady=5)

        ctk.CTkLabel(
            self,
            text="Practice question:"
        ).pack()

        self.question = ctk.CTkTextbox(
            self,
            height=75,
            width=760
        )
        self.question.pack(pady=5)

        self.answer = ctk.CTkEntry(
            self,
            width=600,
            placeholder_text="Correct answer for your practice question"
        )
        self.answer.pack(pady=6)

        ctk.CTkButton(
            self,
            text="Save Practice Question",
            command=self.save_question
        ).pack(pady=5)

        ctk.CTkButton(
            self,
            text="Find Saved Match",
            command=self.find_match
        ).pack(pady=5)

        self.results = ctk.CTkTextbox(
            self,
            height=130,
            width=760
        )
        self.results.pack(pady=10)

        ctk.CTkButton(
            self,
            text="Clear Screenshot",
            fg_color="#913838",
            command=self.clear_screenshot
        ).pack(pady=5)

    def load_history(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def save_history_file(self):
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(self.history, f, indent=2)

    def take_screenshot(self):
        self.withdraw()
        self.after(600, self.capture_screen)

    def capture_screen(self):
        try:
            with mss.mss() as screen:
                monitor = screen.monitors[1]
                shot = screen.grab(monitor)

                self.screenshot = Image.frombytes(
                    "RGB",
                    shot.size,
                    shot.rgb
                )

            preview_image = self.screenshot.copy()
            preview_image.thumbnail((650, 260))
            self.photo = ImageTk.PhotoImage(preview_image)

            self.deiconify()
            self.preview.configure(
                image=self.photo,
                text=""
            )

            self.status.configure(
                text="Screenshot captured in memory"
            )

        except Exception as error:
            self.deiconify()
            messagebox.showerror("Screenshot error", str(error))

    def read_screenshot(self):
        if self.screenshot is None:
            messagebox.showinfo(
                "No screenshot",
                "Take a screenshot first."
            )
            return

        try:
            self.status.configure(text="Reading screenshot...")
            self.update_idletasks()

            text = pytesseract.image_to_string(
                self.screenshot
            )

            self.detected.delete("1.0", "end")
            self.detected.insert("1.0", text)

            self.question.delete("1.0", "end")
            self.question.insert("1.0", text)

            self.status.configure(
                text="Screenshot text detected"
            )

        except Exception as error:
            messagebox.showerror(
                "OCR error",
                "Check that Tesseract OCR is installed.\n\n"
                + str(error)
            )

    def save_question(self):
        question = self.question.get("1.0", "end").strip()
        answer = self.answer.get().strip()

        if not question or not answer:
            messagebox.showwarning(
                "Missing information",
                "Enter a practice question and answer."
            )
            return

        self.history.append({
            "question": question,
            "answer": answer
        })

        self.save_history_file()
        self.status.configure(text="Practice question saved!")

        self.answer.delete(0, "end")

    def find_match(self):
        question = clean_text(
            self.question.get("1.0", "end")
        )

        self.results.delete("1.0", "end")

        if not question:
            self.results.insert("end", "Enter a question first.")
            return

        best = None
        best_score = 0

        for item in self.history:
            saved = clean_text(item["question"])

            score = difflib.SequenceMatcher(
                None,
                question,
                saved
            ).ratio()

            if score > best_score:
                best_score = score
                best = item

        if best and best_score >= 0.65:
            self.results.insert(
                "end",
                "POSSIBLE SAVED MATCH\n\n"
                + best["question"]
                + "\n\nSaved answer: "
                + best["answer"]
                + "\n\nMatch similarity: "
                + str(round(best_score * 100))
                + "%"
            )
        else:
            self.results.insert(
                "end",
                "No close saved match found.\n"
                "Add this question to your practice history."
            )

    def clear_screenshot(self):
        self.screenshot = None
        self.photo = None

        self.preview.configure(
            image=None,
            text="Screenshot preview"
        )

        self.detected.delete("1.0", "end")
        self.status.configure(text="Screenshot cleared")


if __name__ == "__main__":
    app = FreeScanner()
    app.mainloop()
