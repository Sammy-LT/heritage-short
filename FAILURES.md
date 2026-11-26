# Failures and Resolutions

## Network and API access

During development, DNS and proxy restrictions prevented reliable access to some Google API endpoints. Network checks showed that external hostname resolution was not consistently working.

Narration generation was continued when API connectivity became available. The narration generator includes retry handling for temporary failures.

## Narration generation delay

One scene's narration generation took longer than expected. The output file was checked to determine whether audio had been written before attempting another generation.

The generator writes the output after receiving valid audio and uses a cache to avoid unnecessary repeated requests.

## Music-generation environment

ACE-Step 1.5 was considered for music generation, but the local setup was not practical in the available environment and time. The hosted option considered required payment.

The project therefore uses a selected Pixabay instrumental track. This decision is documented in `EXPERIMENTS.md`.

## FFmpeg audio-input issue

An earlier assembly attempt failed because the audio filter graph referenced an audio stream that was not connected to the expected input.

The assembly command was corrected to provide narration and music as explicit FFmpeg inputs and to reference the corresponding audio streams. Both final video versions were subsequently generated successfully.

## Current limitation

The assembly script recreates all scene clips and both complete exports when run. Image and narration generation support per-shot caching, but final video assembly is not incremental.
