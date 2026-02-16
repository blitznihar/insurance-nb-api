"""Tests for customer routes"""
import os

# Set test environment variables before importing modules
os.environ.setdefault("MONGO_URI", "mongodb://test:27017")
os.environ.setdefault("FOUNDRY_PROJECT_CONNECTION_STRING", "test_connection")
os.environ.setdefault("FOUNDRY_AGENT_ID", "test_agent")
os.environ.setdefault("ENCRYPTION_KEY", "test_key_1234567890123456789012345")

# ruff: noqa: E402
from datetime import datetime
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from bson import ObjectId
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from src.routes.customer import router
from src.services.mongo_service import mongo_service


# Create test app
@pytest.fixture
def test_app():
    """Create a FastAPI test app"""
    app = FastAPI()
    app.include_router(router)
    return app


@pytest_asyncio.fixture
async def client(test_app):
    """Create an async test client"""
    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def mock_customer_data():
    """Mock customer data"""
    return {
        "_id": ObjectId("507f1f77bcf86cd799439011"),
        "ssn_hash": "ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f",
        "ssn_last_4": "6788",
        "first_name": "John",
        "last_name": "Doe",
        "email": "john.doe@example.com",
        "address": "123 Main St, Anytown, USA",
        "credit_score": 720,
        "history": {
            "prior_applications": 0
        },
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }


@pytest.fixture
def valid_customer_request():
    """Valid customer lookup request data"""
    return {
        "first_name": "John",
        "last_name": "Doe",
        "email": "john.doe@example.com",
        "ssn": "123-45-6788"
    }


class TestCustomerLookup:
    """Test customer lookup endpoint"""
    
    @pytest.mark.asyncio
    async def test_lookup_existing_customer(
        self, client, valid_customer_request, mock_customer_data
    ):
        """Test lookup for existing customer"""
        with (
            patch.object(
                mongo_service, 'find_customer_by_ssn', new_callable=AsyncMock
            ) as mock_find,
            patch.object(
                mongo_service, 'create_audit_event', new_callable=AsyncMock
            ) as mock_audit,
        ):
            
            mock_find.return_value = mock_customer_data
            
            response = await client.post("/customer/lookup", json=valid_customer_request)
            
            assert response.status_code == 200
            data = response.json()
            assert data["customer_id"] == "507f1f77bcf86cd799439011"
            assert data["address"] == "123 Main St, Anytown, USA"
            assert data["credit_score"] == 720
            assert data["history"] == {"prior_applications": 0}
            
            # Verify mongo service was called
            mock_find.assert_called_once()
            mock_audit.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_lookup_new_customer(self, client, valid_customer_request):
        """Test lookup creates new customer if not found"""
        new_customer_id = ObjectId("507f1f77bcf86cd799439012")
        new_customer_data = {
            "_id": new_customer_id,
            "ssn_hash": "ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f",
            "ssn_last_4": "6788",
            "first_name": "John",
            "last_name": "Doe",
            "email": "john.doe@example.com",
            "address": "123 Main St, Anytown, USA",
            "credit_score": 720,
            "history": {"prior_applications": 0},
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        with (
            patch.object(
                mongo_service, 'find_customer_by_ssn', new_callable=AsyncMock
            ) as mock_find,
            patch.object(
                mongo_service, 'create_customer', new_callable=AsyncMock
            ) as mock_create,
            patch.object(
                mongo_service, 'create_audit_event', new_callable=AsyncMock
            ) as mock_audit,
        ):
            
            # First call returns None (customer not found), second call returns new customer
            mock_find.side_effect = [None, new_customer_data]
            mock_create.return_value = new_customer_id
            
            response = await client.post("/customer/lookup", json=valid_customer_request)
            
            assert response.status_code == 200
            data = response.json()
            assert data["customer_id"] == "507f1f77bcf86cd799439012"
            assert data["credit_score"] == 720
            
            # Verify customer was created
            mock_create.assert_called_once()
            assert mock_find.call_count == 2
            mock_audit.assert_called_once()
    
    # SSN Validation Tests
    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "ssn,expected_error",
        [
            ("000-12-3456", "SSN area number cannot be 000"),
            ("666-12-3456", "SSN area number cannot be 666"),
            ("900-12-3456", "SSN area number cannot be 900-999"),
            ("123-00-4567", "SSN group number cannot be 00"),
            ("123-45-0000", "SSN serial number cannot be 0000"),
            ("000-00-0000", "SSN cannot be all zeros"),
            ("123-45-6789", "Invalid SSN pattern"),
        ],
    )
    async def test_invalid_ssn_business_rules(
        self, client, valid_customer_request, ssn, expected_error
    ):
        """Test SSN validation rejects invalid business rules"""
        request_data = valid_customer_request.copy()
        request_data["ssn"] = ssn
        
        response = await client.post("/customer/lookup", json=request_data)
        
        assert response.status_code == 422
        error_detail = response.json()
        assert "detail" in error_detail
    
    @pytest.mark.asyncio
    @pytest.mark.parametrize("ssn", [
        "12345-6789",
        "123456789",
        "123-456-789",
        "abc-de-fghi",
        "",
        "123 45 6789",
    ])
    async def test_invalid_ssn_format(self, client, valid_customer_request, ssn):
        """Test SSN validation rejects invalid formats"""
        request_data = valid_customer_request.copy()
        request_data["ssn"] = ssn
        
        response = await client.post("/customer/lookup", json=request_data)
        
        assert response.status_code == 422
    
    # Field Validation Tests
    @pytest.mark.asyncio
    async def test_missing_required_fields(self, client):
        """Test validation when required fields are missing"""
        response = await client.post("/customer/lookup", json={})
        
        assert response.status_code == 422
        error_detail = response.json()
        assert "detail" in error_detail
    
    @pytest.mark.asyncio
    @pytest.mark.parametrize("field", ["first_name", "last_name", "email", "ssn"])
    async def test_missing_individual_field(self, client, valid_customer_request, field):
        """Test validation when individual field is missing"""
        request_data = valid_customer_request.copy()
        del request_data[field]
        
        response = await client.post("/customer/lookup", json=request_data)
        
        assert response.status_code == 422
    
    @pytest.mark.asyncio
    async def test_invalid_email_format(self, client, valid_customer_request):
        """Test validation rejects invalid email format"""
        request_data = valid_customer_request.copy()
        request_data["email"] = "not-an-email"
        
        response = await client.post("/customer/lookup", json=request_data)
        
        assert response.status_code == 422
    
    @pytest.mark.asyncio
    @pytest.mark.parametrize("name", ["", " " * 150])
    async def test_invalid_name_length(self, client, valid_customer_request, name):
        """Test validation for name field length constraints"""
        request_data = valid_customer_request.copy()
        request_data["first_name"] = name
        
        response = await client.post("/customer/lookup", json=request_data)
        
        assert response.status_code == 422
    
    @pytest.mark.asyncio
    async def test_valid_names_with_special_characters(
        self, client, valid_customer_request, mock_customer_data
    ):
        """Test that names with hyphens, apostrophes, spaces are valid"""
        with (
            patch.object(
                mongo_service, 'find_customer_by_ssn', new_callable=AsyncMock
            ) as mock_find,
            patch.object(
                mongo_service, 'create_audit_event', new_callable=AsyncMock
            ),
        ):
            
            mock_find.return_value = mock_customer_data
            
            test_names = [
                ("Mary-Jane", "O'Connor"),
                ("Jean", "Van Der Berg"),
                ("José", "García"),
            ]
            
            for first, last in test_names:
                request_data = valid_customer_request.copy()
                request_data["first_name"] = first
                request_data["last_name"] = last
                
                response = await client.post("/customer/lookup", json=request_data)
                assert response.status_code == 200
    
    # Error Handling Tests
    @pytest.mark.asyncio
    async def test_database_error_handling(self, client, valid_customer_request):
        """Test error handling when database operation fails"""
        with patch.object(
            mongo_service, 'find_customer_by_ssn', new_callable=AsyncMock
        ) as mock_find:
            mock_find.side_effect = Exception("Database connection error")
            
            response = await client.post("/customer/lookup", json=valid_customer_request)
            
            assert response.status_code == 500
            error_detail = response.json()
            assert "detail" in error_detail
    
    @pytest.mark.asyncio
    async def test_customer_creation_error(self, client, valid_customer_request):
        """Test error handling when customer creation fails"""
        with (
            patch.object(
                mongo_service, 'find_customer_by_ssn', new_callable=AsyncMock
            ) as mock_find,
            patch.object(
                mongo_service, 'create_customer', new_callable=AsyncMock
            ) as mock_create,
        ):
            
            mock_find.return_value = None
            mock_create.side_effect = Exception("Failed to create customer")
            
            response = await client.post("/customer/lookup", json=valid_customer_request)
            
            assert response.status_code == 500
    
    # Security Tests
    @pytest.mark.asyncio
    async def test_ssn_is_hashed(
        self, client, valid_customer_request, mock_customer_data
    ):
        """Test that SSN is hashed before storage/lookup"""
        with (
            patch.object(
                mongo_service, 'find_customer_by_ssn', new_callable=AsyncMock
            ) as mock_find,
            patch.object(
                mongo_service, 'create_audit_event', new_callable=AsyncMock
            ),
        ):
            
            mock_find.return_value = mock_customer_data
            
            response = await client.post("/customer/lookup", json=valid_customer_request)
            
            assert response.status_code == 200
            
            # Verify the SSN was hashed (not passed as plaintext)
            call_args = mock_find.call_args[0]
            ssn_hash = call_args[0]
            
            # Hash should be 64 characters (SHA-256)
            assert len(ssn_hash) == 64
            assert ssn_hash != valid_customer_request["ssn"]
    
    @pytest.mark.asyncio
    async def test_response_contains_only_last_4_ssn(self, client, valid_customer_request, mock_customer_data):
        """Test that response contains only last 4 digits of SSN"""
        with patch.object(mongo_service, 'find_customer_by_ssn', new_callable=AsyncMock) as mock_find, \
             patch.object(mongo_service, 'create_audit_event', new_callable=AsyncMock):
            
            mock_find.return_value = mock_customer_data
            
            response = await client.post("/customer/lookup", json=valid_customer_request)
            
            assert response.status_code == 200
            data = response.json()
            
            # Response should not contain full SSN
            response_str = str(data)
            assert "123-45-6788" not in response_str
            assert valid_customer_request["ssn"] not in response_str
    
    @pytest.mark.asyncio
    async def test_audit_event_created(self, client, valid_customer_request, mock_customer_data):
        """Test that audit event is created for customer lookup"""
        with patch.object(mongo_service, 'find_customer_by_ssn', new_callable=AsyncMock) as mock_find, \
             patch.object(mongo_service, 'create_audit_event', new_callable=AsyncMock) as mock_audit:
            
            mock_find.return_value = mock_customer_data
            
            response = await client.post("/customer/lookup", json=valid_customer_request)
            
            assert response.status_code == 200
            
            # Verify audit event was created
            mock_audit.assert_called_once()
            audit_data = mock_audit.call_args[0][0]
            assert audit_data["event_type"] == "CUSTOMER_LOOKUP"
            assert audit_data["action"] == "READ"
            assert "data_accessed" in audit_data


class TestCustomerRequestModel:
    """Test CustomerLookupRequest Pydantic model directly"""
    
    def test_valid_request_model(self):
        """Test that valid data creates a valid model"""
        from src.models.requests import CustomerLookupRequest
        
        data = {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john.doe@example.com",
            "ssn": "123-45-6788"
        }
        
        request = CustomerLookupRequest(**data)
        assert request.first_name == "John"
        assert request.last_name == "Doe"
        assert request.email == "john.doe@example.com"
        assert request.ssn == "123-45-6788"
    
    @pytest.mark.parametrize("ssn", [
        "000-12-3456",
        "666-12-3456",
        "900-12-3456",
        "123-00-4567",
        "123-45-0000",
        "000-00-0000",
        "123-45-6789",
        "invalid",
    ])
    def test_invalid_ssn_raises_validation_error(self, ssn):
        """Test that invalid SSN raises ValidationError"""
        from src.models.requests import CustomerLookupRequest
        from pydantic import ValidationError
        
        data = {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john.doe@example.com",
            "ssn": ssn
        }
        
        with pytest.raises(ValidationError):
            CustomerLookupRequest(**data)
