# Audio to Text

Drag-and-drop desktop app that transcribes audio files (`.ogg`, `.mp3`, `.wav`, `.m4a`, `.flac`, ...) to text, fully offline using [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (a fast local reimplementation of OpenAI Whisper). No API keys, no internet required after the model is downloaded once.

## Setup

Requires Python 3.9+ and `ffmpeg` (already detected on this machine at `/opt/homebrew/bin/ffmpeg`).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python3 app.py
```

Drag `.ogg` (or other supported audio) files onto the window, or use "Browse files...". Each file is transcribed locally; the text is shown in the log and saved next to the audio file as `<filename>.txt`.

## Model sizes

Pick a model from the dropdown before dropping files. Larger = more accurate, slower, bigger download (cached after first use in `~/.cache/huggingface`):

- `tiny` — fastest, least accurate
- `base` — good default balance
- `small`
- `medium`
- `large-v3` — best accuracy, slowest, ~3GB download

The first transcription with a given model size downloads it automatically.
