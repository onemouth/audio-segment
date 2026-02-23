import pytest
from textual.pilot import Pilot
from unittest.mock import patch, MagicMock

from audio_tui.app import AudioPlayerApp

@pytest.mark.asyncio
async def test_keybinding_set_start_end():
    app = AudioPlayerApp()
    
    # Mock player duration so we can set markers
    app.player.duration = 100.0
    
    async with app.run_test() as pilot:
        # Initial positions
        assert app.start_time == 0.0
        assert app.end_time == 0.0
        
        # Seek and set start
        app.player._current_position = 20.0
        await pilot.press("s")
        assert app.start_time == 20.0
        
        # Seek and set end
        app.player._current_position = 50.0
        await pilot.press("e")
        assert app.end_time == 50.0

@pytest.mark.asyncio
async def test_keybinding_input_start_end():
    app = AudioPlayerApp()
    app.player.duration = 100.0
    
    async with app.run_test() as pilot:
        # Press S
        await pilot.press("S")
        await pilot.pause() # Wait for modal
        
        # Set value directly and submit
        from textual.widgets import Input
        app.screen.query_one(Input).value = "10"
        await pilot.press("enter")
        await pilot.pause()
        
        assert app.start_time == 10.0
        
        # Press E
        await pilot.press("E")
        await pilot.pause()
        
        app.screen.query_one(Input).value = "50"
        await pilot.press("enter")
        await pilot.pause()
        
        assert app.end_time == 50.0

@pytest.mark.asyncio
async def test_keybinding_seek():
    app = AudioPlayerApp()
    app.player.duration = 100.0
    
    async with app.run_test() as pilot:
        # Seek forward 1s
        await pilot.press("l")
        assert app.player.get_position() == 1.0
        
        # Seek forward 5s
        await pilot.press("L")
        assert app.player.get_position() == 6.0
        
        # Seek back 1s
        await pilot.press("h")
        assert app.player.get_position() == 5.0
        
        # Seek back 5s
        await pilot.press("H")
        assert app.player.get_position() == 0.0

@pytest.mark.asyncio
@patch("audio_tui.app.run_cut", return_value=True)
async def test_save_triggers_ffmpeg(mock_run_cut):
    app = AudioPlayerApp(file_path="dummy.mp3")
    app.player.duration = 100.0
    app.start_time = 10.0
    app.end_time = 20.0
    
    async with app.run_test() as pilot:
        await pilot.press("enter")
        
        # Check that run_cut was called with correct parameters
        mock_run_cut.assert_called_once()
        args = mock_run_cut.call_args[0]
        assert args[0] == "dummy.mp3"
        assert args[1] == 10.0
        assert args[2] == 20.0
        assert args[3].startswith("dummy_cut_10s-20s.mp3")

@pytest.mark.asyncio
@patch("audio_tui.app.run_cut", return_value=True)
async def test_preview_generates_temp_file(mock_run_cut):
    app = AudioPlayerApp(file_path="dummy.mp3")
    app.player.duration = 100.0
    app.start_time = 10.0
    app.end_time = 20.0
    
    # Mock player load/play so it doesn't fail on a dummy temp file
    app.player.load = MagicMock()
    app.player.play = MagicMock()
    app.player.stop = MagicMock()
    
    async with app.run_test() as pilot:
        await pilot.press("p")
        
        mock_run_cut.assert_called_once()
        args = mock_run_cut.call_args[0]
        assert args[0] == "dummy.mp3"
        assert args[1] == 10.0
        assert args[2] == 20.0
        assert "audio_tui_preview_" in args[3]
        
        # Ensure temp file paths are stored and player methods called
        assert app._preview_temp_file is not None
        app.player.load.assert_called_with(app._preview_temp_file)
        app.player.play.assert_called_once()
