from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
import logging
from datetime import datetime
import uuid

# Importar servicios y componentes
from services.invoice_service import InvoiceService
from services.cufe_service import CUFEService
from services.xades_signer import XAdESSigner
from services.dian_client import DIANClient
from builders.xml_builder import XMLBuilder
from models.invoice import Invoice
from models.signature import Certificate
from utils.logger import logger
from utils.validators import DIANValidators
from config.settings import settings

app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    description=settings.API_DESCRIPTION
)

# Instanciar servicios (pueden ser singletons)
invoice_service = InvoiceService()
cufe_service = CUFEService()
xml_builder = XMLBuilder()
dian_client = DIANClient()
validators = DIANValidators()

class InvoiceRequest(BaseModel):
    # Datos básicos
    invoice_number: str
    issue_date: str
    issue_time: str
    invoice_type: str
    currency: str = "COP"
    
    # Emisor
    supplier: Dict[str, Any]
    
    # Cliente  
    customer: Dict[str, Any]
    
    # Líneas de factura
    items: List[Dict[str, Any]]
    
    # Impuestos globales
    taxes: List[Dict[str, Any]] = []
    
    # Retenciones
    withholdings: List[Dict[str, Any]] = []
    
    # Descuentos y cargos
    allowances: List[Dict[str, Any]] = []
    charges: List[Dict[str, Any]] = []
    
    # Pagos
    payment_means: List[Dict[str, Any]] = []
    payment_terms: Optional[Dict[str, Any]] = None
    
    # Entrega
    delivery: Optional[Dict[str, Any]] = None
    
    # Notas
    notes: List[str] = []
    
    # Configuración DIAN
    software_security_code: str
    certificate_data: str
    certificate_password: str
    
    # Campos adicionales
    accounting_cost: Optional[str] = None
    buyer_reference: Optional[str] = None
    tax_point_date: Optional[str] = None

class InvoiceResponse(BaseModel):
    success: bool
    invoice_id: str
    cufe: str
    xml_content: Optional[str] = None
    dian_response: Optional[Dict[str, Any]] = None
    timestamp: str
    message: str

@app.post("/generar-factura/", response_model=InvoiceResponse)
async def generar_factura(
    request: InvoiceRequest,
    background_tasks: BackgroundTasks,
    enviar_dian: bool = True
):
    """
    Endpoint principal para generar factura electrónica DIAN
    """
    try:
        logger.info(f"Iniciando generación de factura: {request.invoice_number}")
        
        # === 1. CREAR OBJETO INVOICE CON CUFE ===
        invoice = await invoice_service.create_invoice_from_request(request.dict())
        
        logger.info(f"Factura {invoice.id} creada - CUFE: {invoice.uuid}")
        
        # === 2. GENERAR XML ===
        xml_content = xml_builder.build_complete_invoice(invoice)
        logger.info("XML generado exitosamente")
        
        # === 3. FIRMAR XML ===
        certificate = Certificate(
            certificate_data=request.certificate_data,
            password=request.certificate_password
        )
        
        signer = XAdESSigner(certificate)
        signed_xml = signer.sign_xml(xml_content)
        logger.info("XML firmado con XAdES")
        
        # === 4. VALIDAR CONTRA XSD (opcional pero recomendado) ===
        is_valid = xml_builder.validate_against_xsd(signed_xml)
        if not is_valid:
            logger.warning("XML no pasa validación XSD, pero continuando...")
        
        # === 5. ENVIAR A DIAN (opcional) ===
        dian_response = None
        if enviar_dian:
            try:
                dian_response = dian_client.send_invoice(signed_xml)
                logger.info(f"Respuesta DIAN: {dian_response.get('message')}")
            except Exception as e:
                logger.error(f"Error enviando a DIAN: {str(e)}")
                # No fallar la generación si hay error en envío
        
        # === 6. GUARDAR EN BASE DE DATOS (background task) ===
        background_tasks.add_task(
            guardar_factura_en_db,
            invoice.id,
            invoice.uuid,
            signed_xml,
            dian_response
        )
        
        return InvoiceResponse(
            success=True,
            invoice_id=invoice.id,
            cufe=invoice.uuid,
            xml_content=signed_xml if not enviar_dian else None,  # Solo retornar XML si no se envía a DIAN
            dian_response=dian_response,
            timestamp=datetime.now().isoformat(),
            message="Factura generada y firmada exitosamente"
        )
        
    except ValueError as e:
        logger.error(f"Error de validación: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error generando factura: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error interno: {str(e)}")

@app.post("/generar-factura-simple/")
async def generar_factura_simple(request: InvoiceRequest):
    """
    Versión simplificada que solo genera el XML sin enviar a DIAN
    """
    try:
        # === AQUÍ ES DONDE AGREGAS LAS LÍNEAS QUE MENCIONASTE ===
        invoice_service = InvoiceService()
        invoice = await invoice_service.create_invoice_from_request(request.dict())
        
        # Generar XML
        xml_builder = XMLBuilder()
        xml_content = xml_builder.build_complete_invoice(invoice)
        
        return {
            "success": True,
            "invoice_id": invoice.id,
            "cufe": invoice.uuid,
            "xml_content": xml_content,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error en factura simple: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/validar-datos/")
async def validar_datos_factura(request: InvoiceRequest):
    """
    Endpoint para validar datos antes de generar la factura
    """
    try:
        # Validar datos básicos
        validation_errors = []
        
        # Validar NITs
        if not validators.validate_nit(request.supplier['nit']):
            validation_errors.append("NIT del emisor inválido")
        
        if not validators.validate_nit(request.customer['nit']):
            validation_errors.append("NIT del cliente inválido")
        
        # Validar items
        for i, item in enumerate(request.items, 1):
            if not validators.validate_item_data(item):
                validation_errors.append(f"Item {i} tiene datos inválidos")
        
        # Validar formato de fechas
        try:
            datetime.strptime(request.issue_date, '%Y-%m-%d')
            datetime.strptime(request.issue_time, '%H:%M:%S')
        except ValueError:
            validation_errors.append("Formato de fecha u hora inválido")
        
        if validation_errors:
            return {
                "valid": False,
                "errors": validation_errors
            }
        
        # Probar creación de objeto (validación Pydantic)
        try:
            invoice_service = InvoiceService()
            invoice = await invoice_service.create_invoice_from_request(request.dict())
            
            return {
                "valid": True,
                "invoice_id": invoice.id,
                "cufe_preview": invoice.uuid,
                "message": "Datos válidos para generación de factura"
            }
            
        except Exception as e:
            return {
                "valid": False,
                "errors": [f"Error en validación de modelos: {str(e)}"]
            }
            
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/factura/{invoice_id}")
async def obtener_factura(invoice_id: str):
    """
    Obtener factura generada (deberías implementar base de datos)
    """
    # Aquí buscarías en tu base de datos
    return {
        "invoice_id": invoice_id,
        "status": "generada",
        "message": "Implementar lógica de base de datos"
    }

@app.get("/health")
async def health_check():
    """Health check del servicio"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "DIAN Invoice API",
        "version": settings.API_VERSION
    }

@app.get("/")
async def root():
    """Página de inicio"""
    return {
        "message": "Sistema de Facturación Electrónica DIAN",
        "version": settings.API_VERSION,
        "endpoints": {
            "generar_factura": "POST /generar-factura/",
            "validar_datos": "POST /validar-datos/",
            "health": "GET /health"
        }
    }

# Función de background task (debes implementar según tu base de datos)
async def guardar_factura_en_db(invoice_id: str, cufe: str, xml_content: str, dian_response: Optional[Dict] = None):
    """
    Guardar factura en base de datos (ejemplo)
    """
    try:
        # Aquí implementas tu lógica de base de datos
        logger.info(f"Guardando factura {invoice_id} en base de datos")
        
        # Ejemplo con SQLite, PostgreSQL, MongoDB, etc.
        # await database.save_invoice(...)
        
        pass
    except Exception as e:
        logger.error(f"Error guardando en BD: {str(e)}")

# Manejo de excepciones global
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Excepción no manejada: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Error interno del servidor"}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # Solo en desarrollo
        log_level="info"
    )