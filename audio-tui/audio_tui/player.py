import threading
import time
from typing import Optional

import miniaudio

class AudioPlayer:
    def __init__(self):
        self._device: Optional[miniaudio.PlaybackDevice] = None
        self._sound: Optional[miniaudio.IcecastClient] = None # miniaudio streaming object
        self._thread: Optional[threading.Thread] = None
        
        self.duration = 0.0
        self.is_playing = False
        
        # We need to manually calculate position based on stream frames since it's a generator
        self._start_time = 0.0
        self._paused_time = 0.0 
        self._current_position = 0.0
        self._path: Optional[str] = None
        
        self._segment_end: Optional[float] = None
        self._stop_event = threading.Event()

    def load(self, path: str) -> None:
        """Loads an audio file and fetches duration."""
        self.stop()
        self._path = path
        
        # Get duration using SoundBase (easiest way to just scan file)
        try:
            info = miniaudio.get_file_info(path)
            self.duration = info.duration
        except Exception as e:
            self.duration = 0.0
            
        self._current_position = 0.0
        self._segment_end = None

    def play(self) -> None:
        if not self._path:
            return
            
        if self.is_playing:
            return

        self._stop_event.clear()
        self.is_playing = True
        self._start_playback_thread()

    def pause(self) -> None:
        if not self.is_playing:
            return
            
        self.is_playing = False
        self._stop_playback_thread()
        # Keep current position exactly where we paused

    def toggle(self) -> None:
        if self.is_playing:
            self.pause()
        else:
            self.play()
            
    def stop(self) -> None:
        """Stops completely and resets."""
        self.is_playing = False
        self._stop_playback_thread()
        self._current_position = 0.0
        self._segment_end = None
        
    def _start_playback_thread(self):
        self._thread = threading.Thread(target=self._playback_loop, daemon=True)
        self._thread.start()
        
    def _stop_playback_thread(self):
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            # Don't join() if we're calling this from within the thread
            if threading.current_thread() != self._thread:
                self._thread.join(timeout=1.0)
                
    def _playback_loop(self):
        """Runs the miniaudio generator loop."""
        if not self._path:
            return
            
        try:
            # We use decoded stream generation to allow precise seeking
            # For simplicity in this TUI wrapper, we calculate start sample
            info = miniaudio.get_file_info(self._path)
            
            # Start generator at current position
            stream = miniaudio.stream_file(self._path)
            
            # Skip frames to reach current_position
            frames_to_skip = int(self._current_position * info.sample_rate)
            
            # It's expensive to just 'next()' through frames to skip in miniaudio pure stream, 
            # so we use PyMiniaudio's higher-level device which we feed chunks 
            # Actually, standard miniaudio doesn't have an easy "seek()" on streams.
            # Easiest way to seek is to read chunks and drop them.
            
            # To avoid writing a fully complex CFFI generator, we just use miniaudio's 
            # built-in generator and skip
            try:
                # Fast forward generator
                for _ in range(frames_to_skip // 1024):
                    next(stream)
            except StopIteration:
                pass

            self._device = miniaudio.PlaybackDevice()
            
            CHUNK_DURATION = 1024 / info.sample_rate # length of a chunk in seconds
            
            self._device.start(stream)
            
            last_time = time.time()
            
            while not self._stop_event.is_set():
                now = time.time()
                dt = now - last_time
                last_time = now
                
                self._current_position += dt
                
                if self._segment_end is not None and self._current_position >= self._segment_end:
                    self.is_playing = False
                    self._current_position = self._segment_end
                    break
                    
                if self._current_position >= self.duration:
                    self.is_playing = False
                    self._current_position = self.duration
                    break
                    
                time.sleep(0.01) # Small sleep to prevent CPU hogging
                
        except Exception as e:
            print(f"Playback error: {e}")
        finally:
            if self._device:
                self._device.close()
                self._device = None
            self.is_playing = False

    def seek(self, seconds: float) -> None:
        """Seeks to an absolute position in seconds, clamping to bounds."""
        target = max(0.0, min(seconds, self.duration))
        
        was_playing = self.is_playing
        
        # We must stop the stream and restart it at the new position
        self.pause()
        self._current_position = target
        
        if was_playing:
            self.play()

    def get_position(self) -> float:
        """Returns current position in seconds."""
        return self._current_position

    def play_segment(self, start: float, end: float) -> None:
        """Plays only a segment and stops."""
        self.pause()
        self.seek(start)
        self._segment_end = max(start, min(end, self.duration))
        self.play()
