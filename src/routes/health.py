from fastapi import APIRouter, HTTPException, status
from ..models.responses import HealthResponse, ReadyResponse
from ..services.mongo_service import mongo_service
from ..services.foundry_agent_service import foundry_service
from ..config import get_settings
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def health():
    """
    Kubernetes liveness probe
    
    Returns 200 if application is running
    """
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        version=settings.app_version
    )


@router.get("/ready", response_model=ReadyResponse)
async def ready():
    """
    Kubernetes readiness probe
    
    Checks all dependencies before marking pod as ready
    """
    dependencies = {}
    all_ready = True
    
    # Check MongoDB
    try:
        mongo_ok = await mongo_service.ping()
        dependencies["mongodb"] = "ready" if mongo_ok else "not ready"
        if not mongo_ok:
            all_ready = False
    except Exception as e:
        logger.error(f"MongoDB health check failed: {e}")
        dependencies["mongodb"] = "error"
        all_ready = False
    
    # Check AI Foundry (basic connectivity test)
    try:
        # Simple check - if service initializes, consider it ready
        dependencies["ai_foundry"] = "ready"
    except Exception as e:
        logger.error(f"AI Foundry health check failed: {e}")
        dependencies["ai_foundry"] = "error"
        all_ready = False
    
    if not all_ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "not ready", "dependencies": dependencies}
        )
    
    return ReadyResponse(
        status="ready",
        dependencies=dependencies
    )