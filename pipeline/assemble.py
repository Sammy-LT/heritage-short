import json
import subprocess
import textwrap
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
AUDIO = ROOT / "assets" / "audio"
IMAGES = ROOT / "assets" / "images"
OUTPUT = ROOT / "outputs"
TEMP = ROOT / "temp"
FFMPEG = "ffmpeg"
FFPROBE = "ffprobe"
SPEED = 1.065
FPS = 30
ENDCARD_SECONDS = 2.5
def run(command):
    subprocess.run(command, check=True)
def duration(path):
    result = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries",
         "format=duration", "-of", "default=noprint_wrappers=1:nokey=1",
         str(path)],
        capture_output=True, text=True, check=True
    )
    return float(result.stdout.strip())
def timestamp(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours}:{minutes:02d}:{secs:05.2f}"
def make_ass(shots, durations, output_path, font_size):
    lines = [
        "[Script Info]",
        "Title: The Roots We Remember",
        "ScriptType: v4.00+",
        "PlayResX: 1920",
        "PlayResY: 1080",
        "WrapStyle: 2",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, "
        "SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,Arial,{font_size},&H00FFFFFF,&H000000FF,"
        "&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,3,1,2,100,100,65,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, "
        "MarginV, Effect, Text"
    ]
    current = 0.0
    for shot, dur in zip(shots, durations):
        start = current
        end = current + dur
        current = end
        caption = "\\N".join(textwrap.wrap(shot["narration"], width=43))
        caption = caption.replace("{", r"\{").replace("}", r"\}")
        lines.append(
            f"Dialogue: 0,{timestamp(start)},{timestamp(end)},"
            f"Default,,0,0,0,,{caption}"
        )
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return current
def make_endcard(width, height, output_path):
    font = "C\\:/Windows/Fonts/arial.ttf"
    title_size = 66 if width > height else 76
    subtitle_size = 34 if width > height else 40
    title_filter = (
        f"drawtext=fontfile='{font}':"
        "text='THE ROOTS WE REMEMBER':"
        f"fontcolor=white:fontsize={title_size}:"
        "x=(w-text_w)/2:y=(h-text_h)/2-35"
    )
    subtitle_filter = (
        f"drawtext=fontfile='{font}':"
        "text='An AI-assisted film':"
        f"fontcolor=0xD8C9A5:fontsize={subtitle_size}:"
        "x=(w-text_w)/2:y=(h-text_h)/2+65"
    )
    run([
        FFMPEG, "-y",
        "-f", "lavfi",
        "-i", f"color=c=0x17231F:s={width}x{height}:r={FPS}:d={ENDCARD_SECONDS}",
        "-vf", f"{title_filter},{subtitle_filter},format=yuv420p",
        "-an", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "20", str(output_path)
    ])
def build_version(shots, voice_durations, voice_total, width, height, label):
    print(f"\nBuilding {label} version...")
    clips = []
    for index, (shot, dur) in enumerate(zip(shots, voice_durations), start=1):
        image = IMAGES / f"{shot['id']}.jpg"
        clip = TEMP / f"{label}_{shot['id']}.mp4"
        frames = max(1, round(dur * FPS))
        if not image.exists():
            raise FileNotFoundError(f"Missing image: {image}")
        zoom = (
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},"
            f"zoompan=z='min(zoom+0.0005,1.08)':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d=1:s={width}x{height}:fps={FPS},format=yuv420p"
        )
        run([
            FFMPEG, "-y", "-loop", "1", "-framerate", str(FPS),
            "-i", str(image),
            "-vf", zoom,
            "-frames:v", str(frames),
            "-an", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "20", "-pix_fmt", "yuv420p",
            str(clip)
        ])
        clips.append(clip)
        print(f"  Created scene {index}/8")
    endcard = TEMP / f"{label}_endcard.mp4"
    make_endcard(width, height, endcard)
    clips.append(endcard)
    concat_file = TEMP / f"{label}_video_list.txt"
    concat_file.write_text(
        "".join(f"file '{p.as_posix()}'\n" for p in clips),
        encoding="utf-8"
    )
    base_video = TEMP / f"{label}_base.mp4"
    run([
        FFMPEG, "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat_file),
        "-c", "copy", str(base_video)
    ])
    ass_file = OUTPUT / f"{label}_subtitles.ass"
    font_size = 42 if width > height else 26
    make_ass(shots, voice_durations, ass_file, font_size)
    ass_path = ass_file.resolve().as_posix().replace(":", r"\:")
    subtitle_filter = f"ass=filename='{ass_path}'"
    final_video = OUTPUT / (
        "the-roots-we-remember-" + label + ".mp4"
    )
    music = AUDIO / "music.mp3"
    voice = TEMP / "voice_all.wav"
    audio_filter = (
        "[1:a]apad=pad_dur=2.5,asplit=2[voice][side];"
        "[2:a]volume=0.22[music];"
        "[music][side]sidechaincompress="
        "threshold=0.02:ratio=6:attack=300:release=1500[ducked];"
        "[voice][ducked]amix=inputs=2:duration=first:"
        "weights='1 0.65',loudnorm=I=-14:TP=-1:LRA=11[a]"
    )
    run([
        FFMPEG, "-y",
        "-i", str(base_video),
        "-i", str(voice),
        "-stream_loop", "-1", "-i", str(music),
        "-filter_complex", audio_filter,
        "-vf", subtitle_filter,
        "-map", "0:v:0", "-map", "[a]",
        "-t", f"{voice_total + ENDCARD_SECONDS:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(final_video)
    ])
    print(f"Finished: {final_video}")
def main():
    OUTPUT.mkdir(exist_ok=True)
    TEMP.mkdir(exist_ok=True)
    storyboard_path = ROOT / "storyboard.json"
    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
    shots = storyboard["shots"]
    if len(shots) != 8:
        raise ValueError("Expected exactly 8 storyboard scenes.")
    processed_audio = []
    voice_durations = []
    print("Preparing narration...")
    for shot in shots:
        source = AUDIO / f"{shot['id']}.wav"
        processed = TEMP / f"{shot['id']}_fast.wav"
        if not source.exists():
            raise FileNotFoundError(f"Missing narration: {source}")
        run([
            FFMPEG, "-y", "-i", str(source),
            "-filter:a", f"atempo={SPEED}",
            "-ar", "48000", "-ac", "2",
            "-c:a", "pcm_s16le", str(processed)
        ])
        processed_audio.append(processed)
        voice_durations.append(duration(processed))
    audio_list = TEMP / "voice_list.txt"
    audio_list.write_text(
        "".join(f"file '{p.as_posix()}'\n" for p in processed_audio),
        encoding="utf-8"
    )
    voice = TEMP / "voice_all.wav"
    run([
        FFMPEG, "-y", "-f", "concat", "-safe", "0",
        "-i", str(audio_list),
        "-c:a", "pcm_s16le", str(voice)
    ])
    voice_total = duration(voice)
    total = voice_total + ENDCARD_SECONDS
    print(f"\nNarration duration: {voice_total:.2f} seconds")
    print(f"End card: {ENDCARD_SECONDS:.2f} seconds")
    print(f"Expected final duration: {total:.2f} seconds")
    if total > 90:
        raise ValueError("Final film would exceed 90 seconds.")
    build_version(shots, voice_durations, voice_total, 1080, 1920, "vertical")
    build_version(shots, voice_durations, voice_total, 1920, 1080, "horizontal")
    print("\nBOTH VIDEOS CREATED SUCCESSFULLY.")
    print(f"Output folder: {OUTPUT}")
if __name__ == "__main__":
    main()




