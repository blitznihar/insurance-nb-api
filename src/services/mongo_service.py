from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError, ConnectionFailure
from typing import Optional
import logging
from ..config import get_settings

logger = logging.getLogger(__name__)


class MongoService:
    """MongoDB service for customer data access"""
    
    def __init__(self):
        self.settings = get_settings()
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None
    
    async def connect(self):
        """Connect to MongoDB"""
        try:
            self.client = AsyncIOMotorClient(self.settings.mongo_uri)
            self.db = self.client[self.settings.mongo_db_name]
            # Test connection
            await self.client.admin.command('ping')
            logger.info("Successfully connected to MongoDB")
        except ConnectionFailure as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    async def disconnect(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")
    
    async def ping(self) -> bool:
        """Health check - ping MongoDB"""
        try:
            await self.client.admin.command('ping')
            return True
        except Exception as e:
            logger.error(f"MongoDB ping failed: {e}")
            return False
    
    async def find_customer_by_ssn(self, ssn_hash: str) -> Optional[dict]:
        """Find customer by hashed SSN"""
        collection = self.db.customers
        return await collection.find_one({"ssn_hash": ssn_hash})
    
    async def create_customer(self, customer_data: dict) -> str:
        """Create new customer record"""
        collection = self.db.customers
        try:
            result = await collection.insert_one(customer_data)
            return str(result.inserted_id)
        except DuplicateKeyError:
            logger.warning(f"Duplicate customer SSN detected")
            raise ValueError("Customer already exists")
    
    async def create_application(self, application_data: dict) -> str:
        """Create new application record"""
        collection = self.db.applications
        result = await collection.insert_one(application_data)
        return str(result.inserted_id)
    
    async def create_thread(self, thread_data: dict) -> str:
        """Create underwriting thread"""
        collection = self.db.underwriting_threads
        result = await collection.insert_one(thread_data)
        return str(result.inserted_id)
    
    async def get_thread(self, thread_id: str) -> Optional[dict]:
        """Get thread by ID"""
        collection = self.db.underwriting_threads
        return await collection.find_one({"thread_id": thread_id})
    
    async def save_decision(self, decision_data: dict) -> str:
        """Save final underwriting decision"""
        collection = self.db.decisions
        result = await collection.insert_one(decision_data)
        return str(result.inserted_id)
    
    async def create_audit_event(self, event_data: dict) -> str:
        """Create immutable audit log entry"""
        collection = self.db.audit_events
        result = await collection.insert_one(event_data)
        return str(result.inserted_id)


# Global instance
mongo_service = MongoService()