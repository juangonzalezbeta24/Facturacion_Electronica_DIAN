from .base import BaseModel, Field, UnitCode
from typing import List, Optional
from decimal import Decimal
from .tax import TaxTotal, WithholdingTaxTotal
from .allowance_charge import AllowanceCharge
from .validation_rules import DianValidationRules

class AdditionalItemProperty(BaseModel):
    name: str
    value: str

class CommodityClassification(BaseModel):
    item_classification_code: str
    nature_code: Optional[str] = None

class Item(BaseModel):
    description: str = Field(..., description="Descripción del ítem")
    name: Optional[str] = None
    sellers_item_identification: Optional[str] = None
    standard_item_identification: Optional[str] = None
    additional_item_property: Optional[List[AdditionalItemProperty]] = None
    commodity_classification: Optional[List[CommodityClassification]] = None
    buyers_item_identification: Optional[str] = None
    manufacturers_item_identification: Optional[str] = None
    brand_name: Optional[str] = None
    model_name: Optional[str] = None

class Price(BaseModel):
    price_amount: Decimal = Field(..., ge=0)
    base_quantity: Optional[Decimal] = None
    allowance_charge: Optional[List[AllowanceCharge]] = None
    price_type_code: Optional[str] = None
    orderable_unit_factor_rate: Optional[Decimal] = None
    currency_id: Optional[str] = "COP"

class InvoiceLine(BaseModel):
    id: str = Field(..., description="Número consecutivo de la línea")
    invoiced_quantity: Decimal = Field(..., gt=0)
    line_extension_amount: Decimal = Field(..., ge=0)
    free_of_charge_indicator: Optional[bool] = None
    item: Item
    price: Price
    allowance_charge: Optional[List[AllowanceCharge]] = None
    tax_total: Optional[List[TaxTotal]] = None
    withholding_tax_total: Optional[List[WithholdingTaxTotal]] = None
    quantity_unit_code: UnitCode = Field(..., description="Código unidad de medida")
    notes: Optional[List[str]] = None
    accounting_cost: Optional[str] = None
    payment_purpose_code: Optional[str] = None
    
    @validator('quantity_unit_code')
    def validate_unit_code(cls, v):
        if not DianValidationRules.validate_quantity_unit_code(v):
            raise ValueError('Código de unidad de medida no válido')
        return v