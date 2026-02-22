# Audio TUI — Audio Segment Cutter

A terminal-based tool to interactively play audio files, select start/end timestamps, preview, and save cut segments. Replaces manual `ffmpeg -ss ... -to ...` commands.

## Tech Stack

| Layer | Choice | Why |
|---|---|---|
| TUI Framework | **Textual** | Modern Python TUI with rich widgets, key bindings, async support |
| Audio Playback | **miniaudio** | Lightweight, supports MP3/WAV/FLAC, seek support, no heavy deps |
| Audio Cutting | **ffmpeg** (via subprocess) | Lossless copy mode (`-c copy`), already installed on user's machine |
| Package Manager | **uv** | As requested |

## UI Layout

```
┌──────────────────────────────────────────────────┐
│  Audio TUI - Segment Cutter                      │
├──────────────────────────────────────────────────┤
│                                                  │
│  File: 3-03.mp3                                  │
│  Duration: 02:35                                 │
│  Status: Playing ▶                               │
│                                                  │
│  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░░  00:24 / 02:35 │
│       ↑ start              ↑ end                 │
│                                                  │
│  Start: 00:00:24    End: 00:00:37                │
│                                                  │
├──────────────────────────────────────────────────┤
│  [Space] Play/Pause  [h/l] ±1s  [H/L] ±5s │
│  [s] Set Start  [e] Set End
│  [p] Preview Cut  [Enter] Save  [o] Open File    │
│  [q] Quit                                        │
└──────────────────────────────────────────────────┘
```

## Proposed Changes

### Project setup

#### [NEW] [pyproject.toml](file:///Users/liting/Projects/audio-tui/pyproject.toml)

- Python project config with `uv`
- Dependencies: `textual`, `miniaudio`
- Dev dependencies: `pytest`, `pytest-asyncio`, `textual-dev` (for `Pilot` testing)
- Entry point: `audio-tui` → `audio_tui.app:main`

#### [NEW] [run.sh](file:///Users/liting/Projects/audio-tui/run.sh)

- Convenience script: `uv run audio-tui "$@"`

---

### Application code

#### [NEW] [audio_tui/\_\_init\_\_.py](file:///Users/liting/Projects/audio-tui/audio_tui/__init__.py)

- Empty init.

#### [NEW] [audio_tui/app.py](file:///Users/liting/Projects/audio-tui/audio_tui/app.py)

Main Textual `App` class with:

- **File browser**: Accept CLI arg or press `o` to open a file dialog (Textual's `DirectoryTree` or simple input)
- **Audio player**: Play/pause with Space; display progress bar and current time
- **Seek**: `h/l` skip ±1 second, `H/L` skip ±5 seconds
- **Mark timestamps**: `s` sets start, `e` sets end (defaults: start=0, end=duration)
- **Preview**: `p` plays only the `[start, end]` segment
- **Save**: `Enter` runs `ffmpeg -i <source> -ss <start> -to <end> -c copy <output>` via subprocess
- **Output filename**: Auto-generated as `<source>_cut_<start>-<end>.mp3` (user can also type a custom name)

#### [NEW] [audio_tui/player.py](file:///Users/liting/Projects/audio-tui/audio_tui/player.py)

Audio player wrapper using `miniaudio`:

- `load(path)` — decode audio file, get duration
- `play()` / `pause()` / `toggle()`
- `seek(seconds)` — jump to a position
- `get_position()` → current playback time in seconds
- `play_segment(start, end)` — play only a range, then stop
- Runs audio in a background thread so the TUI remains responsive

#### [NEW] [audio_tui/cutter.py](file:///Users/liting/Projects/audio-tui/audio_tui/cutter.py)

Pure-logic module for ffmpeg interaction (easily testable):

- `build_ffmpeg_cmd(source, start, end, output)` → returns the command list
- `generate_output_filename(source, start, end)` → auto-name like `3-03_cut_24s-37s.mp3`
- `format_timestamp(seconds)` → `"HH:MM:SS.mmm"` string
- `parse_timestamp(text)` → seconds (float), supports `"MM:SS"` and `"HH:MM:SS"`
- `run_cut(source, start, end, output)` → subprocess call, returns success/error

---

### Tests

#### [NEW] [tests/test_cutter.py](file:///Users/liting/Projects/audio-tui/tests/test_cutter.py)

Unit tests for the pure-logic `cutter` module:

- **`test_format_timestamp`** — `0 → "00:00:00.000"`, `90.5 → "00:01:30.500"`
- **`test_parse_timestamp`** — `"01:30" → 90.0`, `"00:01:30" → 90.0`, invalid input → error
- **`test_generate_output_filename`** — verifies naming pattern
- **`test_build_ffmpeg_cmd`** — verifies correct arg order and flags (`-c copy`, `-ss`, `-to`)
- **`test_run_cut`** — mock `subprocess.run`, assert it's called with correct cmd

#### [NEW] [tests/test_player.py](file:///Users/liting/Projects/audio-tui/tests/test_player.py)

Player wrapper tests (miniaudio mocked):

- **`test_load_sets_duration`** — mock decode, check duration is computed
- **`test_seek_clamps_to_bounds`** — seek(-10) → 0, seek(999) → duration
- **`test_toggle_play_pause`** — state transitions: stopped→playing→paused→playing
- **`test_play_segment_boundaries`** — segment start/end respected

#### [NEW] [tests/test_app.py](file:///Users/liting/Projects/audio-tui/tests/test_app.py)

Textual `Pilot` integration tests (headless, no real audio):

- **`test_keybinding_set_start_end`** — simulate `s`/`e` key presses, verify markers update
- **`test_keybinding_seek`** — simulate `h`/`l`/`H`/`L`, verify position label changes
- **`test_save_triggers_ffmpeg`** — mock `cutter.run_cut`, press `Enter`, assert called

## Verification Plan

### Automated Tests

```bash
cd /Users/liting/Projects/audio-tui && uv run pytest -v
```

- All tests in `tests/test_cutter.py`, `tests/test_player.py`, `tests/test_app.py` should pass
- No real audio device or files needed — everything is mocked

### Manual Verification

1. Run `cd /Users/liting/Projects/audio-tui && uv run audio-tui <some_mp3_file>`
2. Verify the TUI appears with the file loaded, duration shown
3. Press `Space` to play — audio should play, progress bar should advance
4. Press `h`/`l` to seek ±1s, or `H`/`L` to seek ±5s — position should jump accordingly
5. Press `s` to mark start, seek forward, press `e` to mark end
6. Press `p` to preview — only the segment should play
7. Press `Enter` to save — verify the output file is created and contains the correct segment
8. Press `q` to quit
