from fastapi import APIRouter

from app.schemas.health import HealthRead

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    response_model=HealthRead,
    summary="Check API health",
    description="Returns the health status of the DevPilot AI API.",
)
def get_health() -> HealthRead:
    return HealthRead(status="ok")
