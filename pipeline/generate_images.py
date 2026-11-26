
import os
import json
import base64
import hashlib
import argparse
import requests

from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
IMAGE_DIR = ROOT / "assets" / "images"
STORYBOARD = ROOT / "storyboard.json"
LOG_FILE = ROOT / "runs.jsonl"
CACHE_FILE = IMAGE_DIR / "image_cache.json"

load_dotenv(ROOT / ".env")

ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")
API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN")

if not ACCOUNT_ID or not API_TOKEN:
    raise RuntimeError("Cloudflare credentials missing in .env")

MODEL = "@cf/black-forest-labs/flux-1-schnell"

API_URL = (
    f"https://api.cloudflare.com/client/v4/accounts/"
    f"{ACCOUNT_ID}/ai/run/{MODEL}"
)

HEADERS = {
    "Authorization": f"Bearer {API_TOKEN}",
    "Content-Type": "application/json"
}

IMAGE_DIR.mkdir(parents=True, exist_ok=True)


def load_json(path, default):
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default


def save_cache(cache):
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2)


def log_run(data):
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(data) + "\n")


storyboard = load_json(STORYBOARD, {})
cache = load_json(CACHE_FILE, {})


def generate_image(shot, force=False):
    shot_id = shot["id"]
    output_file = IMAGE_DIR / f"{shot_id}.jpg"

    prompt = (
        f"{storyboard['style_block']}. "
        f"Visual guidance: {storyboard['character']}. "
        f"Scene: {shot['image_prompt']}. "
        "Cinematic historical documentary illustration. "
        "No text, captions, logos or watermarks."
    )

    prompt_hash = hashlib.sha256(
        prompt.encode("utf-8")
    ).hexdigest()

    if (
        output_file.exists()
        and cache.get(shot_id) == prompt_hash
        and not force
    ):
        print(f"{shot_id}: Unchanged. Skipping.")
        return

    print(f"{shot_id}: Generating...")

    try:
        response = requests.post(
            API_URL,
            headers=HEADERS,
            json={
                "prompt": prompt,
                "steps": 4
            },
            timeout=180
        )

        response.raise_for_status()
        result = response.json()

        if not result.get("success"):
            raise RuntimeError(str(result.get("errors")))

        image_data = result["result"]["image"]
        image_bytes = base64.b64decode(image_data)

        # Write image only after successful generation
        output_file.write_bytes(image_bytes)

        cache[shot_id] = prompt_hash
        save_cache(cache)

        log_run({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "shot_id": shot_id,
            "model": MODEL,
            "status": "success",
            "prompt_hash": prompt_hash,
            "output": str(output_file.relative_to(ROOT))
        })

        print(f"{shot_id}: Saved {output_file.name}")

    except Exception as error:
        log_run({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "shot_id": shot_id,
            "model": MODEL,
            "status": "failed",
            "prompt_hash": prompt_hash,
            "error": str(error)
        })

        print(f"{shot_id}: Failed - {error}")
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--shot", help="Generate one shot, e.g. s01")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    shots = storyboard.get("shots", [])

    if args.shot:
        shots = [s for s in shots if s["id"] == args.shot]

        if not shots:
            raise ValueError("Shot not found: " + args.shot)

    for shot in shots:
        generate_image(shot, force=args.force)

    print("\nImage generation completed.")
