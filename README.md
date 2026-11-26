# The Roots We Remember

An AI-assisted historical documentary short exploring African cultural heritage, knowledge systems, historical change, cultural preservation, and rediscovery.

## Final deliverables

- `outputs/the-roots-we-remember-vertical.mp4` — vertical 9:16 version
- `outputs/the-roots-we-remember-horizontal.mp4` — horizontal 16:9 version
- Eight AI-generated scene images
- Eight synthetic narration recordings
- English subtitles
- Background music and an AI-assisted end card

## Technology

- Python
- Cloudflare Workers AI — FLUX.1 Schnell
- Google Gemini TTS — Kore voice
- FFmpeg and FFprobe
- JSON Schema
- SHA-256 hashing for generation caches

## Project structure

```text
heritage-short/
├── assets/
│   ├── audio/
│   ├── images/
│   └── music/
├── outputs/
├── pipeline/
│   ├── generate_images.py
│   ├── generate_narration.py
│   ├── assemble.py
│   └── validate.py
├── schema/
│   └── storyboard.schema.json
├── storyboard.json
├── runs.jsonl
├── README.md
├── ARCHITECTURE.md
├── DESIGN.md
├── EXPERIMENTS.md
├── FAILURES.md
├── COSTS.md
└── ETHICS.md
```

## Setup

Install the required Python packages:

```powershell
pip install google-genai python-dotenv requests jsonschema
```

Install FFmpeg and make sure `ffmpeg` and `ffprobe` are available in your PATH.

Create a `.env` file in the project root with your own credentials:

```text
CLOUDFLARE_ACCOUNT_ID=your_account_id
CLOUDFLARE_API_TOKEN=your_api_token
GEMINI_API_KEY=your_gemini_api_key
```

Do not publish `.env` or expose API credentials.

## Running the pipeline

Validate the storyboard:

```powershell
python .\pipeline\validate.py
```

Generate images:

```powershell
python .\pipeline\generate_images.py
```

Generate narration:

```powershell
python .\pipeline\generate_narration.py
```

Generate only one scene:

```powershell
python .\pipeline\generate_images.py --shot s01
python .\pipeline\generate_narration.py --shot s01
```

Assemble both final versions:

```powershell
python .\pipeline\assemble.py
```

## Caching and generation logs

Image and narration generation use SHA-256 hashes. If a scene's prompt or narration has not changed and its output exists, generation is skipped. This avoids unnecessary API requests and supports individual scene regeneration.

Generation events are appended to `runs.jsonl`.

## Implementation note

The image and narration generators support per-shot caching and selective regeneration. The current assembly script rebuilds both complete video versions when run.
