from .base import BaseModel, Field, AllowanceChargeReasonCode
from typing import Optional
from decimal import Decimal

class AllowanceCharge(BaseModel):
    id: Optional[str] = None
    charge_indicator: bool = Field(..., description="False=Descuento, True=Cargo")
    allowance_charge_reason_code: Optional[AllowanceChargeReasonCode] = None
    allowance_charge_reason: Optional[str] = None
    multiplier_factor_numeric: Optional[Decimal] = None
    amount: Decimal = Field(..., ge=0)
    base_amount: Optional[Decimal] = None
    sequence_numeric: Optional[int] = None
    currency_id: Optional[str] = "COP"