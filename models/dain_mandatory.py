from .base import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from decimal import Decimal

class DianMandatoryFields(BaseModel):
    profile_execution_id: str = Field("1", description="Siempre debe ser '1'")
    uuid: str = Field(..., description="CUFE generado por la DIAN")
    tax_point_date: Optional[str] = None
    accounting_cost: Optional[str] = None
    buyer_reference: Optional[str] = None
    customer_additional_account_id: Optional[str] = None
    supplier_additional_account_id: Optional[str] = None
    payment_id: Optional[str] = None
    payment_means_code: str = Field(..., description="Código forma de pago DIAN")
    tax_evidence_indicator: Optional[bool] = None
    tax_amount_currency: str = Field("COP", description="Moneda del impuesto")
    line_quantity_unit_code: str = Field(..., description="Código unidad de medida")
    standard_item_identification: Optional[str] = None
    commodity_classification: Optional[str] = None
    country_code: str = Field("CO", description="Código país Colombia")
    invoice_authorization: Optional[str] = None
    authorization_period: Optional[dict] = None
    process_control_code: Optional[str] = None