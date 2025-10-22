from .base import BaseModel, Field, validator
from typing import List, Optional
from .base import CountryCode, ResponsibilityCode, TaxLevelCode
from .validation_rules import DianValidationRules

class Address(BaseModel):
    id: Optional[str] = None
    department: str = Field(..., description="Departamento")
    department_code: str = Field(..., description="Código DIAN del departamento")
    city: str = Field(..., description="Municipio o ciudad")
    city_code: str = Field(..., description="Código DIAN del municipio")
    address_line: str = Field(..., description="Dirección completa")
    postal_zone: str = Field(..., description="Código postal")
    country: CountryCode = Field(CountryCode.COLOMBIA, description="País")
    address_type_code: str = Field("01", description="Tipo de dirección: 01=Fiscal, 02=Comercial")
    building_number: Optional[str] = None
    city_subdivision_name: Optional[str] = None
    
    @validator('department_code')
    def validate_department_code(cls, v):
        if not DianValidationRules.validate_department_code(v):
            raise ValueError('Código de departamento no válido')
        return v
    
    @validator('city_code')
    def validate_city_code(cls, v):
        if not DianValidationRules.validate_city_code(v):
            raise ValueError('Código de ciudad no válido')
        return v

class PartyIdentification(BaseModel):
    id: str = Field(..., description="NIT o identificación")
    scheme_id: Optional[str] = None
    scheme_name: Optional[str] = None
    scheme_agency_id: str = Field("195", description="Agencia DIAN")
    scheme_agency_name: str = Field("CO-DIAN", description="Nombre agencia DIAN")
    
    @validator('id')
    def validate_nit_format(cls, v):
        if not DianValidationRules.validate_nit(v):
            raise ValueError('Formato de NIT no válido. Debe ser: 123456789-0')
        return v

class TaxScheme(BaseModel):
    id: str = Field(..., description="Código del impuesto")
    name: str = Field(..., description="Nombre del impuesto")
    tax_type_code: str = Field(..., description="Tipo de impuesto DIAN")
    
    @validator('tax_type_code')
    def validate_tax_type(cls, v):
        if not DianValidationRules.validate_tax_type_code(v):
            raise ValueError('Tipo de impuesto no válido')
        return v

class PartyTaxScheme(BaseModel):
    tax_level_code: TaxLevelCode = Field(..., description="Código de responsabilidad fiscal")
    tax_scheme: TaxScheme
    registration_name: str = Field(..., description="Razón social exacta como está en la DIAN")

class PartyLegalEntity(BaseModel):
    registration_name: str = Field(..., description="Razón social")
    company_id: str = Field(..., description="NIT")
    corporate_registration_scheme: Optional[str] = None
    registration_address: Address
    company_language: Optional[str] = Field("es", description="Idioma de la empresa")
    incorporation_date: Optional[str] = None

class Contact(BaseModel):
    telephone: Optional[str] = None
    electronic_mail: Optional[str] = None
    name: Optional[str] = None
    telefax: Optional[str] = None
    note: Optional[str] = None
    id: Optional[str] = None

class Person(BaseModel):
    first_name: str
    family_name: str
    middle_name: Optional[str] = None
    identification_document: Optional[str] = None

class AccountingParty(BaseModel):
    party_identification: PartyIdentification
    party_name: str = Field(..., description="Nombre comercial")
    physical_location: Address
    party_tax_scheme: PartyTaxScheme
    party_legal_entity: PartyLegalEntity
    contact: Optional[Contact] = None
    person: Optional[Person] = None
    industry_classefication_code: Optional[str] = None

class SupplierParty(AccountingParty):
    additional_account_id: Optional[str] = None

class CustomerParty(AccountingParty):
    additional_account_id: Optional[str] = None