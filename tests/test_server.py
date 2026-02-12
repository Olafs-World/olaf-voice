"""Tests for server module."""

import base64
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from olaf_voice.config import Config
from olaf_voice.server import create_app, VoiceServer


@pytest.fixture
def config():
    """Create test configuration."""
    return Config(openai_api_key="test-key")


@pytest.fixture
def app(config):
    """Create test app."""
    return create_app(config)


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


def test_health_endpoint(client):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_index_endpoint(client):
    """Test index endpoint returns HTML."""
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert b"Olaf Voice" in response.content


def test_static_files(client):
    """Test static file serving."""
    # Test CSS
    response = client.get("/static/style.css")
    assert response.status_code == 200
    assert "text/css" in response.headers["content-type"]

    # Test JS
    response = client.get("/static/app.js")
    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"].lower()


@pytest.mark.asyncio
async def test_websocket_connection(client):
    """Test WebSocket connection."""
    with client.websocket_connect("/ws") as websocket:
        # Send ping
        websocket.send_json({"type": "ping"})

        # Receive pong
        data = websocket.receive_json()
        assert data["type"] == "pong"


@pytest.mark.asyncio
async def test_websocket_audio_flow(config):
    """Test audio flow through WebSocket."""
    server = VoiceServer(config)

    # Mock the services
    with patch.object(
        server.transcriber, "transcribe", new_callable=AsyncMock, return_value="Hello world"
    ):
        with patch.object(
            server.ai, "chat", new_callable=AsyncMock, return_value="Hi there!"
        ):
            with patch.object(
                server.tts, "synthesize", new_callable=AsyncMock, return_value=b"fake_audio"
            ):
                # Create mock WebSocket
                mock_ws = MagicMock()
                mock_ws.send_json = AsyncMock()

                # Create audio message
                audio_data = b"fake audio bytes"
                audio_base64 = base64.b64encode(audio_data).decode("utf-8")
                message = {"type": "audio", "data": audio_base64}

                # Handle the message
                await server._handle_audio(mock_ws, message)

                # Verify the flow
                server.transcriber.transcribe.assert_called_once()
                server.ai.chat.assert_called_once_with("Hello world")
                server.tts.synthesize.assert_called_once_with("Hi there!")

                # Verify responses were sent
                assert mock_ws.send_json.call_count >= 4  # status messages + responses


@pytest.mark.asyncio
async def test_websocket_clear_history(config):
    """Test clearing conversation history."""
    server = VoiceServer(config)

    # Add some history
    server.ai.conversation_history = [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi"},
    ]

    # Create mock WebSocket
    mock_ws = MagicMock()
    mock_ws.send_json = AsyncMock()
    mock_ws.receive_text = AsyncMock(
        side_effect=[json.dumps({"type": "clear_history"}), Exception("Done")]
    )
    mock_ws.accept = AsyncMock()

    # This will raise the "Done" exception after clearing
    try:
        await server._handle_websocket(mock_ws)
    except Exception:
        pass

    # Verify history was cleared
    assert len(server.ai.conversation_history) == 0


@pytest.mark.asyncio
async def test_websocket_error_handling(config):
    """Test WebSocket error handling."""
    server = VoiceServer(config)

    # Mock transcriber to raise an error
    with patch.object(
        server.transcriber,
        "transcribe",
        new_callable=AsyncMock,
        side_effect=Exception("Transcription failed"),
    ):
        # Create mock WebSocket
        mock_ws = MagicMock()
        mock_ws.send_json = AsyncMock()

        # Create audio message
        audio_base64 = base64.b64encode(b"audio").decode("utf-8")
        message = {"type": "audio", "data": audio_base64}

        # Handle the message
        await server._handle_audio(mock_ws, message)

        # Verify error was sent
        error_calls = [
            call for call in mock_ws.send_json.call_args_list if "error" in str(call)
        ]
        assert len(error_calls) > 0


@pytest.mark.asyncio
async def test_cleanup(config):
    """Test server cleanup."""
    server = VoiceServer(config)

    with patch.object(server.transcriber, "close", new_callable=AsyncMock) as mock_t_close:
        with patch.object(server.tts, "close", new_callable=AsyncMock) as mock_tts_close:
            with patch.object(server.ai, "close", new_callable=AsyncMock) as mock_ai_close:
                await server.cleanup()

                mock_t_close.assert_called_once()
                mock_tts_close.assert_called_once()
                mock_ai_close.assert_called_once()
