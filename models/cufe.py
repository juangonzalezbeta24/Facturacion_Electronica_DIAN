from .base import BaseModel, Field, validator
from typing import Optional
from decimal import Decimal
from datetime import datetime
import hashlib
import base64

class CUFEData(BaseModel):
    invoice_id: str
    issue_date: str
    issue_time: str
    invoice_type_code: str
    document_currency_code: str
    total_iva: Decimal
    total_inc: Decimal
    total_ica: Decimal
    total_ipc: Decimal
    total_other_taxes: Decimal
    total_withholding_taxes: Decimal
    legal_monetary_total: Decimal
    supplier_party_identification: str
    customer_party_identification: str
    software_security_code: str
    payment_mean_code: str = "1"
    
    @validator('issue_date')
    def validate_date_format(cls, v):
        try:
            datetime.strptime(v, '%Y-%m-%d')
        except ValueError:
            raise ValueError('Formato de fecha debe ser YYYY-MM-DD')
        return v
    
    @validator('issue_time')
    def validate_time_format(cls, v):
        try:
            datetime.strptime(v, '%H:%M:%S')
        except ValueError:
            raise ValueError('Formato de hora debe ser HH:MM:SS')
        return v

class CUFEResult(BaseModel):
    cufe: str
    calculation_data: str
    algorithm: str = "SHA384"
    version: str = "2.0"