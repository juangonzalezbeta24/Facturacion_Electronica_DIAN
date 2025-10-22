from .base import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from decimal import Decimal
from .cufe import CUFEResult
from .signature import DigitalSignature

class SoftwareProvider(BaseModel):
    provider_id: str = Field(..., description="NIT del proveedor del software")
    software_id: str = Field(..., description="Identificador del software")
    software_name: Optional[str] = None
    software_version: Optional[str] = None

class SoftwareSecurityCode(BaseModel):
    code: str = Field(..., description="PIN del software")

class AuthorizationProvider(BaseModel):
    provider_id: str = Field(..., description="NIT del proveedor de autorización")

class DianExtensionContent(BaseModel):
    invoice_control: Optional[dict] = None
    invoice_source: Optional[dict] = None
    software_provider: SoftwareProvider
    software_security_code: SoftwareSecurityCode
    authorization_provider: AuthorizationProvider
    cufe: CUFEResult
    digital_signature: Optional[DigitalSignature] = None
    invoice_authorization: Optional[dict] = None
    authorization_period: Optional[dict] = None

class DianExtensions(BaseModel):
    dian_extension: DianExtensionContent