"""Configuration management for olaf-voice."""

from pathlib import Path
from typing import Optional

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    """Application configuration with environment variable and YAML support."""

    model_config = SettingsConfigDict(
        env_prefix="OLAF_VOICE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Server settings
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8765, description="Server port")

    # OpenAI API settings
    openai_api_key: str = Field(default="", description="OpenAI API key")
    openai_base_url: Optional[str] = Field(
        default=None, description="Custom OpenAI API base URL (for OpenClaw proxy)"
    )

    # STT settings
    whisper_model: str = Field(default="whisper-1", description="Whisper model name")
    whisper_language: Optional[str] = Field(default=None, description="Language code (e.g., 'en')")

    # TTS settings
    tts_model: str = Field(default="tts-1", description="TTS model name")
    tts_voice: str = Field(
        default="alloy", description="TTS voice (alloy, echo, fable, onyx, nova, shimmer)"
    )
    tts_speed: float = Field(default=1.0, ge=0.25, le=4.0, description="TTS speed")

    # AI endpoint settings
    ai_model: str = Field(default="gpt-4o", description="AI model name")
    ai_system_prompt: str = Field(
        default="You are Olaf, a helpful AI assistant. Keep responses concise and conversational, "
        "optimized for voice interaction.",
        description="System prompt for AI",
    )
    ai_max_tokens: int = Field(default=500, description="Maximum tokens in AI response")
    ai_temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="AI temperature")

    # Audio settings
    vad_enabled: bool = Field(default=True, description="Enable voice activity detection")
    vad_sensitivity: float = Field(
        default=0.5, ge=0.0, le=1.0, description="VAD sensitivity (0=low, 1=high)"
    )
    music_volume: float = Field(
        default=0.3, ge=0.0, le=1.0, description="Background music volume"
    )
    music_duck_volume: float = Field(
        default=0.1, ge=0.0, le=1.0, description="Music volume when ducking"
    )

    # WebSocket settings
    ws_max_size: int = Field(default=10 * 1024 * 1024, description="Max WebSocket message size")
    ws_ping_interval: int = Field(default=20, description="WebSocket ping interval (seconds)")
    ws_ping_timeout: int = Field(default=20, description="WebSocket ping timeout (seconds)")

    @classmethod
    def from_yaml(cls, path: Path) -> "Config":
        """Load configuration from YAML file."""
        if not path.exists():
            return cls()

        with open(path, "r") as f:
            data = yaml.safe_load(f)

        return cls(**data)

    def to_yaml(self, path: Path) -> None:
        """Save configuration to YAML file."""
        data = self.model_dump(exclude_defaults=False)
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w") as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)


def get_config(config_path: Optional[Path] = None) -> Config:
    """
    Get application configuration.

    Precedence (highest to lowest):
    1. Environment variables (OLAF_VOICE_*)
    2. YAML config file
    3. Defaults
    """
    if config_path and config_path.exists():
        config = Config.from_yaml(config_path)
    else:
        config = Config()

    return config
