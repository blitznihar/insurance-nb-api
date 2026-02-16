from fastapi import APIRouter, HTTPException, status, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
import logging
from ..models.requests import FinalSubmitRequest
from ..models.responses import FinalSubmitResponse
from ..services.mongo_service import mongo_service
from ..services.foundry_agent_service import foundry_service
from datetime import datetime

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/submit", tags=["Submit"])
limiter = Limiter(key_func=get_remote_address)


@router.post("/final", response_model=FinalSubmitResponse)
@limiter.limit("5/minute")
async def final_submit(request: Request, body: FinalSubmitRequest):
    """
    Get final underwriting decision
    
    - Requests structured decision from agent
    - Saves decision to database
    - Creates audit log
    - Returns decision with explanation
    """
    try:
        # Validate thread
        thread = await mongo_service.get_thread(body.thread_id)
        if not thread:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Thread not found"
            )
        
        # Get final decision from agent
        decision_data = await foundry_service.get_final_decision(body.thread_id)
        
        # Save to database
        decision_record = {
            "customer_id": body.customer_id,
            "thread_id": body.thread_id,
            "decision": decision_data["decision"],
            "tier": decision_data["tier"],
            "premium_multiplier": decision_data["premium_multiplier"],
            "explanation": decision_data["explanation"],
            "top_factors": decision_data["top_factors"],
            "reconsideration_path": decision_data.get("reconsideration_path"),
            "created_at": datetime.utcnow()
        }
        
        decision_id = await mongo_service.save_decision(decision_record)
        
        # Audit log
        await mongo_service.create_audit_event({
            "event_type": "DECISION_MADE",
            "customer_id": body.customer_id,
            "thread_id": body.thread_id,
            "decision_id": decision_id,
            "action": "WRITE",
            "timestamp": datetime.utcnow(),
            "decision": decision_data["decision"],
            "tier": decision_data["tier"]
        })
        
        logger.info(f"Final decision made: {decision_data['decision']} / {decision_data['tier']}")
        
        return FinalSubmitResponse(**decision_data)
        
    except ValueError as e:
        logger.error(f"Invalid agent response: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Agent returned invalid decision format"
        )
    except Exception as e:
        logger.error(f"Final submit error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get final decision"
        )