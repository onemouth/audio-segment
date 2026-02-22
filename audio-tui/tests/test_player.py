from unittest.mock import patch, MagicMock
import pytest
import time
from audio_tui.player import AudioPlayer

@pytest.fixture
def player():
    return AudioPlayer()

@patch('audio_tui.player.miniaudio.get_file_info')
def test_load_sets_duration(mock_get_file_info, player):
    mock_info_instance = MagicMock()
    mock_info_instance.duration = 120.5
    mock_get_file_info.return_value = mock_info_instance
    
    player.load('dummy.mp3')
    
    assert player.duration == 120.5
    assert player.get_position() == 0.0
    mock_get_file_info.assert_called_with('dummy.mp3')

@patch('audio_tui.player.miniaudio.get_file_info')
def test_seek_clamps_to_bounds(mock_get_file_info, player):
    mock_info_instance = MagicMock()
    mock_info_instance.duration = 60.0
    mock_get_file_info.return_value = mock_info_instance
    
    player.load('dummy.mp3')
    
    # Seek past end
    player.seek(100.0)
    assert player.get_position() == 60.0
    
    # Seek before start
    player.seek(-10.0)
    assert player.get_position() == 0.0
    
    # Valid seek
    player.seek(30.0)
    assert player.get_position() == 30.0

@patch('audio_tui.player.miniaudio')
def test_toggle_play_pause(mock_miniaudio, player):
    mock_info_instance = MagicMock()
    mock_info_instance.duration = 100.0
    mock_miniaudio.get_file_info.return_value = mock_info_instance
    
    player.load('dummy.mp3')
    assert not player.is_playing
    
    # Needs to be mocked so thread doesn't actually try to play
    with patch.object(player, '_start_playback_thread'):
        player.toggle()
        assert player.is_playing
        
        player.toggle()
        assert not player.is_playing

@patch('audio_tui.player.miniaudio')
def test_play_segment_boundaries(mock_miniaudio, player):
    mock_info_instance = MagicMock()
    mock_info_instance.duration = 100.0
    mock_miniaudio.get_file_info.return_value = mock_info_instance
    
    player.load('dummy.mp3')
    
    with patch.object(player, '_start_playback_thread'):
        player.play_segment(10.0, 20.0)
        
        assert player.is_playing
        assert player.get_position() == 10.0
        assert player._segment_end == 20.0
