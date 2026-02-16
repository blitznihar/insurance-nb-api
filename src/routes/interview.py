from fastapi import APIRouter, HTTPException, status, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
import logging
from ..models.requests import StartInterviewRequest, ChatRequest
from ..models.responses import StartInterviewResponse, ChatResponse
from ..services.mongo_service import mongo_service
from ..services.foundry_agent_service import foundry_service
from datetime import datetime

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/interview", tags=["Interview"])
limiter = Limiter(key_func=get_remote_address)


@router.post("/start", response_model=StartInterviewResponse)
@limiter.limit("10/minute")
async def start_interview(request: Request, body: StartInterviewRequest):
    """
    Start underwriting interview
    
    - Creates Azure AI Foundry thread
    - Stores thread metadata in MongoDB
    """
    try:
        # Create AI Foundry thread
        thread_id = await foundry_service.create_thread()
        
        # Store thread in DB
        thread_data = {
            "thread_id": thread_id,
            "customer_id": body.customer_id,
            "status": "active",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        await mongo_service.create_thread(thread_data)
        
        logger.info(f"Started interview for customer {body.customer_id}, thread {thread_id}")
        
        return StartInterviewResponse(
            thread_id=thread_id,
            status="ready"
        )
        
    except Exception as e:
        logger.error(f"Failed to start interview: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start interview"
        )


@router.post("/chat", response_model=ChatResponse)
@limiter.limit("20/minute")
async def chat(request: Request, body: ChatRequest):
    """
    Send message to underwriting agent
    
    - Validates thread exists
    - Sends message to AI Foundry agent
    - Returns assistant response
    """
    try:
        # Validate thread exists
        thread = await mongo_service.get_thread(body.thread_id)
        if not thread:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Thread not found"
            )
        
        if thread["status"] != "active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Thread is not active"
            )
        
        # Send to agent and get response
        assistant_response = await foundry_service.send_message_and_run(
            thread_id=body.thread_id,
            message=body.message
        )
        
        logger.info(f"Chat exchange on thread {body.thread_id}")
        
        return ChatResponse(
            assistant_response=assistant_response
        )
        
    except HTTPException:
        raise
    except TimeoutError:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Agent response timeout. Please try again."
        )
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process chat message"
        )