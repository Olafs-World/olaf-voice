"""Entry point for olaf-voice server."""

import argparse
import logging
import sys
from pathlib import Path

import uvicorn

from .config import get_config, Config


def setup_logging(verbose: bool = False) -> None:
    """
    Setup logging configuration.

    Args:
        verbose: Enable verbose (DEBUG) logging
    """
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def main() -> None:
    """Main entry point for olaf-voice server."""
    parser = argparse.ArgumentParser(
        description="Olaf Voice - Real-time voice call interface for AI assistants"
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="Path to YAML configuration file",
    )
    parser.add_argument(
        "--host",
        type=str,
        help="Server host (overrides config)",
    )
    parser.add_argument(
        "--port",
        type=int,
        help="Server port (overrides config)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging",
    )
    parser.add_argument(
        "--generate-config",
        type=Path,
        metavar="PATH",
        help="Generate example config file and exit",
    )

    args = parser.parse_args()

    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    # Handle config generation
    if args.generate_config:
        config = Config()
        config.to_yaml(args.generate_config)
        logger.info(f"Generated example config: {args.generate_config}")
        sys.exit(0)

    # Load configuration
    config = get_config(args.config)

    # Override with command-line arguments
    if args.host:
        config.host = args.host
    if args.port:
        config.port = args.port

    # Validate configuration
    if not config.openai_api_key:
        logger.error(
            "OpenAI API key not configured. Set OLAF_VOICE_OPENAI_API_KEY environment variable "
            "or add it to your config file."
        )
        sys.exit(1)

    logger.info(f"Starting Olaf Voice server on {config.host}:{config.port}")
    logger.info(f"AI Model: {config.ai_model}")
    logger.info(f"TTS Voice: {config.tts_voice}")
    logger.info(f"Whisper Model: {config.whisper_model}")

    # Run server
    uvicorn.run(
        "olaf_voice.server:create_app",
        factory=True,
        host=config.host,
        port=config.port,
        log_level="info" if not args.verbose else "debug",
        ws_max_size=config.ws_max_size,
        ws_ping_interval=config.ws_ping_interval,
        ws_ping_timeout=config.ws_ping_timeout,
    )


if __name__ == "__main__":
    main()
