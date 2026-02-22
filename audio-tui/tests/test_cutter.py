import pytest
from unittest.mock import patch, MagicMock
from audio_tui.cutter import (
    format_timestamp,
    parse_timestamp,
    generate_output_filename,
    build_ffmpeg_cmd,
    run_cut
)
import subprocess

def test_format_timestamp():
    assert format_timestamp(0) == "00:00:00.000"
    assert format_timestamp(90.5) == "00:01:30.500"
    assert format_timestamp(3665.123) == "01:01:05.123"

def test_parse_timestamp():
    assert parse_timestamp("01:30") == 90.0
    assert parse_timestamp("00:01:30") == 90.0
    assert parse_timestamp("1:30:00") == 5400.0
    assert parse_timestamp("45") == 45.0
    
    with pytest.raises(ValueError):
        parse_timestamp("invalid")

def test_generate_output_filename():
    assert generate_output_filename("song.mp3", 24, 37) == "song_cut_24s-37s.mp3"
    assert generate_output_filename("/path/to/music.wav", 1.5, 4.2) == "/path/to/music_cut_1s-4s.wav"

def test_build_ffmpeg_cmd():
    cmd = build_ffmpeg_cmd("input.mp3", 10.0, 20.0, "out.mp3")
    assert cmd == [
        "ffmpeg",
        "-y",
        "-i", "input.mp3",
        "-ss", "00:00:10.000",
        "-to", "00:00:20.000",
        "-c", "copy",
        "out.mp3"
    ]

@patch("subprocess.run")
def test_run_cut(mock_run):
    mock_run.return_value = MagicMock()
    
    result = run_cut("in.mp3", 0.0, 10.0, "out.mp3")
    
    assert result is True
    mock_run.assert_called_once()
    args = mock_run.call_args[0][0]
    assert args[0] == "ffmpeg"
    assert args[5] == "00:00:00.000"
    assert args[7] == "00:00:10.000"

@patch("subprocess.run")
def test_run_cut_fails(mock_run):
    mock_run.side_effect = subprocess.CalledProcessError(1, "ffmpeg", stderr="error")
    
    result = run_cut("in.mp3", 0.0, 10.0, "out.mp3")
    
    assert result is False
