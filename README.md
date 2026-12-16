# VoiceDub AI — Mini Project

A Streamlit web application for uploading a video, selecting its original language,
choosing one or more Indian target languages, and downloading dubbed video and SRT
subtitle exports using Sarvam AI's Dubbing API.

## Important implementation note

The project synopsis describes a modular pipeline using Whisper ASR, translation,
Edge-TTS, audio-duration alignment, FFmpeg, and Wav2Lip. This runnable version uses
Sarvam AI's managed Dubbing API for the dubbing pipeline. It supports speaker voice
preservation and returns dubbed video/subtitle exports. The internal stages are
handled by Sarvam rather than implemented as separate local Python modules.

If your evaluator requires separate Whisper, translation, Edge-TTS, WSOLA, FFmpeg,
and Wav2Lip modules specifically, this version is a working MVP, not a literal
implementation of every named component in the methodology slide.

## Requirements

- Windows 10/11
- Python 3.10 or newer
- A Sarvam AI API key
- Internet connection
- A short test video with clear speech

## Setup on Windows PowerShell

Open PowerShell in the `team_8` folder.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, run this once in the same terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Add your API key

1. In VS Code, open the `team_8` folder.
2. Create a file named `.env` in the same folder as `app.py`.
3. Add this line, replacing the text with your actual key:

```text
SARVAM_API_KEY="your_real_key_here"
```

Do not share the `.env` file or upload it to GitHub. Do not paste your API key into `app.py`.

## Run the project

```powershell
python -m streamlit run app.py
```

A browser tab opens. Upload a short MP4, select its source language, choose a target
language (for example Kannada), tick the API usage confirmation, and click
**Start AI Dubbing**. Wait for processing and download the MP4 and SRT.

## Supported target languages in this UI

English, Hindi, Bengali, Gujarati, Kannada, Malayalam, Marathi, Odia, Punjabi,
Tamil, Telugu, and Assamese.

The API supports a broader set of source languages than target languages. This UI
shows common source choices plus auto-detect. Tulu is not included as a supported
target language.

## Cost and testing

Dubbing can use free allowance or paid API credits. Pricing depends on account plan,
media duration, and number of target languages. Check the Sarvam dashboard before
submitting. For the first test, use a 10–30 second video and only one target language.

## Folder structure

```text
team_8/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
└── outputs/
```

## Troubleshooting

- `SARVAM_API_KEY was not found`: ensure `.env` is beside `app.py` and the variable
  name is exactly `SARVAM_API_KEY`.
- `ModuleNotFoundError`: activate `.venv`, then run `python -m pip install -r requirements.txt`.
- `403` or authentication error: verify the API key and account access.
- `429`: account rate/credit limit may have been reached; check Sarvam dashboard.
- Job failed: try a shorter video with clear speech and select the correct source language.
- PowerShell says `streamlit` is not recognized: run it as
  `python -m streamlit run app.py`.
