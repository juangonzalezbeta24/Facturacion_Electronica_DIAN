from .base import BaseModel, Field, PaymentMeansCode
from typing import List, Optional
from datetime import date
from decimal import Decimal
from .validation_rules import DianValidationRules

class FinancialInstitution(BaseModel):
    id: Optional[str] = None
    name: Optional[str] = None

class FinancialAccount(BaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    currency_code: Optional[str] = None
    financial_institution_branch: Optional[FinancialInstitution] = None
    payment_note: Optional[str] = None

class PaymentMeans(BaseModel):
    id: Optional[str] = None
    payment_means_code: PaymentMeansCode
    payment_due_date: Optional[date] = None
    payment_id: Optional[str] = None
    payee_financial_account: Optional[FinancialAccount] = None
    payer_financial_account: Optional[FinancialAccount] = None
    instruction_id: Optional[str] = None
    instruction_note: Optional[str] = None
    
    @validator('payment_means_code')
    def validate_payment_means(cls, v):
        if not DianValidationRules.validate_payment_means(v):
            raise ValueError('Medio de pago no válido')
        return v

class PaymentTerms(BaseModel):
    id: Optional[str] = None
    payment_due_date: Optional[date] = None
    amount: Optional[Decimal] = None
    settlement_discount_percent: Optional[Decimal] = None
    penalty_amount: Optional[Decimal] = None
    penalty_percent: Optional[Decimal] = None
    note: Optional[str] = None
    settlement_period: Optional[dict] = None

class ExchangeRate(BaseModel):
    source_currency_code: str
    target_currency_code: str
    calculation_rate: Decimal
    date: date
    market_id: Optional[str] = None