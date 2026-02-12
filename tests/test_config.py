"""Tests for configuration module."""

import os
from pathlib import Path
import tempfile

import pytest
import yaml

from olaf_voice.config import Config, get_config


def test_default_config():
    """Test default configuration values."""
    config = Config()

    assert config.host == "0.0.0.0"
    assert config.port == 8765
    assert config.whisper_model == "whisper-1"
    assert config.tts_model == "tts-1"
    assert config.tts_voice == "alloy"
    assert config.ai_model == "gpt-4o"
    assert config.vad_enabled is True
    assert config.music_volume == 0.3


def test_config_from_env():
    """Test configuration from environment variables."""
    os.environ["OLAF_VOICE_HOST"] = "127.0.0.1"
    os.environ["OLAF_VOICE_PORT"] = "9000"
    os.environ["OLAF_VOICE_OPENAI_API_KEY"] = "test-key"
    os.environ["OLAF_VOICE_TTS_VOICE"] = "nova"

    try:
        config = Config()

        assert config.host == "127.0.0.1"
        assert config.port == 9000
        assert config.openai_api_key == "test-key"
        assert config.tts_voice == "nova"
    finally:
        # Cleanup
        del os.environ["OLAF_VOICE_HOST"]
        del os.environ["OLAF_VOICE_PORT"]
        del os.environ["OLAF_VOICE_OPENAI_API_KEY"]
        del os.environ["OLAF_VOICE_TTS_VOICE"]


def test_config_from_yaml():
    """Test configuration from YAML file."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml_data = {
            "host": "192.168.1.1",
            "port": 7777,
            "openai_api_key": "yaml-key",
            "tts_voice": "echo",
            "ai_model": "gpt-3.5-turbo",
        }
        yaml.dump(yaml_data, f)
        yaml_path = Path(f.name)

    try:
        config = Config.from_yaml(yaml_path)

        assert config.host == "192.168.1.1"
        assert config.port == 7777
        assert config.openai_api_key == "yaml-key"
        assert config.tts_voice == "echo"
        assert config.ai_model == "gpt-3.5-turbo"
    finally:
        yaml_path.unlink()


def test_config_to_yaml():
    """Test saving configuration to YAML file."""
    config = Config(
        host="localhost",
        port=8888,
        openai_api_key="test-key",
        tts_voice="shimmer",
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        yaml_path = Path(tmpdir) / "config.yaml"
        config.to_yaml(yaml_path)

        assert yaml_path.exists()

        # Load and verify
        loaded_config = Config.from_yaml(yaml_path)
        assert loaded_config.host == "localhost"
        assert loaded_config.port == 8888
        assert loaded_config.openai_api_key == "test-key"
        assert loaded_config.tts_voice == "shimmer"


def test_get_config_no_file():
    """Test get_config with no file."""
    config = get_config(Path("/nonexistent/config.yaml"))
    assert isinstance(config, Config)
    assert config.host == "0.0.0.0"


def test_get_config_with_file():
    """Test get_config with file."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump({"port": 5555}, f)
        yaml_path = Path(f.name)

    try:
        config = get_config(yaml_path)
        assert config.port == 5555
    finally:
        yaml_path.unlink()


def test_config_validation():
    """Test configuration validation."""
    # Test valid values
    config = Config(
        tts_speed=1.5,
        vad_sensitivity=0.7,
        music_volume=0.5,
    )
    assert config.tts_speed == 1.5
    assert config.vad_sensitivity == 0.7
    assert config.music_volume == 0.5

    # Test boundary values
    config = Config(tts_speed=0.25, vad_sensitivity=0.0, music_volume=1.0)
    assert config.tts_speed == 0.25
    assert config.vad_sensitivity == 0.0
    assert config.music_volume == 1.0
