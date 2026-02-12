"""Tests for transcription module."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from olaf_voice.config import Config
from olaf_voice.transcribe import Transcriber


@pytest.fixture
def config():
    """Create test configuration."""
    return Config(
        openai_api_key="test-key",
        whisper_model="whisper-1",
        whisper_language="en",
    )


@pytest.fixture
def transcriber(config):
    """Create transcriber instance."""
    return Transcriber(config)


@pytest.mark.asyncio
async def test_transcribe_success(transcriber):
    """Test successful transcription."""
    mock_response = MagicMock()
    mock_response.text = "Hello, this is a test transcription."

    with patch.object(
        transcriber.client.audio.transcriptions,
        "create",
        new_callable=AsyncMock,
        return_value=mock_response,
    ):
        audio_data = b"fake audio data"
        result = await transcriber.transcribe(audio_data)

        assert result == "Hello, this is a test transcription."


@pytest.mark.asyncio
async def test_transcribe_string_response(transcriber):
    """Test transcription with string response."""
    with patch.object(
        transcriber.client.audio.transcriptions,
        "create",
        new_callable=AsyncMock,
        return_value="Direct string response",
    ):
        audio_data = b"fake audio data"
        result = await transcriber.transcribe(audio_data)

        assert result == "Direct string response"


@pytest.mark.asyncio
async def test_transcribe_with_language_override(transcriber):
    """Test transcription with language override."""
    mock_response = MagicMock()
    mock_response.text = "Bonjour"

    with patch.object(
        transcriber.client.audio.transcriptions,
        "create",
        new_callable=AsyncMock,
        return_value=mock_response,
    ) as mock_create:
        audio_data = b"fake audio data"
        result = await transcriber.transcribe(audio_data, language="fr")

        assert result == "Bonjour"
        # Verify language was passed
        call_kwargs = mock_create.call_args.kwargs
        assert call_kwargs["language"] == "fr"


@pytest.mark.asyncio
async def test_transcribe_failure(transcriber):
    """Test transcription failure handling."""
    with patch.object(
        transcriber.client.audio.transcriptions,
        "create",
        new_callable=AsyncMock,
        side_effect=Exception("API error"),
    ):
        audio_data = b"fake audio data"

        with pytest.raises(Exception, match="API error"):
            await transcriber.transcribe(audio_data)


@pytest.mark.asyncio
async def test_transcribe_strips_whitespace(transcriber):
    """Test that transcription strips whitespace."""
    mock_response = MagicMock()
    mock_response.text = "  Hello world  \n"

    with patch.object(
        transcriber.client.audio.transcriptions,
        "create",
        new_callable=AsyncMock,
        return_value=mock_response,
    ):
        audio_data = b"fake audio data"
        result = await transcriber.transcribe(audio_data)

        assert result == "Hello world"


@pytest.mark.asyncio
async def test_close(transcriber):
    """Test closing transcriber."""
    with patch.object(transcriber.client, "close", new_callable=AsyncMock) as mock_close:
        await transcriber.close()
        mock_close.assert_called_once()
