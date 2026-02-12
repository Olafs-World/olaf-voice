"""Tests for TTS module."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from olaf_voice.config import Config
from olaf_voice.tts import TextToSpeech


@pytest.fixture
def config():
    """Create test configuration."""
    return Config(
        openai_api_key="test-key",
        tts_model="tts-1",
        tts_voice="alloy",
        tts_speed=1.0,
    )


@pytest.fixture
def tts(config):
    """Create TTS instance."""
    return TextToSpeech(config)


@pytest.mark.asyncio
async def test_synthesize_success(tts):
    """Test successful synthesis."""
    mock_response = MagicMock()

    async def mock_iter():
        yield b"chunk1"
        yield b"chunk2"
        yield b"chunk3"

    mock_response.iter_bytes = mock_iter

    with patch.object(
        tts.client.audio.speech, "create", new_callable=AsyncMock, return_value=mock_response
    ):
        text = "Hello, this is a test."
        result = await tts.synthesize(text)

        assert result == b"chunk1chunk2chunk3"


@pytest.mark.asyncio
async def test_synthesize_with_voice_override(tts):
    """Test synthesis with voice override."""
    mock_response = MagicMock()

    async def mock_iter():
        yield b"audio_data"

    mock_response.iter_bytes = mock_iter

    with patch.object(
        tts.client.audio.speech, "create", new_callable=AsyncMock, return_value=mock_response
    ) as mock_create:
        text = "Hello"
        result = await tts.synthesize(text, voice="nova")

        assert result == b"audio_data"
        # Verify voice was passed
        call_kwargs = mock_create.call_args.kwargs
        assert call_kwargs["voice"] == "nova"


@pytest.mark.asyncio
async def test_synthesize_with_speed_override(tts):
    """Test synthesis with speed override."""
    mock_response = MagicMock()

    async def mock_iter():
        yield b"audio_data"

    mock_response.iter_bytes = mock_iter

    with patch.object(
        tts.client.audio.speech, "create", new_callable=AsyncMock, return_value=mock_response
    ) as mock_create:
        text = "Hello"
        result = await tts.synthesize(text, speed=1.5)

        assert result == b"audio_data"
        # Verify speed was passed
        call_kwargs = mock_create.call_args.kwargs
        assert call_kwargs["speed"] == 1.5


@pytest.mark.asyncio
async def test_synthesize_invalid_voice_fallback(tts):
    """Test that invalid voice falls back to alloy."""
    mock_response = MagicMock()

    async def mock_iter():
        yield b"audio_data"

    mock_response.iter_bytes = mock_iter

    with patch.object(
        tts.client.audio.speech, "create", new_callable=AsyncMock, return_value=mock_response
    ) as mock_create:
        text = "Hello"
        result = await tts.synthesize(text, voice="invalid_voice")

        assert result == b"audio_data"
        # Should fall back to alloy
        call_kwargs = mock_create.call_args.kwargs
        assert call_kwargs["voice"] == "alloy"


@pytest.mark.asyncio
async def test_synthesize_failure(tts):
    """Test synthesis failure handling."""
    with patch.object(
        tts.client.audio.speech,
        "create",
        new_callable=AsyncMock,
        side_effect=Exception("TTS API error"),
    ):
        text = "Hello"

        with pytest.raises(Exception, match="TTS API error"):
            await tts.synthesize(text)


@pytest.mark.asyncio
async def test_close(tts):
    """Test closing TTS."""
    with patch.object(tts.client, "close", new_callable=AsyncMock) as mock_close:
        await tts.close()
        mock_close.assert_called_once()


def test_valid_voices():
    """Test that valid voices are defined."""
    assert "alloy" in TextToSpeech.VALID_VOICES
    assert "echo" in TextToSpeech.VALID_VOICES
    assert "fable" in TextToSpeech.VALID_VOICES
    assert "onyx" in TextToSpeech.VALID_VOICES
    assert "nova" in TextToSpeech.VALID_VOICES
    assert "shimmer" in TextToSpeech.VALID_VOICES
    assert len(TextToSpeech.VALID_VOICES) == 6
