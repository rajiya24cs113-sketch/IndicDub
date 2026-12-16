import os
import sys
import json
import glob
import re
import tempfile
import subprocess

from dotenv import load_dotenv
from sarvamai import SarvamAI
from sarvamai.play import save


# ---------------- CONFIGURATION ----------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

WAV2LIP_DIR = os.path.join(BASE_DIR, "Wav2Lip")
WAV2LIP_SCRIPT = os.path.join(WAV2LIP_DIR, "inference.py")
CHECKPOINT = os.path.join(
    WAV2LIP_DIR, "checkpoints", "wav2lip_gan.pth"
)

load_dotenv(os.path.join(BASE_DIR, ".env"))

API_KEY = os.getenv("SARVAM_API_KEY")

if not API_KEY:
    raise ValueError("SARVAM_API_KEY not found in .env")

client = SarvamAI(api_subscription_key=API_KEY)


# ---------------- LANGUAGES ----------------

LANGUAGES = {
    "Assamese": "as-IN",
    "Bengali": "bn-IN",
    "Bodo": "brx-IN",
    "Dogri": "doi-IN",
    "English": "en-IN",
    "Gujarati": "gu-IN",
    "Hindi": "hi-IN",
    "Kannada": "kn-IN",
    "Kashmiri": "ks-IN",
    "Konkani": "kok-IN",
    "Maithili": "mai-IN",
    "Malayalam": "ml-IN",
    "Manipuri": "mni-IN",
    "Marathi": "mr-IN",
    "Nepali": "ne-IN",
    "Odia": "od-IN",
    "Punjabi": "pa-IN",
    "Sanskrit": "sa-IN",
    "Santali": "sat-IN",
    "Sindhi": "sd-IN",
    "Tamil": "ta-IN",
    "Telugu": "te-IN",
    "Urdu": "ur-IN",
    "Tulu (Experimental)": None
}


TTS_LANGUAGES = [
    "English", "Hindi", "Bengali", "Gujarati",
    "Kannada", "Malayalam", "Marathi", "Odia",
    "Punjabi", "Tamil", "Telugu"
]


VOICE_OPTIONS = {
    "Male": {
        "English": "ratan",
        "Hindi": "shubh",
        "Bengali": "rehan",
        "Gujarati": "ratan",
        "Kannada": "shubh",
        "Malayalam": "shubh",
        "Marathi": "ratan",
        "Odia": "shubh",
        "Punjabi": "mani",
        "Tamil": "ratan",
        "Telugu": "shubh"
    },
    "Female": {
        "English": "ishita",
        "Hindi": "priya",
        "Bengali": "roopa",
        "Gujarati": "priya",
        "Kannada": "neha",
        "Malayalam": "pooja",
        "Marathi": "priya",
        "Odia": "ritu",
        "Punjabi": "roopa",
        "Tamil": "ishita",
        "Telugu": "neha"
    }
}


# ---------------- SUBTITLE HELPERS ----------------

def format_srt_time(seconds):
    milliseconds = int(round(seconds * 1000))
    hours = milliseconds // 3600000
    milliseconds %= 3600000
    minutes = milliseconds // 60000
    milliseconds %= 60000
    secs = milliseconds // 1000
    milliseconds %= 1000

    return (
        f"{hours:02}:{minutes:02}:"
        f"{secs:02},{milliseconds:03}"
    )


def write_srt(subtitles, output_path):
    with open(output_path, "w", encoding="utf-8") as file:
        for index, subtitle in enumerate(subtitles, start=1):
            start = format_srt_time(subtitle["start"])
            end = format_srt_time(subtitle["end"])

            file.write(f"{index}\n")
            file.write(f"{start} --> {end}\n")
            file.write(f"{subtitle['text']}\n\n")


def create_sentence_segments(words):
    segments = []
    current_words = []

    for word in words:
        text = word.get("text", "")
        start = word.get("start")
        end = word.get("end")

        if not text or start is None or end is None:
            continue

        current_words.append({
            "text": text,
            "start": float(start),
            "end": float(end)
        })

        if re.search(r'[.!?।॥]$', text.strip()):
            segments.append({
                "text": " ".join(
                    item["text"] for item in current_words
                ),
                "start": current_words[0]["start"],
                "end": current_words[-1]["end"]
            })
            current_words = []

    if current_words:
        segments.append({
            "text": " ".join(
                item["text"] for item in current_words
            ),
            "start": current_words[0]["start"],
            "end": current_words[-1]["end"]
        })

    return segments


def create_fallback_segments(transcript, duration):
    sentences = re.split(
        r'(?<=[.!?।॥])\s+',
        transcript.strip()
    )

    sentences = [s.strip() for s in sentences if s.strip()]

    if not sentences:
        return []

    total_words = sum(len(s.split()) for s in sentences)

    if not total_words:
        return []

    segments = []
    current_time = 0.0

    for sentence in sentences:
        proportion = len(sentence.split()) / total_words
        segment_duration = duration * proportion

        segments.append({
            "text": sentence,
            "start": current_time,
            "end": current_time + segment_duration
        })

        current_time += segment_duration

    return segments


def make_both_subtitles(original, translated):
    combined = []

    for index in range(max(len(original), len(translated))):
        original_text = (
            original[index]["text"]
            if index < len(original) else ""
        )

        translated_text = (
            translated[index]["text"]
            if index < len(translated) else ""
        )

        if index < len(translated):
            start = translated[index]["start"]
            end = translated[index]["end"]
        else:
            start = original[index]["start"]
            end = original[index]["end"]

        combined.append({
            "start": start,
            "end": end,
            "text": original_text + "\n" + translated_text
        })

    return combined


# ---------------- FFMPEG HELPER ----------------

def run_command(command, cwd=None):
    result = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise RuntimeError(
            result.stderr[-2500:] if result.stderr
            else "Command failed."
        )

    return result


# ---------------- MAIN VIDEO DUBBING ----------------

def dub_video(
    uploaded_file,
    source_language,
    target_language,
    voice_gender,
    subtitle_option="Translated Subtitles"
):

    temp_dir = tempfile.mkdtemp(prefix="indicdub_")

    video_path = os.path.join(temp_dir, "input.mp4")
    audio_path = os.path.join(temp_dir, "original.wav")
    dubbed_audio_path = os.path.join(temp_dir, "dubbed.wav")

    lipsync_input_path = os.path.join(temp_dir, "lipsync_input_360p_20fps.mp4")
    lipsync_path = os.path.join(temp_dir, "lipsynced.mp4")
    output_path = os.path.join(temp_dir, "IndicDub_Output.mp4")

    transcript_dir = os.path.join(temp_dir, "transcript")
    os.makedirs(transcript_dir, exist_ok=True)

    original_srt_path = os.path.join(
        temp_dir, "original_subtitles.srt"
    )

    translated_srt_path = os.path.join(
        temp_dir, "translated_subtitles.srt"
    )

    final_srt_path = os.path.join(
        temp_dir, "final_subtitles.srt"
    )

    try:

        # 1. VALIDATION

        if source_language == target_language:
            raise ValueError(
                "Please select two different languages."
            )

        if source_language == "Tulu (Experimental)":
            raise ValueError(
                "Tulu speech recognition is not yet supported."
            )

        if target_language == "Tulu (Experimental)":
            raise ValueError(
                "Tulu voice generation is not yet supported."
            )

        if target_language not in TTS_LANGUAGES:
            raise ValueError(
                "Voice generation is unavailable for this language."
            )

        if voice_gender not in VOICE_OPTIONS:
            raise ValueError("Invalid voice selection.")

        if not os.path.isfile(WAV2LIP_SCRIPT):
            raise FileNotFoundError(
                "Wav2Lip inference.py was not found."
            )

        if not os.path.isfile(CHECKPOINT):
            raise FileNotFoundError(
                "Wav2Lip checkpoint was not found: " + CHECKPOINT
            )

        # 2. SAVE UPLOADED VIDEO

        with open(video_path, "wb") as file:
            file.write(uploaded_file.getvalue())

        # 3. EXTRACT ORIGINAL AUDIO

        run_command([
            "ffmpeg", "-y",
            "-i", video_path,
            "-vn",
            "-ac", "1",
            "-ar", "16000",
            audio_path
        ])

        # 4. GET VIDEO DURATION

        duration_result = run_command([
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            video_path
        ])

        video_duration = float(duration_result.stdout.strip())

        # 5. SPEECH RECOGNITION

        parameters = {
            "model": "saaras:v4",
            "mode": "transcribe",
            "timestamp_granularity": "word"
        }

        if source_language != "Auto Detect":
            parameters["language_code"] = LANGUAGES[source_language]

        job = client.speech_to_text_job.create_job(**parameters)

        job.upload_files(file_paths=[audio_path])
        job.start()

        job.wait_until_complete(
            poll_interval=5,
            timeout=1800
        )

        file_results = job.get_file_results()

        if not file_results["successful"]:
            raise RuntimeError(
                f"Transcription failed: {file_results['failed']}"
            )

        job.download_outputs(output_dir=transcript_dir)

        json_files = glob.glob(
            os.path.join(transcript_dir, "**", "*.json"),
            recursive=True
        )

        if not json_files:
            raise RuntimeError("Transcription JSON was not found.")

        with open(json_files[0], "r", encoding="utf-8") as file:
            data = json.load(file)

        transcript = data.get("transcript", "")

        if not transcript:
            raise ValueError("No speech was detected.")

        # 6. DETECT LANGUAGE

        if source_language == "Auto Detect":
            source_code = data.get("language_code")

            if not source_code:
                raise ValueError("Could not detect the source language.")
        else:
            source_code = LANGUAGES[source_language]

        # 7. CREATE ORIGINAL SUBTITLES

        original_segments = create_sentence_segments(
            data.get("words", [])
        )

        if not original_segments:
            original_segments = create_fallback_segments(
                transcript, video_duration
            )

        if not original_segments:
            raise ValueError("Could not create subtitle timings.")

        write_srt(original_segments, original_srt_path)

        # 8. TRANSLATE SENTENCES

        translated_segments = []
        translated_parts = []

        for segment in original_segments:

            result = client.text.translate(
                input=segment["text"],
                source_language_code=source_code,
                target_language_code=LANGUAGES[target_language],
                model="sarvam-translate:v1"
            )

            translated = result.translated_text

            if not translated:
                translated = segment["text"]

            translated_parts.append(translated)

            translated_segments.append({
                "text": translated,
                "start": segment["start"],
                "end": segment["end"]
            })

        translated_text = " ".join(translated_parts)

        write_srt(translated_segments, translated_srt_path)

        # 9. GENERATE SENTENCE-WISE DUBBED AUDIO WITH TIMING ALIGNMENT

        speaker = VOICE_OPTIONS[voice_gender][target_language]

        audio_inputs = []
        filter_parts = []

        for index, segment in enumerate(translated_segments):
            sentence_text = segment["text"].strip()
            if not sentence_text:
                continue

            segment_audio_path = os.path.join(
                temp_dir, f"sentence_{index:04d}.wav"
            )

            speech = client.text_to_speech.convert(
                text=sentence_text[:2500],
                language_code=LANGUAGES[target_language],
                model="bulbul:v3",
                speaker=speaker
            )
            save(speech, segment_audio_path)

            if not os.path.isfile(segment_audio_path):
                raise RuntimeError(
                    f"Speech generation failed for sentence {index + 1}."
                )

            # Measure generated sentence audio.
            clip_result = run_command([
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                segment_audio_path
            ])
            clip_duration = float(clip_result.stdout.strip())

            # Fit each translated sentence into its original speech interval.
            segment_start = max(0.0, float(segment["start"]))
            segment_end = min(
                video_duration, float(segment["end"])
            )
            slot_duration = segment_end - segment_start

            if slot_duration <= 0 or clip_duration <= 0:
                continue

            # atempo > 1 speeds up; atempo < 1 slows down.
            # Keep adjustment moderate to avoid badly distorted speech.
            tempo = max(
                0.75, min(1.50, clip_duration / slot_duration)
            )
            delay_ms = int(segment_start * 1000)

            audio_inputs.extend(["-i", segment_audio_path])
            filter_parts.append(
                f"[{len(filter_parts)}:a]"
                f"atempo={tempo:.4f},"
                f"apad,atrim=duration={slot_duration:.3f},"
                f"adelay={delay_ms}|{delay_ms},"
                f"aformat=sample_rates=16000:channel_layouts=mono"
                f"[a{len(filter_parts)}]"
            )

        if not filter_parts:
            raise RuntimeError("No valid translated audio segments were generated.")

        audio_labels = "".join(
            f"[a{i}]" for i in range(len(filter_parts))
        )
        filter_complex = (
            ";".join(filter_parts)
            + ";"
            + audio_labels
            + f"amix=inputs={len(filter_parts)}:duration=longest:"
              f"dropout_transition=0,apad,atrim=duration={video_duration:.3f}"
              "[out]"
        )

        run_command([
            "ffmpeg", "-y",
            *audio_inputs,
            "-filter_complex", filter_complex,
            "-map", "[out]",
            "-c:a", "pcm_s16le",
            "-ar", "16000",
            "-ac", "1",
            dubbed_audio_path
        ])

        if not os.path.isfile(dubbed_audio_path):
            raise RuntimeError("Aligned dubbed audio was not generated.")

        # 10. FAST DEMO MODE: SKIP WAV2LIP
        # Keep the original video and replace its audio with the translated voice.
        # This is much faster on CPU, but does not animate lip movements.

        run_command([
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", dubbed_audio_path,
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            lipsync_path
        ])

        if not os.path.isfile(lipsync_path):
            raise RuntimeError("Could not combine the original video with dubbed audio.")

        # 12. SELECT SUBTITLE CONTENT

        if subtitle_option == "Original Subtitles":
            selected_segments = original_segments

        elif subtitle_option == "Both":
            selected_segments = make_both_subtitles(
                original_segments,
                translated_segments
            )

        else:
            selected_segments = translated_segments

        write_srt(selected_segments, final_srt_path)

        # 13. BURN SUBTITLES PERMANENTLY INTO VIDEO

        run_command([
            "ffmpeg", "-y",
            "-i", lipsync_path,
            "-vf", "subtitles=final_subtitles.srt",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "23",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            output_path
        ], cwd=temp_dir)

        if not os.path.isfile(output_path):
            raise RuntimeError("Final video was not created.")

        # 14. RETURN RESULTS

        return (
            transcript,
            translated_text,
            output_path,
            {
                "original_subtitles": original_srt_path,
                "translated_subtitles": translated_srt_path,
                "message": (
                    "Subtitles have been permanently burned "
                    "into the final video."
                )
            }
        )

    except subprocess.CalledProcessError as error:
        details = (
            error.stderr.decode(errors="replace")
            if error.stderr else str(error)
        )
        raise RuntimeError(
            "Video processing failed: " + details[-2000:]
        )

    except Exception:
        raise