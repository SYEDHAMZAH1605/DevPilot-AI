import logging

from fastapi import APIRouter, HTTPException, status

from app.providers.base import ProviderNotConfiguredError, ProviderRequestError
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat import complete_chat

logger = logging.getLogger(__name__)
router = APIRouter(tags=["chat"])


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Send a chat request to Gemini",
    description=(
        "Sends conversation messages to the configured Gemini model. API credentials "
        "are read only by the backend and are never included in the response."
    ),
    responses={
        status.HTTP_502_BAD_GATEWAY: {"description": "The AI provider request failed."},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "The AI provider is not configured."},
    },
)
async def post_chat(request: ChatRequest) -> ChatResponse:
    try:
        return await complete_chat(request)
    except ProviderNotConfiguredError as exc:
        logger.error("Chat request rejected because the Gemini provider is not configured.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gemini is not configured. Set DEVPILOT_GEMINI_API_KEY on the backend.",
        ) from exc
    except ProviderRequestError as exc:
        logger.warning("Chat request failed at the provider boundary.")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI provider could not complete the request.",
        ) from exc
