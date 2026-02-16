from fastapi import APIRouter, HTTPException, status, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
import hashlib
import logging
from ..models.requests import CustomerLookupRequest
from ..models.responses import CustomerLookupResponse
from ..services.mongo_service import mongo_service
from datetime import datetime

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/customer", tags=["Customer"])
limiter = Limiter(key_func=get_remote_address)


@router.post("/lookup", response_model=CustomerLookupResponse)
@limiter.limit("10/minute")
async def customer_lookup(request: Request, body: CustomerLookupRequest):
    """
    Look up customer by SSN
    
    - Hashes SSN for secure storage/lookup
    - Returns customer profile if found
    - Creates new record if not found
    """
    try:
        # Hash SSN for secure storage (never store plaintext)
        ssn_hash = hashlib.sha256(body.ssn.encode()).hexdigest()
        
        # Check if customer exists
        customer = await mongo_service.find_customer_by_ssn(ssn_hash)
        
        if not customer:
            # Create new customer (simulated data for demo)
            customer_data = {
                "ssn_hash": ssn_hash,
                "ssn_last_4": body.ssn[-4:],
                "first_name": body.first_name,  # Should be encrypted in production
                "last_name": body.last_name,    # Should be encrypted in production
                "email": body.email,            # Should be encrypted in production
                "address": "123 Main St, Anytown, USA",
                "credit_score": 720,
                "history": {
                    "prior_applications": 0
                },
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
            
            customer_id = await mongo_service.create_customer(customer_data)
            customer = await mongo_service.find_customer_by_ssn(ssn_hash)
        
        # Audit log
        await mongo_service.create_audit_event({
            "event_type": "CUSTOMER_LOOKUP",
            "customer_id": str(customer["_id"]),
            "action": "READ",
            "timestamp": datetime.utcnow(),
            "ip_address": get_remote_address(request),
            "data_accessed": ["ssn_last_4", "credit_score", "address"]
        })
        
        return CustomerLookupResponse(
            customer_id=str(customer["_id"]),
            address=customer["address"],
            credit_score=customer["credit_score"],
            history=customer["history"]
        )
        
    except ValueError as e:
        logger.warning(f"Customer lookup validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Customer lookup error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to look up customer"
        )