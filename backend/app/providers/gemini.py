import logging
from typing import Sequence

import httpx
from google import genai
from google.genai import errors, types

from app.providers.base import LLMMessage, LLMProvider, ProviderRequestError

logger = logging.getLogger(__name__)


class GeminiProvider(LLMProvider):
    def __init__(self, api_key: str) -> None:
        self._client = genai.Client(api_key=api_key)

    async def generate_response(self, messages: Sequence[LLMMessage], *, model: str) -> str:
        system_instruction = "\n\n".join(
            message.content for message in messages if message.role == "system"
        )
        contents = [
            types.Content(
                role="model" if message.role == "assistant" else "user",
                parts=[types.Part.from_text(text=message.content)],
            )
            for message in messages
            if message.role != "system"
        ]
        if not contents:
            raise ProviderRequestError("At least one conversational message is required.")

        config = (
            types.GenerateContentConfig(system_instruction=system_instruction)
            if system_instruction
            else None
        )
        try:
            response = await self._client.aio.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )
            text = response.text
        except (errors.APIError, httpx.HTTPError, TimeoutError, ValueError) as exc:
            logger.warning("Gemini request failed (%s).", type(exc).__name__)
            raise ProviderRequestError("The Gemini provider request failed.") from exc

        if not text or not text.strip():
            logger.warning("Gemini returned an empty response.")
            raise ProviderRequestError("The Gemini provider returned an empty response.")
        return text.strip()

    async def aclose(self) -> None:
        await self._client.aio.aclose()
