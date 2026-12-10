from app.core.config import get_settings
from app.providers.base import LLMMessage
from app.providers.factory import create_llm_provider
from app.schemas.chat import ChatRequest, ChatResponse


async def complete_chat(request: ChatRequest) -> ChatResponse:
    model = request.model or get_settings().gemini_model
    provider = create_llm_provider()
    try:
        content = await provider.generate_response(
            [
                LLMMessage(role=message.role, content=message.content)
                for message in request.messages
            ],
            model=model,
        )
    finally:
        await provider.aclose()

    return ChatResponse(content=content, model=model)
