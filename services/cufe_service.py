import hashlib
import base64
from decimal import Decimal
from typing import Dict, Any
from models.cufe import CUFEData, CUFEResult

class CUFEService:
    """
    Servicio para calcular el CUFE/CUDE según Resolución 020 de 2022 DIAN
    """
    
    @staticmethod
    def calculate_cufe(data: CUFEData) -> CUFEResult:
        """
        Calcula el CUFE (Código Único de Factura Electrónica)
        """
        # Construir la cadena para el hash según formato DIAN
        data_string = CUFEService._build_data_string(data)
        
        # Aplicar SHA-384
        hash_bytes = CUFEService._calculate_sha384(data_string)
        
        # Codificar en Base64
        cufe = base64.b64encode(hash_bytes).decode('utf-8')
        
        return CUFEResult(
            cufe=cufe,
            calculation_data=data_string
        )
    
    @staticmethod
    def _build_data_string(data: CUFEData) -> str:
        """
        Construye la cadena en el formato específico de la DIAN
        El orden y formato son CRÍTICOS
        """
        components = [
            # 1. Identificación del documento
            data.invoice_id,
            data.issue_date,
            data.issue_time,
            
            # 2. Información del documento
            data.invoice_type_code,
            data.document_currency_code,
            
            # 3. Totales de impuestos (formateados sin decimales)
            CUFEService._format_amount(data.total_iva),
            CUFEService._format_amount(data.total_inc),
            CUFEService._format_amount(data.total_ica),
            CUFEService._format_amount(data.total_ipc),
            CUFEService._format_amount(data.total_other_taxes),
            CUFEService._format_amount(data.total_withholding_taxes),
            
            # 4. Total del documento
            CUFEService._format_amount(data.legal_monetary_total),
            
            # 5. Identificación de las partes
            data.supplier_party_identification,
            data.customer_party_identification,
            
            # 6. Código de seguridad del software
            data.software_security_code,
            
            # 7. Código de forma de pago
            data.payment_mean_code or "1"
        ]
        
        # Unir con pipe y asegurar encoding UTF-8
        data_string = "|".join(components)
        return data_string
    
    @staticmethod
    def _calculate_sha384(data: str) -> bytes:
        """Calcula hash SHA-384"""
        return hashlib.sha384(data.encode('utf-8')).digest()
    
    @staticmethod
    def _format_amount(amount: Decimal) -> str:
        """Formatea montos sin decimales y rellena con ceros"""
        # Convertir a entero (eliminar decimales)
        int_amount = int(amount * 100)  # Mantener 2 decimales como enteros
        return str(int_amount).zfill(18)  # Rellenar con ceros a 18 dígitos