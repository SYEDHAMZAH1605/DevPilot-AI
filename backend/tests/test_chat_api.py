import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.db.session import engine
from app.main import app
from app.providers.base import ProviderNotConfiguredError, ProviderRequestError


class ChatApiTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls) -> None:
        engine.dispose()

    def setUp(self) -> None:
        self.provider = SimpleNamespace(
            generate_response=AsyncMock(return_value="Mocked answer"),
            aclose=AsyncMock(),
        )
        self.settings = SimpleNamespace(gemini_model="gemini-default")

    def test_chat_uses_selected_model_and_returns_provider_response(self) -> None:
        with (
            patch("app.services.chat.create_llm_provider", return_value=self.provider),
            patch("app.services.chat.get_settings", return_value=self.settings),
            TestClient(app) as client,
        ):
            response = client.post(
                "/api/chat",
                json={
                    "model": "gemini-selected",
                    "messages": [{"role": "user", "content": "Hello"}],
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"content": "Mocked answer", "model": "gemini-selected"},
        )
        self.assertEqual(
            self.provider.generate_response.await_args.kwargs["model"],
            "gemini-selected",
        )
        self.provider.aclose.assert_awaited_once()

    def test_chat_uses_configured_default_model(self) -> None:
        with (
            patch("app.services.chat.create_llm_provider", return_value=self.provider),
            patch("app.services.chat.get_settings", return_value=self.settings),
            TestClient(app) as client,
        ):
            response = client.post(
                "/api/chat",
                json={"messages": [{"role": "user", "content": "Hello"}]},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["model"], "gemini-default")

    def test_unconfigured_provider_returns_service_unavailable(self) -> None:
        with (
            patch(
                "app.services.chat.create_llm_provider",
                side_effect=ProviderNotConfiguredError("secret details"),
            ),
            TestClient(app) as client,
        ):
            response = client.post(
                "/api/chat",
                json={"messages": [{"role": "user", "content": "Hello"}]},
            )

        self.assertEqual(response.status_code, 503)
        self.assertNotIn("secret details", response.text)

    def test_provider_failure_returns_sanitized_gateway_error(self) -> None:
        self.provider.generate_response.side_effect = ProviderRequestError("sensitive provider detail")
        with (
            patch("app.services.chat.create_llm_provider", return_value=self.provider),
            patch("app.services.chat.get_settings", return_value=self.settings),
            TestClient(app) as client,
        ):
            response = client.post(
                "/api/chat",
                json={"messages": [{"role": "user", "content": "Hello"}]},
            )

        self.assertEqual(response.status_code, 502)
        self.assertNotIn("sensitive provider detail", response.text)
        self.provider.aclose.assert_awaited_once()

    def test_chat_rejects_requests_without_user_messages(self) -> None:
        with TestClient(app) as client:
            response = client.post(
                "/api/chat",
                json={"messages": [{"role": "system", "content": "Only instructions"}]},
            )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
