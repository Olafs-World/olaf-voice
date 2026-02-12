"""FastAPI server with WebSocket support for real-time voice interaction."""

import asyncio
import base64
import json
import logging
from pathlib import Path
from typing import Dict, Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse

from .config import Config
from .transcribe import Transcriber
from .tts import TextToSpeech
from .ai import AIAssistant

logger = logging.getLogger(__name__)


class VoiceServer:
    """FastAPI server for voice call interface."""

    def __init__(self, config: Config):
        """
        Initialize voice server.

        Args:
            config: Application configuration
        """
        self.config = config
        self.app = FastAPI(title="Olaf Voice", version="0.1.0")

        # Initialize services
        self.transcriber = Transcriber(config)
        self.tts = TextToSpeech(config)
        self.ai = AIAssistant(config)

        # Track active connections
        self.active_connections: Dict[WebSocket, bool] = {}

        # Setup routes
        self._setup_routes()

    def _setup_routes(self) -> None:
        """Setup FastAPI routes."""
        static_dir = Path(__file__).parent / "static"

        # Serve static files
        self.app.mount("/static", StaticFiles(directory=static_dir), name="static")

        @self.app.get("/", response_class=HTMLResponse)
        async def index() -> HTMLResponse:
            """Serve the main HTML page."""
            html_file = static_dir / "index.html"
            return HTMLResponse(content=html_file.read_text())

        @self.app.get("/health")
        async def health() -> Dict[str, str]:
            """Health check endpoint."""
            return {"status": "healthy"}

        @self.app.websocket("/ws")
        async def websocket_endpoint(websocket: WebSocket) -> None:
            """WebSocket endpoint for real-time voice interaction."""
            await self._handle_websocket(websocket)

    async def _handle_websocket(self, websocket: WebSocket) -> None:
        """
        Handle WebSocket connection for voice call.

        Args:
            websocket: WebSocket connection
        """
        await websocket.accept()
        self.active_connections[websocket] = True
        logger.info(f"Client connected. Active connections: {len(self.active_connections)}")

        try:
            while True:
                # Receive message from client
                data = await websocket.receive_text()
                message = json.loads(data)

                message_type = message.get("type")

                if message_type == "audio":
                    # Handle audio data
                    await self._handle_audio(websocket, message)

                elif message_type == "clear_history":
                    # Clear conversation history
                    self.ai.clear_history()
                    await websocket.send_json({"type": "history_cleared"})

                elif message_type == "ping":
                    # Respond to ping
                    await websocket.send_json({"type": "pong"})

                else:
                    logger.warning(f"Unknown message type: {message_type}")

        except WebSocketDisconnect:
            logger.info("Client disconnected")
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
            await websocket.send_json({"type": "error", "message": str(e)})
        finally:
            self.active_connections.pop(websocket, None)
            logger.info(f"Connection closed. Active connections: {len(self.active_connections)}")

    async def _handle_audio(self, websocket: WebSocket, message: Dict[str, Any]) -> None:
        """
        Handle audio message from client.

        Args:
            websocket: WebSocket connection
            message: Message containing audio data
        """
        try:
            # Decode audio data
            audio_base64 = message.get("data", "")
            audio_data = base64.b64decode(audio_base64)

            logger.info(f"Received audio: {len(audio_data)} bytes")

            # Notify client that we're processing
            await websocket.send_json({"type": "status", "status": "transcribing"})

            # Transcribe audio
            text = await self.transcriber.transcribe(audio_data)

            if not text:
                logger.warning("Empty transcription")
                await websocket.send_json({"type": "error", "message": "No speech detected"})
                return

            # Send transcription to client
            await websocket.send_json({"type": "transcription", "text": text})

            # Notify client that we're thinking
            await websocket.send_json({"type": "status", "status": "thinking"})

            # Get AI response
            response = await self.ai.chat(text)

            # Send AI response text to client
            await websocket.send_json({"type": "ai_response", "text": response})

            # Notify client that we're synthesizing
            await websocket.send_json({"type": "status", "status": "synthesizing"})

            # Synthesize speech
            audio = await self.tts.synthesize(response)

            # Send audio to client
            audio_base64 = base64.b64encode(audio).decode("utf-8")
            await websocket.send_json({"type": "audio", "data": audio_base64})

            # Notify client that we're done
            await websocket.send_json({"type": "status", "status": "idle"})

        except Exception as e:
            logger.error(f"Error handling audio: {e}")
            await websocket.send_json({"type": "error", "message": str(e)})
            await websocket.send_json({"type": "status", "status": "idle"})

    async def cleanup(self) -> None:
        """Clean up server resources."""
        await self.transcriber.close()
        await self.tts.close()
        await self.ai.close()


def create_app(config: Config) -> FastAPI:
    """
    Create and configure FastAPI application.

    Args:
        config: Application configuration

    Returns:
        Configured FastAPI app
    """
    server = VoiceServer(config)
    return server.app
