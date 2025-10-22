from .base import BaseModel, Field
from decimal import Decimal

class LegalMonetaryTotal(BaseModel):
    line_extension_amount: Decimal = Field(..., ge=0)
    tax_exclusive_amount: Decimal = Field(..., ge=0)
    tax_inclusive_amount: Decimal = Field(..., ge=0)
    allowance_total_amount: Decimal = Field(0, ge=0)
    charge_total_amount: Decimal = Field(0, ge=0)
    prepaid_amount: Decimal = Field(0, ge=0)
    payable_amount: Decimal = Field(..., ge=0)
    payable_rounding_amount: Optional[Decimal] = None