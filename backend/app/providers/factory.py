from app.core.config import Settings, get_settings
from app.providers.base import LLMProvider, ProviderNotConfiguredError
from app.providers.gemini import GeminiProvider


def create_llm_provider(settings: Settings | None = None) -> LLMProvider:
    settings = settings or get_settings()
    if settings.gemini_api_key is None:
        raise ProviderNotConfiguredError("The Gemini API key is not configured.")

    api_key = settings.gemini_api_key.get_secret_value().strip()
    if not api_key:
        raise ProviderNotConfiguredError("The Gemini API key is not configured.")

    return GeminiProvider(api_key=api_key)
