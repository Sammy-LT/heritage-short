# Architecture

## Overview

The project uses a storyboard-driven pipeline. `storyboard.json` is the source of truth for the film's title, visual style, character guidance, scenes, narration, and scene durations.

## Pipeline stages

1. Storyboard validation
2. AI image generation
3. AI narration generation
4. Audio preparation
5. Video scene creation
6. Subtitle generation
7. Music mixing and ducking
8. Export in two aspect ratios

## Image generation

`pipeline/generate_images.py` sends scene prompts to Cloudflare Workers AI using `@cf/black-forest-labs/flux-1-schnell`.

Each image prompt combines the global visual style, character guidance, and the individual scene description. A SHA-256 hash is used to detect unchanged prompts. Images are stored in `assets/images/`, and hashes are stored in `assets/images/image_cache.json`.

The script supports `--shot` to generate or check one scene at a time.

## Narration generation

`pipeline/generate_narration.py` uses the Gemini TTS model `gemini-3.8-flash-tts` with the Kore voice.

The narration text, model, voice, and delivery style are hashed together. If the output exists and the hash is unchanged, generation is skipped. The script supports retries and a `--shot` argument. Generation attempts and outcomes are appended to `runs.jsonl`.

## Video assembly

`pipeline/assemble.py` uses FFmpeg and FFprobe.

It prepares narration audio, applies a playback speed factor of 1.065, measures scene durations, and creates eight scene clips for each aspect ratio. A slow zoom effect adds movement to the still images.

The script creates English subtitle files in ASS format and burns them into the exported videos. It adds a 2.5-second end card.

## Audio processing

Narration and background music are mixed using FFmpeg. Music volume is set to 0.22. Sidechain compression reduces music while narration is present. The mix uses a threshold of 0.02, ratio of 6, attack of 300 ms, and release of 1500 ms. Loudness normalization targets -14 LUFS and -1 dB true peak.

## Outputs

- `outputs/the-roots-we-remember-vertical.mp4`
- `outputs/the-roots-we-remember-horizontal.mp4`

## Validation and limitations

`pipeline/validate.py` checks `storyboard.json` against `schema/storyboard.schema.json` and reports the total storyboard duration.

Image and narration generation support per-shot caching and selective regeneration. The current assembler rebuilds both complete video versions rather than reusing cached final scene clips.
