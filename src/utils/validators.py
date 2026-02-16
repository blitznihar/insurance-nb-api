"""Validation utilities for the insurance API"""
import re
from typing import Optional


def validate_ssn(ssn: str) -> tuple[bool, Optional[str]]:
    """
    Validate SSN format and business rules
    
    Args:
        ssn: Social Security Number in format XXX-XX-XXXX
        
    Returns:
        Tuple of (is_valid, error_message)
        
    Rules:
        - Must be in format XXX-XX-XXXX
        - Area number (first 3 digits) cannot be 000, 666, or 900-999
        - Group number (middle 2 digits) cannot be 00  
        - Serial number (last 4 digits) cannot be 0000
        - Cannot be all zeros (000-00-0000)
        - Cannot be sequential test number (123-45-6789)
    """
    # Check format
    if not re.match(r'^\d{3}-\d{2}-\d{4}$', ssn):
        return False, "SSN must be in format XXX-XX-XXXX"
    
    # Remove hyphens for validation
    ssn_digits = ssn.replace('-', '')
    
    # Check for invalid patterns (all zeros, sequential)
    if ssn_digits == '000000000':
        return False, "SSN cannot be all zeros"
    
    if ssn_digits == '123456789':
        return False, "Invalid SSN pattern"
    
    # Area number (first 3 digits) cannot be 000, 666, or 900-999
    area_number = int(ssn_digits[:3])
    if area_number == 0:
        return False, "SSN area number cannot be 000"
    
    if area_number == 666:
        return False, "SSN area number cannot be 666"
    
    if area_number >= 900:
        return False, "SSN area number cannot be 900-999"
    
    # Group number (middle 2 digits) cannot be 00
    if ssn_digits[3:5] == '00':
        return False, "SSN group number cannot be 00"
    
    # Serial number (last 4 digits) cannot be 0000
    if ssn_digits[5:9] == '0000':
        return False, "SSN serial number cannot be 0000"
    
    return True, None


def validate_ssn_strict(ssn: str) -> str:
    """
    Validate SSN and raise ValueError on invalid input
    
    Args:
        ssn: Social Security Number in format XXX-XX-XXXX
        
    Returns:
        The validated SSN string
        
    Raises:
        ValueError: If SSN is invalid with detailed reason
    """
    is_valid, error_msg = validate_ssn(ssn)
    if not is_valid:
        raise ValueError(error_msg)
    return ssn
