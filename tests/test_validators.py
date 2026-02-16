"""Tests for validation utilities"""
import pytest
from src.utils.validators import validate_ssn, validate_ssn_strict


class TestSSNValidation:
    """Test SSN validation logic"""
    
    # Valid SSNs
    @pytest.mark.parametrize("ssn", [
        "123-45-6788",  # Valid SSN (not sequential test number)
        "234-56-7890",
        "456-78-9012",
        "111-11-1111",
        "222-22-2222",
        "333-33-3333",
        "555-55-5555",
        "777-77-7777",
        "899-99-9999",  # 899 is valid (< 900)
    ])
    def test_valid_ssn(self, ssn):
        """Test valid SSN formats"""
        is_valid, error = validate_ssn(ssn)
        assert is_valid is True
        assert error is None
    
    @pytest.mark.parametrize("ssn", [
        "123-45-6788",
        "234-56-7890",
    ])
    def test_valid_ssn_strict(self, ssn):
        """Test valid SSN with strict validator"""
        result = validate_ssn_strict(ssn)
        assert result == ssn
    
    # Invalid format
    @pytest.mark.parametrize("ssn,expected_error", [
        ("12345-6789", "SSN must be in format XXX-XX-XXXX"),
        ("123456789", "SSN must be in format XXX-XX-XXXX"),
        ("123-456-789", "SSN must be in format XXX-XX-XXXX"),
        ("123-45-678", "SSN must be in format XXX-XX-XXXX"),
        ("12-45-6789", "SSN must be in format XXX-XX-XXXX"),
        ("abc-de-fghi", "SSN must be in format XXX-XX-XXXX"),
        ("123-45-678a", "SSN must be in format XXX-XX-XXXX"),
        ("", "SSN must be in format XXX-XX-XXXX"),
        ("123 45 6789", "SSN must be in format XXX-XX-XXXX"),
    ])
    def test_invalid_ssn_format(self, ssn, expected_error):
        """Test invalid SSN format"""
        is_valid, error = validate_ssn(ssn)
        assert is_valid is False
        assert error == expected_error
    
    # Invalid area number (000, 666, 900-999)
    @pytest.mark.parametrize("ssn,expected_error", [
        ("000-12-3456", "SSN area number cannot be 000"),
        ("666-12-3456", "SSN area number cannot be 666"),
        ("900-12-3456", "SSN area number cannot be 900-999"),
        ("999-12-3456", "SSN area number cannot be 900-999"),
        ("950-12-3456", "SSN area number cannot be 900-999"),
    ])
    def test_invalid_area_number(self, ssn, expected_error):
        """Test invalid SSN area numbers"""
        is_valid, error = validate_ssn(ssn)
        assert is_valid is False
        assert error == expected_error
    
    # Invalid group number (00)
    @pytest.mark.parametrize("ssn", [
        "123-00-4567",
        "456-00-7890",
        "789-00-1234",
    ])
    def test_invalid_group_number(self, ssn):
        """Test invalid SSN group number (cannot be 00)"""
        is_valid, error = validate_ssn(ssn)
        assert is_valid is False
        assert error == "SSN group number cannot be 00"
    
    # Invalid serial number (0000)
    @pytest.mark.parametrize("ssn", [
        "123-45-0000",
        "456-78-0000",
        "789-01-0000",
    ])
    def test_invalid_serial_number(self, ssn):
        """Test invalid SSN serial number (cannot be 0000)"""
        is_valid, error = validate_ssn(ssn)
        assert is_valid is False
        assert error == "SSN serial number cannot be 0000"
    
    # Special invalid patterns
    def test_all_zeros(self):
        """Test SSN cannot be all zeros"""
        is_valid, error = validate_ssn("000-00-0000")
        assert is_valid is False
        assert error == "SSN cannot be all zeros"
    
    def test_sequential_test_number(self):
        """Test SSN cannot be sequential test number"""
        is_valid, error = validate_ssn("123-45-6789")
        assert is_valid is False
        assert error == "Invalid SSN pattern"
    
    # Test strict validator raises exceptions
    @pytest.mark.parametrize("ssn,expected_error", [
        ("000-12-3456", "SSN area number cannot be 000"),
        ("666-12-3456", "SSN area number cannot be 666"),
        ("900-12-3456", "SSN area number cannot be 900-999"),
        ("123-00-4567", "SSN group number cannot be 00"),
        ("123-45-0000", "SSN serial number cannot be 0000"),
        ("000-00-0000", "SSN cannot be all zeros"),
        ("123-45-6789", "Invalid SSN pattern"),
        ("invalid", "SSN must be in format XXX-XX-XXXX"),
    ])
    def test_validate_ssn_strict_raises(self, ssn, expected_error):
        """Test that strict validator raises ValueError with correct messages"""
        with pytest.raises(ValueError, match=expected_error):
            validate_ssn_strict(ssn)
    
    # Boundary tests
    def test_area_number_899_is_valid(self):
        """Test that area number 899 is valid (boundary test)"""
        is_valid, error = validate_ssn("899-12-3456")
        assert is_valid is True
        assert error is None
    
    def test_area_number_900_is_invalid(self):
        """Test that area number 900 is invalid (boundary test)"""
        is_valid, error = validate_ssn("900-12-3456")
        assert is_valid is False
        assert error == "SSN area number cannot be 900-999"
    
    def test_group_number_01_is_valid(self):
        """Test that group number 01 is valid (boundary test)"""
        is_valid, error = validate_ssn("123-01-4567")
        assert is_valid is True
        assert error is None
    
    def test_serial_number_0001_is_valid(self):
        """Test that serial number 0001 is valid (boundary test)"""
        is_valid, error = validate_ssn("123-45-0001")
        assert is_valid is True
        assert error is None
