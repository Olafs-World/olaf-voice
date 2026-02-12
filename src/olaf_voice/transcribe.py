"""Speech-to-text transcription using OpenAI Whisper API."""

import io
import logging
from typing import Optional

from openai import AsyncOpenAI

from .config import Config

logger = logging.getLogger(__name__)


class Transcriber:
    """Handles speech-to-text transcription using OpenAI Whisper API."""

    def __init__(self, config: Config):
        """
        Initialize transcriber.

        Args:
            config: Application configuration
        """
        self.config = config
        self.client = AsyncOpenAI(
            api_key=config.openai_api_key,
            base_url=config.openai_base_url,
        )

    async def transcribe(self, audio_data: bytes, language: Optional[str] = None) -> str:
        """
        Transcribe audio data to text.

        Args:
            audio_data: Audio data in WebM, MP3, WAV, or other supported format
            language: Optional language code (e.g., 'en'). If None, uses config default.

        Returns:
            Transcribed text

        Raises:
            Exception: If transcription fails
        """
        try:
            # Create a file-like object from audio bytes
            audio_file = io.BytesIO(audio_data)
            audio_file.name = "audio.webm"  # Whisper API needs a filename

            # Call Whisper API
            response = await self.client.audio.transcriptions.create(
                model=self.config.whisper_model,
                file=audio_file,
                language=language or self.config.whisper_language,
                response_format="text",
            )

            text = response.strip() if isinstance(response, str) else response.text.strip()
            logger.info(f"Transcribed: {text[:100]}...")
            return text

        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise

    async def close(self) -> None:
        """Close the transcriber and clean up resources."""
        await self.client.close()
