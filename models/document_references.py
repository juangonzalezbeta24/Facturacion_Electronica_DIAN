from .base import BaseModel, Field
from typing import List, Optional
from datetime import date

class DocumentReference(BaseModel):
    id: str = Field(..., description="Número de documento referenciado")
    issue_date: date = Field(..., description="Fecha del documento referenciado")
    document_type_code: Optional[str] = None
    document_type: Optional[str] = None
    document_version: Optional[str] = None
    attachment: Optional[str] = None

class BillingReference(BaseModel):
    invoice_document_reference: Optional[DocumentReference] = None
    debit_note_document_reference: Optional[DocumentReference] = None
    credit_note_document_reference: Optional[DocumentReference] = None
    additional_document_reference: Optional[DocumentReference] = None

class DespatchDocumentReference(BaseModel):
    id: str
    issue_date: date
    document_type: Optional[str] = "DespatchAdvice"

class ReceiptDocumentReference(BaseModel):
    id: str
    issue_date: date
    document_type: Optional[str] = "ReceiptAdvice"

class AdditionalDocumentReference(BaseModel):
    id: str
    issue_date: Optional[date] = None
    document_type: Optional[str] = None
    attachment: Optional[str] = None
    document_description: Optional[str] = None