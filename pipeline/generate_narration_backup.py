
import os
import json
import hashlib
import argparse
import base64

from pathlib import Path
from datetime import datetime, timezone

from dotenv import load_dotenv
from google import genai

# Project paths
ROOT = Path(__file__).resolve().parent.parent
STORYBOARD = ROOT / "storyboard.json"
AUDIO_DIR = ROOT / "assets" / "audio"
CACHE_FILE = AUDIO_DIR / "narration_cache.json"
LOG_FILE = ROOT / "runs.jsonl"

AUDIO_DIR.mkdir(parents=True, exist_ok=True)

# Load environment variables
load_dotenv(ROOT / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY missing from .env")

# TTS settings
MODEL = "gemini-3.8-flash-tts"
VOICE = "Kore"

STYLE = (
    "Warm, thoughtful historical documentary narrator. "
    "Clear English pronunciation, measured pace, "
    "natural pauses, emotionally engaging but not exaggerated. "
    "Calm and reflective storytelling delivery."
)

# Use the v1beta API
client = genai.Client(
    api_key=API_KEY,
    http_options={"api_version": "v1beta"}
)


def load_json(path, default):
    if path.exists():
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)


def log_run(data):
    with open(LOG_FILE, "a", encoding="utf-8") as file:
        file.write(json.dumps(data) + "\n")


storyboard = load_json(STORYBOARD, {})
cache = load_json(CACHE_FILE, {})


def generate_narration(shot, force=False):
    shot_id = shot["id"]
    narration = shot["narration"]

    output_file = AUDIO_DIR / f"{shot_id}.wav"

    # Create a hash for caching
    content = narration + MODEL + VOICE + STYLE

    narration_hash = hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()

    # Skip unchanged narration
    if (
        output_file.exists()
        and cache.get(shot_id) == narration_hash
        and not force
    ):
        print(f"{shot_id}: Unchanged. Skipping.")
        return

    print(f"\nGenerating narration for {shot_id}...")

    try:
        interaction = client.interactions.create(
            model=MODEL,

            input=[
                {
                    "type": "user_input",
                    "content": [
                        {
                            "type": "text",
                            "text": narration,
                            "annotations": [
                                {
                                    "type": "speech_metadata",
                                    "style": STYLE
                                }
                            ]
                        }
                    ]
                }
            ],

            response_format={
                "type": "audio"
            },

            generation_config={
                "speech_config": [
                    {
                        "voice": VOICE
                    }
                ]
            }
        )

        # Extract generated audio
        if not interaction.output_audio:
            raise RuntimeError(
                "Gemini returned no audio. Check the model response."
            )

        audio_bytes = base64.b64decode(
            interaction.output_audio.data
        )

        if not audio_bytes:
            raise RuntimeError("Generated audio is empty.")

        # Save the WAV recording
        output_file.write_bytes(audio_bytes)

        # Update cache after successful generation
        cache[shot_id] = narration_hash
        save_json(CACHE_FILE, cache)

        log_run({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "shot_id": shot_id,
            "model": MODEL,
            "voice": VOICE,
            "status": "success",
            "narration_hash": narration_hash,
            "output": str(output_file.relative_to(ROOT))
        })

        print(f"{shot_id}: Saved {output_file.name}")

    except Exception as error:
        log_run({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "shot_id": shot_id,
            "model": MODEL,
            "status": "failed",
            "narration_hash": narration_hash,
            "error": str(error)
        })

        print(f"{shot_id}: ERROR - {error}")
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--shot",
        help="Generate one shot, e.g. s01"
    )

    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate even if unchanged"
    )

    args = parser.parse_args()

    shots = storyboard.get("shots", [])

    if args.shot:
        shots = [
            shot for shot in shots
            if shot["id"] == args.shot
        ]

        if not shots:
            raise ValueError("Shot not found: " + args.shot)

    for shot in shots:
        generate_narration(shot, force=args.force)

    print("\nNarration generation completed!")
