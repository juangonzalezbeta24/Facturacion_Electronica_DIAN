from .base import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from enum import Enum

class Certificate(BaseModel):
    certificate_data: str = Field(..., description="Certificado en base64")
    password: str = Field(..., description="Contraseña del certificado .p12")
    private_key: Optional[str] = None

class Signer(BaseModel):
    name: str = Field(..., description="Nombre del firmante")
    identification: str = Field(..., description="Identificación del firmante")
    role: str = Field("supplier", description="Rol del firmante")

class SignaturePolicy(BaseModel):
    policy_identifier: str = Field(
        "https://facturaelectronica.dian.gov.co/politicadefirma/v2/politicadefirmav2.pdf",
        description="URL de la política de firma"
    )
    policy_hash: str = Field(
        "Ohixl6upD6av8N7pEvDABhEL6hM=",
        description="Hash de la política de firma"
    )
    policy_hash_algorithm: DigestMethod = Field(
        DigestMethod.SHA256,
        description="Algoritmo del hash de política"
    )

class CertDigest(BaseModel):
    digest_method: DigestMethod = Field(..., description="Algoritmo de digest")
    digest_value: str = Field(..., description="Valor del digest en base64")

class SigningCertificate(BaseModel):
    cert_digest: CertDigest = Field(..., description="Digest del certificado")

class SignedSignatureProperties(BaseModel):
    signing_time: datetime = Field(..., description="Fecha y hora de firma")
    signing_certificate: SigningCertificate = Field(..., description="Certificado firmante")
    signature_policy_identifier: SignaturePolicy = Field(..., description="Política de firma")
    signer_role: List[str] = Field(..., description="Roles del firmante")

class SignedProperties(BaseModel):
    id: str = Field("SignedProperties", description="ID de propiedades firmadas")
    signed_signature_properties: SignedSignatureProperties = Field(..., description="Propiedades de firma")

class Transform(BaseModel):
    algorithm: str = Field(..., description="Algoritmo de transformación")

class Transforms(BaseModel):
    transforms: List[Transform] = Field(..., description="Lista de transformaciones")

class Reference(BaseModel):
    uri: str = Field(..., description="URI de referencia")
    transforms: Optional[Transforms] = None
    digest_method: DigestMethod = Field(..., description="Método de digest")
    digest_value: str = Field(..., description="Valor del digest en base64")

class SignedInfo(BaseModel):
    canonicalization_method: CanonicalizationMethod = Field(
        CanonicalizationMethod.C14N,
        description="Método de canonicalización"
    )
    signature_method: SignatureMethod = Field(
        SignatureMethod.RSA_SHA256,
        description="Método de firma"
    )
    references: List[Reference] = Field(..., description="Referencias firmadas")

class X509Data(BaseModel):
    x509_certificate: str = Field(..., description="Certificado X509 en base64")

class KeyInfo(BaseModel):
    x509_data: X509Data = Field(..., description="Datos X509")

class QualifyingProperties(BaseModel):
    target: str = Field("#Signature", description="Objetivo de las propiedades")
    signed_properties: SignedProperties = Field(..., description="Propiedades firmadas")

class SignatureObject(BaseModel):
    qualifying_properties: QualifyingProperties = Field(..., description="Propiedades calificadas")

class DigitalSignature(BaseModel):
    id: str = Field("Signature", description="ID de la firma")
    signed_info: SignedInfo = Field(..., description="Información firmada")
    signature_value: str = Field(..., description="Valor de la firma en base64")
    key_info: KeyInfo = Field(..., description="Información de clave")
    signature_object: SignatureObject = Field(..., description="Objeto de firma")