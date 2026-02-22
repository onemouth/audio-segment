import os
import subprocess
from typing import List

def format_timestamp(seconds: float) -> str:
    """Formats seconds to HH:MM:SS.mmm format."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    msecs = int((seconds * 1000) % 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{msecs:03d}"

def parse_timestamp(text: str) -> float:
    """Parses a timestamp string like 'MM:SS' or 'HH:MM:SS' to seconds."""
    parts = text.split(":")
    try:
        if len(parts) == 2:
            return float(parts[0]) * 60 + float(parts[1])
        elif len(parts) == 3:
            return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
        else:
            return float(text)
    except ValueError:
        raise ValueError(f"Invalid timestamp format: {text}")

def generate_output_filename(source: str, start: float, end: float) -> str:
    """Generates a filename like original_cut_24s-37s.mp3."""
    base, ext = os.path.splitext(source)
    return f"{base}_cut_{int(start)}s-{int(end)}s{ext}"

def build_ffmpeg_cmd(source: str, start: float, end: float, output: str) -> List[str]:
    """Builds the ffmpeg command list forsubprocess."""
    return [
        "ffmpeg",
        "-y",               # Overwrite output
        "-i", source,
        "-ss", format_timestamp(start),
        "-to", format_timestamp(end),
        "-c", "copy",
        output
    ]

def run_cut(source: str, start: float, end: float, output: str) -> bool:
    """Runs the ffmpeg command via subprocess."""
    cmd = build_ffmpeg_cmd(source, start, end, output)
    try:
        # We capture output so it doesn't mess up the TUI if run from it later
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"ffmpeg error: {e.stderr}")
        return False
    except FileNotFoundError:
        print("Error: ffmpeg is not installed or not found in PATH.")
        return False
