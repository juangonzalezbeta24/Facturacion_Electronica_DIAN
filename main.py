from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import Dict, Any, List
import logging
from datetime import datetime

# Importar todos tus modelos
from models.invoice import Invoice
from models.parties import SupplierParty, CustomerParty
from models.items import InvoiceLine, Item, Price
from models.tax import TaxTotal, TaxCategory, TaxSubtotal
from models.legal_monetary import LegalMonetaryTotal
from models.cufe import CUFEData, CUFEResult
from services.invoice_service import InvoiceService
from services.cufe_service import CUFEService
from services.xades_signer import XAdESSigner

app = FastAPI(title="Sistema Facturación Electrónica DIAN")
logger = logging.getLogger(__name__)

class InvoiceRequest(BaseModel):
    # Datos básicos
    invoice_number: str
    issue_date: str
    issue_time: str
    invoice_type: str
    
    # Emisor
    supplier: Dict[str, Any]
    
    # Cliente  
    customer: Dict[str, Any]
    
    # Líneas de factura
    items: List[Dict[str, Any]]
    
    # Impuestos
    taxes: List[Dict[str, Any]]
    
    # Pagos
    payment_means: List[Dict[str, Any]]
    
    # Configuración
    software_security_code: str
    certificate_data: str
    certificate_password: str

@app.post("/generar-factura/")
async def generar_factura(request: InvoiceRequest):
    try:
        # 1. Inicializar servicios
        invoice_service = InvoiceService()
        cufe_service = CUFEService()
        
        # 2. Construir objeto Invoice completo
        invoice_data = await invoice_service.build_invoice_data(request)
        
        # 3. Validar con modelos Pydantic
        invoice = Invoice(**invoice_data)
        
        # 4. Calcular CUFE
        cufe_data = CUFEData(
            invoice_id=invoice.id,
            issue_date=invoice.issue_date.strftime('%Y-%m-%d'),
            issue_time=invoice.issue_time.strftime('%H:%M:%S'),
            invoice_type_code=invoice.invoice_type_code,
            document_currency_code=invoice.document_currency_code,
            total_iva=invoice_service.calculate_total_tax(invoice, '01'),
            total_inc=invoice_service.calculate_total_tax(invoice, '02'),
            total_ica=invoice_service.calculate_total_tax(invoice, '03'),
            total_ipc=0,
            total_other_taxes=0,
            total_withholding_taxes=invoice_service.calculate_total_withholding(invoice),
            legal_monetary_total=invoice.legal_monetary_total.payable_amount,
            supplier_party_identification=invoice.accounting_supplier_party.party_identification.id,
            customer_party_identification=invoice.accounting_customer_party.party_identification.id,
            software_security_code=request.software_security_code
        )
        
        cufe_result = cufe_service.calculate_cufe(cufe_data)
        
        # 5. Actualizar invoice con CUFE
        invoice.uuid = cufe_result.cufe
        
        # 6. Generar XML
        xml_builder = XMLBuilder()
        xml_content = xml_builder.build_complete_invoice(invoice)
        
        # 7. Firmar XML
        certificate = Certificate(
            certificate_data=request.certificate_data,
            password=request.certificate_password
        )
        signer = XAdESSigner(certificate)
        signed_xml = signer.sign_xml(xml_content)
        
        # 8. Validar contra XSD DIAN
        is_valid = xml_builder.validate_against_xsd(signed_xml)
        
        if not is_valid:
            raise HTTPException(status_code=400, detail="XML no cumple con esquema DIAN")
        
        return {
            "status": "success",
            "invoice_id": invoice.id,
            "cufe": cufe_result.cufe,
            "xml": signed_xml,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error generando factura: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}
