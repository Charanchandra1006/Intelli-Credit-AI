"""Phase 2 Entity Resolution module for Indian corporate documents."""
from entity_resolution.entity_resolver import (
    EntityResolver,
    validate_cin,
    validate_din,
    validate_pan,
    validate_gstin,
)

__all__ = [
    "EntityResolver",
    "validate_cin",
    "validate_din",
    "validate_pan",
    "validate_gstin",
]
