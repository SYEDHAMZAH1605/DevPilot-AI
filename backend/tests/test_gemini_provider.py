import unittest
from unittest.mock import AsyncMock, MagicMock

import httpx
from google.genai import types

from app.providers.base import LLMMessage, ProviderRequestError
from app.providers.gemini import GeminiProvider


class GeminiProviderTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.client = MagicMock()
        self.client.aio.models.generate_content = AsyncMock()
        self.client.aio.aclose = AsyncMock()
        self.provider = GeminiProvider.__new__(GeminiProvider)
        self.provider._client = self.client

    async def test_translates_messages_and_returns_mocked_response(self) -> None:
        self.client.aio.models.generate_content.return_value = MagicMock(text="Hello from Gemini")
        messages = [
            LLMMessage(role="system", content="Be concise."),
            LLMMessage(role="user", content="Hi"),
            LLMMessage(role="assistant", content="Hello"),
            LLMMessage(role="user", content="What is next?"),
        ]

        result = await self.provider.generate_response(messages, model="gemini-test")

        self.assertEqual(result, "Hello from Gemini")
        call = self.client.aio.models.generate_content.await_args.kwargs
        self.assertEqual(call["model"], "gemini-test")
        self.assertEqual([item.role for item in call["contents"]], ["user", "model", "user"])
        self.assertIsInstance(call["config"], types.GenerateContentConfig)
        self.assertEqual(call["config"].system_instruction, "Be concise.")

    async def test_maps_transport_errors_to_provider_error(self) -> None:
        request = httpx.Request("POST", "https://generativelanguage.googleapis.com")
        self.client.aio.models.generate_content.side_effect = httpx.ConnectError(
            "connection failed",
            request=request,
        )

        with self.assertRaises(ProviderRequestError):
            await self.provider.generate_response(
                [LLMMessage(role="user", content="Hi")],
                model="gemini-test",
            )

    async def test_rejects_empty_model_response(self) -> None:
        self.client.aio.models.generate_content.return_value = MagicMock(text="  ")

        with self.assertRaises(ProviderRequestError):
            await self.provider.generate_response(
                [LLMMessage(role="user", content="Hi")],
                model="gemini-test",
            )


if __name__ == "__main__":
    unittest.main()
