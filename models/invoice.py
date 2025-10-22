from .base import BaseModel, Field, DocumentTypeCode, CurrencyCode, validator
from typing import List, Optional
from datetime import datetime, date
from decimal import Decimal

from .envelope import UBLExtensions, UBLVersion
from .document_references import BillingReference, DespatchDocumentReference, ReceiptDocumentReference, AdditionalDocumentReference
from .parties import SupplierParty, CustomerParty
from .delivery import Delivery
from .payment import PaymentMeans, PaymentTerms, ExchangeRate
from .tax import TaxTotal, WithholdingTaxTotal
from .legal_monetary import LegalMonetaryTotal
from .items import InvoiceLine
from .allowance_charge import AllowanceCharge
from .dian_extensions import DianExtensions
from .signature import DigitalSignature
from .dian_mandatory import DianMandatoryFields
from .validation_rules import DianValidationRules

class Invoice(BaseModel):
    ubl_extensions: UBLExtensions
    ubl_version_id: str = Field("2.1", description="Versión UBL")
    customization_id: str = Field("10", description="Personalización DIAN")
    profile_id: str = Field("DIAN 2.1", description="Perfil DIAN")
    profile_execution_id: str = Field("1", description="Ejecución del perfil")
    id: str = Field(..., description="Número de factura")
    uuid: str = Field(..., description="CUFE de la factura")
    issue_date: date = Field(..., description="Fecha de emisión")
    issue_time: datetime = Field(..., description="Hora de emisión")
    due_date: Optional[date] = None
    invoice_type_code: DocumentTypeCode
    notes: Optional[List[str]] = None
    document_currency_code: CurrencyCode = CurrencyCode.COP
    line_count_numeric: int = Field(..., ge=1)
    order_reference: Optional[str] = None
    billing_reference: Optional[List[BillingReference]] = None
    despatch_document_reference: Optional[List[DespatchDocumentReference]] = None
    receipt_document_reference: Optional[List[ReceiptDocumentReference]] = None
    additional_document_reference: Optional[List[AdditionalDocumentReference]] = None
    accounting_supplier_party: SupplierParty
    accounting_customer_party: CustomerParty
    delivery: Optional[Delivery] = None
    payment_means: Optional[List[PaymentMeans]] = None
    payment_terms: Optional[List[PaymentTerms]] = None
    exchange_rate: Optional[ExchangeRate] = None
    allowance_charge: Optional[List[AllowanceCharge]] = None
    tax_total: Optional[List[TaxTotal]] = None
    withholding_tax_total: Optional[List[WithholdingTaxTotal]] = None
    invoice_lines: List[InvoiceLine] = Field(..., min_items=1)
    legal_monetary_total: LegalMonetaryTotal
    dian_mandatory: DianMandatoryFields

    @validator('accounting_supplier_party')
    def validate_supplier_nit(cls, v):
        if not DianValidationRules.validate_nit(v.party_identification.id):
            raise ValueError('NIT del emisor no tiene formato válido')
        return v

    @validator('accounting_customer_party')
    def validate_customer_nit(cls, v):
        if not DianValidationRules.validate_nit(v.party_identification.id):
            raise ValueError('NIT del cliente no tiene formato válido')
        return v

    @validator('invoice_lines')
    def validate_lines_units(cls, v):
        for line in v:
            if not DianValidationRules.validate_quantity_unit_code(line.quantity_unit_code):
                raise ValueError(f'Código de unidad inválido en línea {line.id}')
        return v

    @validator('payment_means')
    def validate_payment_means(cls, v):
        if v:
            for payment in v:
                if not DianValidationRules.validate_payment_means(payment.payment_means_code):
                    raise ValueError('Medio de pago no válido')
        return v

    @validator('tax_total')
    def validate_tax_totals(cls, v, values):
        if v:
            total_tax = sum(tax.tax_amount for tax in v)
        return v

    @validator('line_count_numeric')
    def validate_line_count(cls, v, values):
        if 'invoice_lines' in values and len(values['invoice_lines']) != v:
            raise ValueError('line_count_numeric debe coincidir con el número de líneas')
        return v

    @validator('invoice_lines')
    def validate_lines_unique_ids(cls, v):
        ids = [line.id for line in v]
        if len(ids) != len(set(ids)):
            raise ValueError('Los IDs de las líneas deben ser únicos')
        return v

class CreditNote(Invoice):
    billing_reference: List[BillingReference] = Field(..., min_items=1)
    reason_code: str
    reason: str

class DebitNote(Invoice):
    billing_reference: List[BillingReference] = Field(..., min_items=1)
    reason_code: str
    reason: str