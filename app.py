#!/usr/bin/env python3
"""Drag-and-drop audio-to-text transcriber, powered by faster-whisper (fully local, no API)."""

import os
import queue
import threading
import traceback

import tkinter as tk
from tkinter import filedialog, ttk

from tkinterdnd2 import DND_FILES, TkinterDnD

SUPPORTED_EXTENSIONS = {".ogg", ".mp3", ".wav", ".m4a", ".flac", ".mp4", ".mov", ".webm"}
MODEL_SIZES = ["tiny", "base", "small", "medium", "large-v3"]
LANGUAGES = ["auto", "en", "es", "fr", "de", "it", "pt", "ja", "zh", "ko", "ru"]


class TranscriberApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Audio to Text (offline Whisper)")
        self.root.geometry("720x520")
        self.root.minsize(560, 400)

        self.work_queue = queue.Queue()
        self.result_queue = queue.Queue()
        self.model = None
        self.model_size_loaded = None
        self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.worker_thread.start()

        self._build_ui()
        self.root.after(150, self._poll_results)

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill="x")

        ttk.Label(top, text="Model:").pack(side="left")
        self.model_var = tk.StringVar(value="base")
        model_combo = ttk.Combobox(
            top, textvariable=self.model_var, values=MODEL_SIZES, width=10, state="readonly"
        )
        model_combo.pack(side="left", padx=(4, 16))

        ttk.Label(top, text="Language:").pack(side="left")
        self.lang_var = tk.StringVar(value="auto")
        lang_combo = ttk.Combobox(
            top, textvariable=self.lang_var, values=LANGUAGES, width=8, state="readonly"
        )
        lang_combo.pack(side="left", padx=(4, 16))

        browse_btn = ttk.Button(top, text="Browse files...", command=self._browse_files)
        browse_btn.pack(side="left")

        self.drop_frame = tk.Label(
            self.root,
            text="Drag & drop audio files here (.ogg, .mp3, .wav, .m4a, .flac, ...)",
            relief="ridge",
            borderwidth=2,
            bg="#f0f0f0",
            fg="#444444",
            height=4,
            font=("Helvetica", 13),
        )
        self.drop_frame.pack(fill="x", padx=10, pady=(0, 10))

        self.drop_frame.drop_target_register(DND_FILES)
        self.drop_frame.dnd_bind("<<Drop>>", self._on_drop)

        self.log = tk.Text(self.root, wrap="word", state="disabled", font=("Menlo", 11))
        self.log.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        scrollbar = ttk.Scrollbar(self.log, command=self.log.yview)
        self.log.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        self.status_var = tk.StringVar(value="Ready.")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, anchor="w", padding=(10, 4))
        status_bar.pack(fill="x")

    def _browse_files(self):
        paths = filedialog.askopenfilenames(
            title="Select audio files",
            filetypes=[("Audio files", " ".join(f"*{ext}" for ext in SUPPORTED_EXTENSIONS)), ("All files", "*.*")],
        )
        self._enqueue_files(paths)

    def _on_drop(self, event):
        paths = self.root.tk.splitlist(event.data)
        self._enqueue_files(paths)

    def _enqueue_files(self, paths):
        valid = []
        for path in paths:
            ext = os.path.splitext(path)[1].lower()
            if ext in SUPPORTED_EXTENSIONS and os.path.isfile(path):
                valid.append(path)
            else:
                self._append_log(f"Skipping unsupported file: {path}\n")

        if not valid:
            return

        model_size = self.model_var.get()
        language = None if self.lang_var.get() == "auto" else self.lang_var.get()

        for path in valid:
            self.work_queue.put((path, model_size, language))
            self._append_log(f"Queued: {os.path.basename(path)}\n")

    def _worker_loop(self):
        while True:
            path, model_size, language = self.work_queue.get()
            try:
                self._ensure_model(model_size)
                self.result_queue.put(("status", f"Transcribing {os.path.basename(path)}..."))
                text = self._transcribe(path, language)
                out_path = os.path.splitext(path)[0] + ".txt"
                with open(out_path, "w", encoding="utf-8") as f:
                    f.write(text)
                self.result_queue.put(("done", path, out_path, text))
            except Exception as exc:
                self.result_queue.put(("error", path, str(exc), traceback.format_exc()))
            finally:
                self.work_queue.task_done()

    def _ensure_model(self, model_size):
        if self.model is not None and self.model_size_loaded == model_size:
            return
        from faster_whisper import WhisperModel

        self.result_queue.put(("status", f"Loading model '{model_size}' (first run downloads it)..."))
        self.model = WhisperModel(model_size, device="auto", compute_type="auto")
        self.model_size_loaded = model_size

    def _transcribe(self, path, language):
        segments, _info = self.model.transcribe(path, language=language, vad_filter=True)
        return "".join(segment.text for segment in segments).strip()

    def _poll_results(self):
        try:
            while True:
                item = self.result_queue.get_nowait()
                kind = item[0]
                if kind == "status":
                    self.status_var.set(item[1])
                elif kind == "done":
                    _, path, out_path, text = item
                    self._append_log(f"\n=== {os.path.basename(path)} -> {os.path.basename(out_path)} ===\n")
                    self._append_log(text + "\n")
                    self.status_var.set(f"Saved: {out_path}")
                elif kind == "error":
                    _, path, err, tb = item
                    self._append_log(f"\n!!! Error on {os.path.basename(path)}: {err}\n")
                    self.status_var.set(f"Error: {err}")
        except queue.Empty:
            pass
        self.root.after(150, self._poll_results)

    def _append_log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text)
        self.log.see("end")
        self.log.configure(state="disabled")


def main():
    root = TkinterDnD.Tk()
    TranscriberApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
