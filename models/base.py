from pydantic import BaseModel, Field, validator
from typing import List, Optional, Union
from datetime import datetime, date
from decimal import Decimal
from enum import Enum

class DocumentTypeCode(str, Enum):
    FACTURA_ELECTRONICA_VENTA = "01"
    FACTURA_ELECTRONICA_EXPORTACION = "02"
    FACTURA_ELECTRONICA_CONTINGENCIA = "03"
    NOTA_CREDITO = "04"
    NOTA_DEBITO = "05"

class CurrencyCode(str, Enum):
    COP = "COP"
    USD = "USD"
    EUR = "EUR"

class TaxTypeCode(str, Enum):
    IVA = "01"
    IMPOCONSUMO = "02"
    ICA = "03"
    IVA_RETE = "04"
    ICA_RETE = "05"
    RETE_FUENTE = "06"

class CountryCode(str, Enum):
    COLOMBIA = "CO"

class ResponsibilityCode(str, Enum):
    R_48 = "O-48"
    R_12 = "O-12"
    R_22 = "O-22"
    R_47 = "O-47"
    R_99 = "O-99"
    R_00 = "O-00"

class PaymentMeansCode(str, Enum):
    EFECTIVO = "10"
    CHEQUE = "20"
    TRANSFERENCIA = "27"
    TARJETA_CREDITO = "48"
    TARJETA_DEBITO = "49"
    CONSIGNACION = "1"

class AllowanceChargeReasonCode(str, Enum):
    DESCUENTO_COMERCIAL = "2"
    OTROS_DESCUENTOS = "4"
    CARGO = "Z"

class SignatureMethod(str, Enum):
    RSA_SHA256 = "http://www.w3.org/2001/04/xmldsig-more#rsa-sha256"
    RSA_SHA384 = "http://www.w3.org/2001/04/xmldsig-more#rsa-sha384"

class DigestMethod(str, Enum):
    SHA1 = "http://www.w3.org/2000/09/xmldsig#sha1"
    SHA256 = "http://www.w3.org/2001/04/xmlenc#sha256"
    SHA512 = "http://www.w3.org/2001/04/xmlenc#sha512"

class CanonicalizationMethod(str, Enum):
    C14N = "http://www.w3.org/TR/2001/REC-xml-c14n-20010315"
    C14N11 = "http://www.w3.org/2006/12/xml-c14n11"

class UnitCode(str, Enum):
    UNIDAD = "C62"
    KILOGRAMO = "KGM"
    LITRO = "LTR"
    METRO = "MTR"
    HORA = "H87"

class TaxLevelCode(str, Enum):
    RESPONSABLE_IVA = "O-13"
    NO_RESPONSABLE = "O-15"
    GRAN_CONTRIBUYENTE = "O-14"
    AUTORRETENEDOR = "O-23"