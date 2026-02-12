"""Text-to-speech synthesis using OpenAI TTS API."""

import logging
from typing import Optional

from openai import AsyncOpenAI

from .config import Config

logger = logging.getLogger(__name__)


class TextToSpeech:
    """Handles text-to-speech synthesis using OpenAI TTS API."""

    VALID_VOICES = {"alloy", "echo", "fable", "onyx", "nova", "shimmer"}

    def __init__(self, config: Config):
        """
        Initialize TTS engine.

        Args:
            config: Application configuration
        """
        self.config = config
        self.client = AsyncOpenAI(
            api_key=config.openai_api_key,
            base_url=config.openai_base_url,
        )

        if config.tts_voice not in self.VALID_VOICES:
            logger.warning(
                f"Invalid voice '{config.tts_voice}', using 'alloy'. "
                f"Valid voices: {', '.join(sorted(self.VALID_VOICES))}"
            )

    async def synthesize(
        self, text: str, voice: Optional[str] = None, speed: Optional[float] = None
    ) -> bytes:
        """
        Convert text to speech audio.

        Args:
            text: Text to synthesize
            voice: Optional voice override (alloy, echo, fable, onyx, nova, shimmer)
            speed: Optional speed override (0.25 to 4.0)

        Returns:
            Audio data in MP3 format

        Raises:
            Exception: If synthesis fails
        """
        try:
            voice = voice or self.config.tts_voice
            if voice not in self.VALID_VOICES:
                voice = "alloy"

            speed = speed or self.config.tts_speed

            logger.info(f"Synthesizing: {text[:100]}... (voice={voice}, speed={speed})")

            response = await self.client.audio.speech.create(
                model=self.config.tts_model,
                voice=voice,  # type: ignore
                input=text,
                speed=speed,
                response_format="mp3",
            )

            # Read the streaming response
            audio_data = b""
            async for chunk in response.iter_bytes():
                audio_data += chunk

            logger.info(f"Synthesized {len(audio_data)} bytes")
            return audio_data

        except Exception as e:
            logger.error(f"TTS synthesis failed: {e}")
            raise

    async def close(self) -> None:
        """Close the TTS engine and clean up resources."""
        await self.client.close()
