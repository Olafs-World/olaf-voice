"""AI assistant integration using OpenAI-compatible API."""

import logging
from typing import List, Dict, Any

from openai import AsyncOpenAI

from .config import Config

logger = logging.getLogger(__name__)


class AIAssistant:
    """Handles AI conversation using OpenAI-compatible API."""

    def __init__(self, config: Config):
        """
        Initialize AI assistant.

        Args:
            config: Application configuration
        """
        self.config = config
        self.client = AsyncOpenAI(
            api_key=config.openai_api_key,
            base_url=config.openai_base_url,
        )
        self.conversation_history: List[Dict[str, str]] = []

    async def chat(self, user_message: str, include_history: bool = True) -> str:
        """
        Send a message to the AI and get a response.

        Args:
            user_message: User's message
            include_history: Whether to include conversation history

        Returns:
            AI's response text

        Raises:
            Exception: If chat fails
        """
        try:
            # Build messages
            messages: List[Dict[str, Any]] = []

            # Add system prompt
            if self.config.ai_system_prompt:
                messages.append({"role": "system", "content": self.config.ai_system_prompt})

            # Add conversation history if requested
            if include_history:
                messages.extend(self.conversation_history)

            # Add current user message
            messages.append({"role": "user", "content": user_message})

            logger.info(f"Sending to AI: {user_message[:100]}...")

            # Call AI API
            response = await self.client.chat.completions.create(
                model=self.config.ai_model,
                messages=messages,
                max_tokens=self.config.ai_max_tokens,
                temperature=self.config.ai_temperature,
            )

            assistant_message = response.choices[0].message.content or ""
            logger.info(f"AI response: {assistant_message[:100]}...")

            # Update conversation history
            self.conversation_history.append({"role": "user", "content": user_message})
            self.conversation_history.append({"role": "assistant", "content": assistant_message})

            # Keep history manageable (last 10 exchanges = 20 messages)
            if len(self.conversation_history) > 20:
                self.conversation_history = self.conversation_history[-20:]

            return assistant_message

        except Exception as e:
            logger.error(f"AI chat failed: {e}")
            raise

    def clear_history(self) -> None:
        """Clear conversation history."""
        self.conversation_history.clear()
        logger.info("Conversation history cleared")

    async def close(self) -> None:
        """Close the AI assistant and clean up resources."""
        await self.client.close()
