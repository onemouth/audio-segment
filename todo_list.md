# Audio Segment Cutter - To-Do List

## 1. Project Setup
- [x] Initialize Python project with `pyproject.toml` using `uv`.
    - Add dependencies: `textual`, `miniaudio`.
    - Add dev dependencies: `pytest`, `pytest-asyncio`, `textual-dev`.
    - Define entry point: `audio-tui` → `audio_tui.app:main`.
- [x] Create `run.sh` script (`uv run audio-tui "$@"`).

## 2. Application Core (Pure Logic & Wrappers)
- [x] Create `audio_tui/__init__.py`.
- [ ] Implement `audio_tui/cutter.py` (ffmpeg logic):
    - `build_ffmpeg_cmd`
    - `generate_output_filename`
    - `format_timestamp`
    - `parse_timestamp`
    - `run_cut`
- [x] Implement `audio_tui/player.py` (`miniaudio` wrapper):
    - `load(path)`, `play()`, `pause()`, `toggle()`
    - `seek(seconds)`, `get_position()`
    - `play_segment(start, end)`
    - Background thread execution.

## 3. UI Implementation
- [ ] Implement `audio_tui/app.py` (Main Textual App):
    - [x] Add file browser dialog (`o` key).
    - [x] Add audio player UI with progress bar and current time.
    - [x] Implement playback controls (`Space` for play/pause).
    - [x] Implement seek controls (`h/l` ±1s, `H/L` ±5s).
    - Implement timestamp markers (`s` for start, `e` for end).
    - Implement preview functionality (`p` key).
    - Implement save functionality (`Enter` key) using subprocess to run `ffmpeg`.

## 4. Automated Tests
- [ ] Write `tests/test_cutter.py`:
    - `test_format_timestamp`
    - `test_parse_timestamp`
    - `test_generate_output_filename`
    - `test_build_ffmpeg_cmd`
    - `test_run_cut`
- [x] Write `tests/test_player.py`:
    - `test_load_sets_duration`
    - `test_seek_clamps_to_bounds`
    - `test_toggle_play_pause`
    - `test_play_segment_boundaries`
- [ ] Write `tests/test_app.py`:
    - `test_keybinding_set_start_end`
    - `test_keybinding_seek`
    - `test_save_triggers_ffmpeg`

## 5. Verification
- [ ] Run all automated tests (`uv run pytest -v`).
- [ ] Manual verification in the terminal:
    - [ ] Launch TUI with an MP3 file.
    - [ ] Test play/pause toggle (`Space`) and progress bar UI.
    - [ ] Test time skipping (`h/l` and `H/L`).
    - [ ] Set start (`s`) and end (`e`) markers and preview cut (`p`).
    - [ ] Save the cut (`Enter`) and verify the output segment file.
