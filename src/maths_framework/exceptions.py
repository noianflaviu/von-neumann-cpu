"""Custom exceptions for the Von Neumann CPU binary and logic framework."""


class CpuFrameworkError(Exception):
    """Base exception for all binary and digital logic framework errors."""


class InvalidBitError(CpuFrameworkError, ValueError):
    """Raised when a value is not a valid binary bit (integer 0 or 1)."""


class InvalidWordError(CpuFrameworkError, ValueError):
    """Raised when a binary word has invalid width, format, or numeric range."""


class InvalidAluOpError(CpuFrameworkError, ValueError):
    """Raised when an unsupported ALU operation or shift count is requested."""
