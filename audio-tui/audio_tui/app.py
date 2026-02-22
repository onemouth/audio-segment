import os
import sys
import tempfile
from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import Header, Footer, Static, ProgressBar, Label
from textual.reactive import reactive

from audio_tui.player import AudioPlayer
from audio_tui.cutter import run_cut, generate_output_filename, format_timestamp

class AudioPlayerApp(App):
    """An audio player TUI."""
    
    CSS = """
    Screen {
        layout: vertical;
    }
    
    #main-container {
        width: 100%;
        height: 1fr;
        align: center middle;
    }
    
    #player-box {
        width: 80%;
        height: auto;
        border: solid green;
        padding: 1 2;
        background: $surface;
    }
    
    #info-box {
        margin-bottom: 2;
    }
    
    .info-label {
        width: 100%;
        margin-bottom: 1;
    }
    
    #progress-container {
        width: 100%;
        height: auto;
        margin-top: 1;
        margin-bottom: 1;
    }
    
    #time-label {
        width: 100%;
        content-align: right middle;
    }
    """
    
    BINDINGS = [
        ("q", "quit", "Quit"),
        ("space", "toggle_play", "Play/Pause"),
        ("h", "seek_back", "-1s"),
        ("l", "seek_forward", "+1s"),
        ("H", "seek_back_fast", "-5s"),
        ("L", "seek_forward_fast", "+5s"),
        ("s", "set_start", "Set Start"),
        ("e", "set_end", "Set End"),
        ("p", "preview", "Preview Cut"),
        ("escape", "stop_preview", "Original"),
        ("enter", "save_cut", "Save"),
    ]
    
    # Reactives for UI updates
    file_name = reactive("No file loaded")
    duration_str = reactive("00:00")
    status = reactive("Stopped ⏹")
    time_str = reactive("00:00 / 00:00")
    progress_percentage = reactive(0.0)
    
    start_time = reactive(0.0)
    end_time = reactive(0.0)
    markers_str = reactive("Start: 00:00:00.000    End: 00:00:00.000")

    def __init__(self, file_path: str = None):
        super().__init__()
        self.player = AudioPlayer()
        self.file_path = file_path
        self._preview_temp_file = None

    def compose(self) -> ComposeResult:
        """Create child widgets for the app."""
        yield Header()
        
        with Container(id="main-container"):
            with Vertical(id="player-box"):
                with Vertical(id="info-box"):
                    yield Label(f"File: {self.file_name}", id="file-label", classes="info-label")
                    yield Label(f"Duration: {self.duration_str}", id="duration-label", classes="info-label")
                    yield Label(f"Status: {self.status}", id="status-label", classes="info-label")
                
                with Vertical(id="progress-container"):
                    yield ProgressBar(total=100.0, show_eta=False, show_percentage=False, id="progress-bar")
                    yield Label(self.time_str, id="time-label")
                    
                yield Label(self.markers_str, id="markers-label", classes="info-label")
                    
        yield Footer()

    def on_mount(self) -> None:
        """Called when app starts."""
        self.title = "Audio TUI - Segment Cutter"
        
        # Start the UI update timer (every 100ms)
        self.set_interval(0.1, self._update_ui)
        
        if self.file_path and os.path.exists(self.file_path):
            self._load_file(self.file_path)
            
    def watch_file_name(self, old_val: str, new_val: str) -> None:
        try:
            self.query_one("#file-label", Label).update(f"File: {new_val}")
        except Exception:
            pass

    def watch_duration_str(self, old_val: str, new_val: str) -> None:
        try:
            self.query_one("#duration-label", Label).update(f"Duration: {new_val}")
        except Exception:
            pass

    def watch_status(self, old_val: str, new_val: str) -> None:
        try:
            self.query_one("#status-label", Label).update(f"Status: {new_val}")
        except Exception:
            pass
            
    def watch_time_str(self, old_val: str, new_val: str) -> None:
        try:
            self.query_one("#time-label", Label).update(new_val)
        except Exception:
            pass
            
    def watch_progress_percentage(self, old_val: float, new_val: float) -> None:
        try:
            bar = self.query_one("#progress-bar", ProgressBar)
            bar.advance(new_val - bar.progress)
        except Exception:
            pass

    def watch_markers_str(self, old_val: str, new_val: str) -> None:
        try:
            self.query_one("#markers-label", Label).update(new_val)
        except Exception:
            pass

    def _update_markers_str(self) -> None:
        self.markers_str = f"Start: {format_timestamp(self.start_time)}    End: {format_timestamp(self.end_time)}"

    def _format_time(self, seconds: float) -> str:
        """Format seconds to MM:SS."""
        m = int(seconds) // 60
        s = int(seconds) % 60
        return f"{m:02d}:{s:02d}"

    def _load_file(self, path: str) -> None:
        if self._preview_temp_file and os.path.exists(self._preview_temp_file):
            try:
                os.remove(self._preview_temp_file)
            except Exception:
                pass
        
        self.player.load(path)
        self.file_name = os.path.basename(path)
        self.duration_str = self._format_time(self.player.duration)
        self.start_time = 0.0
        self.end_time = self.player.duration
        self._update_markers_str()
        self._update_ui_state()
        
    def _update_ui(self) -> None:
        """Periodic timer to update progress bar and time."""
        if self.player.duration <= 0:
            return
            
        pos = self.player.get_position()
        self.time_str = f"{self._format_time(pos)} / {self.duration_str}"
        self.progress_percentage = (pos / self.player.duration) * 100.0
        
        # When audio naturally stops at end or segment end, update status
        if not self.player.is_playing and "Playing" in self.status:
            self._update_ui_state()

    def _update_ui_state(self) -> None:
        if self.player.is_playing:
            self.status = "Playing ▶"
        else:
            self.status = "Paused ⏸" if self.player.get_position() > 0 and self.player.get_position() < self.player.duration else "Stopped ⏹"

    def action_toggle_play(self) -> None:
        """Action for Spacebar: play/pause toggle."""
        self.player.toggle()
        self._update_ui_state()

    def action_seek_back(self) -> None:
        """Action for h: seek back 1s."""
        self.player.seek(self.player.get_position() - 1.0)
        self._update_ui()

    def action_seek_forward(self) -> None:
        """Action for l: seek forward 1s."""
        self.player.seek(self.player.get_position() + 1.0)
        self._update_ui()

    def action_seek_back_fast(self) -> None:
        """Action for H: seek back 5s."""
        self.player.seek(self.player.get_position() - 5.0)
        self._update_ui()

    def action_seek_forward_fast(self) -> None:
        """Action for L: seek forward 5s."""
        self.player.seek(self.player.get_position() + 5.0)
        self._update_ui()

    def action_set_start(self) -> None:
        """Action for s: set start marker."""
        if self.player.duration <= 0: return
        self.start_time = self.player.get_position()
        if self.start_time > self.end_time:
            self.end_time = self.player.duration
        self._update_markers_str()
        self.notify(f"Start set to {format_timestamp(self.start_time)}")

    def action_set_end(self) -> None:
        """Action for e: set end marker."""
        if self.player.duration <= 0: return
        self.end_time = self.player.get_position()
        if self.end_time < self.start_time:
            self.start_time = 0.0
        self._update_markers_str()
        self.notify(f"End set to {format_timestamp(self.end_time)}")

    def action_preview(self) -> None:
        """Action for p: preview cut."""
        if not self.file_path or self.player.duration <= 0: return
        
        # Stop current playback
        self.player.stop()
        
        self.status = "Preparing preview... ⏳"
        self.notify("Generating temporary preview...")
        
        # Determine temp file extension
        _, ext = os.path.splitext(self.file_path)
        if not ext:
            ext = ".mp3"
            
        # Create temp file if we haven't already or reuse the path
        if not self._preview_temp_file:
            fd, self._preview_temp_file = tempfile.mkstemp(suffix=ext, prefix="audio_tui_preview_")
            os.close(fd)
            
        success = run_cut(self.file_path, self.start_time, self.end_time, self._preview_temp_file)
        
        if success:
            self.player.load(self._preview_temp_file)
            self.file_name = f"[Preview] {os.path.basename(self.file_path)}"
            self.duration_str = self._format_time(self.player.duration)
            self.player.play()
            self.notify("Preview playing! Press Escape to return to original.")
        else:
            self.notify("Failed to generate preview.", severity="error")
            
        self._update_ui_state()

    def action_stop_preview(self) -> None:
        """Action for Escape: return to original file from preview."""
        if self._preview_temp_file and self.file_name.startswith("[Preview]"):
            self.player.stop()
            self.player.load(self.file_path)
            self.file_name = os.path.basename(self.file_path)
            self.duration_str = self._format_time(self.player.duration)
            # Restore position to start time
            self.player.seek(self.start_time)
            self._update_ui_state()
            self.notify("Returned to original file.")

    def action_save_cut(self) -> None:
        """Action for Enter: save cut segment."""
        if not self.file_path or self.player.duration <= 0: return
        
        output_file = generate_output_filename(self.file_path, self.start_time, self.end_time)
        self.status = "Saving... ⏳"
        self.notify(f"Cutting and saving to {os.path.basename(output_file)}...")
        
        success = run_cut(self.file_path, self.start_time, self.end_time, output_file)
        
        if success:
            self.notify(f"Successfully saved to {os.path.basename(output_file)}!", title="Success")
        else:
            self.notify("Failed to save audio segment.", title="Error", severity="error")
            
        self._update_ui_state()


def main():
    file_path = sys.argv[1] if len(sys.argv) > 1 else None
    app = AudioPlayerApp(file_path=file_path)
    app.run()

if __name__ == "__main__":
    main()
