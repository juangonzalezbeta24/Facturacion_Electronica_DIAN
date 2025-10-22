from .base import BaseModel, Field, TaxTypeCode
from typing import List, Optional
from decimal import Decimal
from .validation_rules import DianValidationRules

class TaxCategory(BaseModel):
    id: str = Field(..., description="Código del impuesto")
    percent: Optional[Decimal] = None
    tax_exemption_reason_code: Optional[str] = None
    tax_exemption_reason: Optional[str] = None
    tier_range: Optional[str] = None
    tax_scheme_id: str = Field(..., description="ID esquema tributario")
    tax_scheme_name: str = Field(..., description="Nombre esquema tributario")
    tax_type_code: TaxTypeCode = Field(..., description="Tipo de impuesto DIAN")
    
    @validator('tax_type_code')
    def validate_tax_type(cls, v):
        if not DianValidationRules.validate_tax_type_code(v):
            raise ValueError('Tipo de impuesto no válido')
        return v

class TaxSubtotal(BaseModel):
    taxable_amount: Decimal
    tax_amount: Decimal
    percent: Optional[Decimal] = None
    base_unit_measure: Optional[Decimal] = None
    tax_category: TaxCategory
    tax_evidence_indicator: Optional[bool] = None
    transaction_currency_tax_amount: Optional[Decimal] = None

class TaxTotal(BaseModel):
    tax_amount: Decimal = Field(..., ge=0)
    tax_evidence_indicator: Optional[bool] = None
    rounding_amount: Optional[Decimal] = None
    tax_subtotal: List[TaxSubtotal] = Field(..., min_items=1)
    currency_id: str = Field("COP", description="Moneda del impuesto")

class WithholdingTaxSubtotal(BaseModel):
    taxable_amount: Decimal
    tax_amount: Decimal
    tax_category: TaxCategory
    percent: Optional[Decimal] = None

class WithholdingTaxTotal(BaseModel):
    tax_amount: Decimal = Field(..., ge=0)
    tax_subtotal: List[WithholdingTaxSubtotal] = Field(..., min_items=1)
    currency_id: str = Field("COP", description="Moneda de la retención")