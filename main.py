from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, Request, UploadFile, File, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
import logging
from datetime import datetime
import uuid
import base64
import os
import json
import time
from contextlib import asynccontextmanager
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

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

# Importar la configuración
from config.settings import settings

# === CONFIGURACIÓN RATE LIMITING ===
limiter = Limiter(key_func=get_remote_address, default_limits=[f"{settings.RATE_LIMIT_PER_MINUTE}/minute"])

# === MANEJO DEL CICLO DE VIDA ===
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info(f"🚀 Iniciando {settings.API_TITLE} v{settings.API_VERSION}")
    logger.info(f"📊 Entorno: {settings.ENVIRONMENT}")
    logger.info(f"🔐 DIAN Environment: {settings.DIAN_ENVIRONMENT}")
    
    # Validaciones de startup
    await validate_startup_requirements()
    
    yield
    
    # Shutdown
    logger.info("🛑 Apagando aplicación...")

# === CONFIGURACIÓN FASTAPI ===
app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    description=settings.API_DESCRIPTION,
    docs_url="/docs" if not settings.is_production else None,
    redoc_url="/redoc" if not settings.is_production else None,
    lifespan=lifespan
)

# === MIDDLEWARES DE SEGURIDAD ===
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)

app.add_middleware(
    TrustedHostMiddleware, 
    allowed_hosts=["*"] if settings.is_development else ["tu-dominio.com", "api.tu-dominio.com"]
)

# Redirección HTTPS (solo en producción)
if settings.is_production:
    app.add_middleware(HTTPSRedirectMiddleware)

# Compresión GZIP
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# === MIDDLEWARES PERSONALIZADOS ===
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    
    # Log requests lentas
    if process_time > 5.0:
        logger.warning(f"Request lenta: {request.url} - {process_time:.2f}s")
    
    return response

@app.middleware("http")
async def global_error_handler(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as exc:
        logger.error(f"Error no manejado en {request.url}: {str(exc)}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Error interno del servidor",
                "error_id": str(uuid.uuid4())
            }
        )

# === INSTANCIAR SERVICIOS ===
invoice_service = InvoiceService()
cufe_service = CUFEService()
xml_builder = XMLBuilder()
dian_client = DIANClient()
validators = DIANValidators()

# === MODELOS DE DATOS ===
class InvoiceRequest(BaseModel):
    invoice_number: str
    issue_date: str
    issue_time: str
    invoice_type: str
    currency: str = "COP"
    supplier: Dict[str, Any]
    customer: Dict[str, Any]
    items: List[Dict[str, Any]]
    taxes: List[Dict[str, Any]] = []
    withholdings: List[Dict[str, Any]] = []
    allowances: List[Dict[str, Any]] = []
    charges: List[Dict[str, Any]] = []
    payment_means: List[Dict[str, Any]] = []
    payment_terms: Optional[Dict[str, Any]] = None
    delivery: Optional[Dict[str, Any]] = None
    notes: List[str] = []
    software_security_code: str = settings.SOFTWARE_PIN
    certificate_data: Optional[str] = None
    certificate_password: Optional[str] = None
    certificate_file_path: Optional[str] = None
    certificate_file: Optional[bytes] = None
    certificate_filename: Optional[str] = None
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

class HealthResponse(BaseModel):
    status: str
    timestamp: str
    service: str
    version: str
    environment: str
    components: Dict[str, str]

# === DEPENDENCIAS DE SEGURIDAD ===
async def verify_api_key(request: Request):
    """Dependency para verificar API Key en headers"""
    if settings.is_development:
        return True
    
    api_key = request.headers.get("X-API-Key")
    if not api_key or api_key != os.getenv("API_KEY"):
        raise HTTPException(
            status_code=401,
            detail="API Key inválida o faltante"
        )
    return True

async def validate_user_agent(request: Request):
    """Validar User-Agent"""
    user_agent = request.headers.get("User-Agent", "")
    if not user_agent:
        logger.warning(f"Request sin User-Agent desde {request.client.host}")
    return True

# === MANEJADORES DE ERRORES GLOBALES ===
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.warning(f"HTTPException {exc.status_code} en {request.url}: {exc.detail}")
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "error_id": str(uuid.uuid4()),
            "timestamp": datetime.now().isoformat()
        }
    )

@app.exception_handler(RateLimitExceeded)
async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    logger.warning(f"Rate limit excedido desde {request.client.host}")
    
    return JSONResponse(
        status_code=429,
        content={
            "detail": "Límite de tasa excedido",
            "retry_after": f"{settings.RATE_LIMIT_PER_MINUTE} solicitudes por minuto",
            "error_id": str(uuid.uuid4())
        }
    )

@app.exception_handler(500)
async def internal_server_error_handler(request: Request, exc: Exception):
    error_id = str(uuid.uuid4())
    logger.error(f"Error interno {error_id} en {request.url}: {str(exc)}", exc_info=True)
    
    detail = "Error interno del servidor" if settings.is_production else str(exc)
    
    return JSONResponse(
        status_code=500,
        content={
            "detail": detail,
            "error_id": error_id,
            "timestamp": datetime.now().isoformat()
        }
    )

# === ENDPOINTS DE INFORMACIÓN ===
@app.get("/")
async def root():
    return {
        "message": "Sistema de Facturación Electrónica DIAN",
        "version": settings.API_VERSION,
        "environment": settings.ENVIRONMENT,
        "endpoints": {
            "generar_factura": "POST /generar-factura/",
            "validar_datos": "POST /validar-datos/",
            "health": "GET /health",
            "config": "GET /config",
            "metrics": "GET /metrics"
        }
    }

@app.get("/config", response_model=Dict[str, Any])
async def get_config():
    if settings.is_production:
        return {"message": "Configuración no disponible en producción"}
    
    return {
        "environment": settings.ENVIRONMENT,
        "dian_environment": settings.DIAN_ENVIRONMENT,
        "software_id": settings.SOFTWARE_ID,
        "rate_limits": {
            "per_minute": settings.RATE_LIMIT_PER_MINUTE,
            "per_hour": settings.RATE_LIMIT_PER_HOUR,
            "per_day": settings.RATE_LIMIT_PER_DAY
        },
        "features": {
            "cache_enabled": settings.ENABLE_CACHE,
            "metrics_enabled": settings.ENABLE_METRICS,
            "email_enabled": settings.EMAIL_ENABLED,
            "backup_enabled": settings.BACKUP_ENABLED
        },
        "api_info": {
            "title": settings.API_TITLE,
            "version": settings.API_VERSION,
            "host": settings.HOST,
            "port": settings.PORT
        }
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    health_status = {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": settings.API_TITLE,
        "version": settings.API_VERSION,
        "environment": settings.ENVIRONMENT,
        "components": {
            "api": "healthy",
            "dian_environment": settings.DIAN_ENVIRONMENT,
            "certificate_configured": "yes" if settings.CERTIFICATE_PATH else "no",
            "software_registered": "yes" if settings.SOFTWARE_ID != "SOFTWARE_001" else "no",
            "rate_limiting": "enabled",
            "logging": settings.LOG_LEVEL
        }
    }
    
    if settings.is_production:
        if settings.CERTIFICATE_PATH and not os.path.exists(settings.CERTIFICATE_PATH):
            health_status["status"] = "degraded"
            health_status["components"]["certificate_configured"] = "error"
        
        if settings.SOFTWARE_ID == "SOFTWARE_001":
            health_status["status"] = "degraded" 
            health_status["components"]["software_registered"] = "not_configured"
    
    return health_status

@app.get("/metrics")
async def metrics():
    if not settings.ENABLE_METRICS:
        return {"message": "Métricas deshabilitadas"}
    
    return {
        "timestamp": datetime.now().isoformat(),
        "service": "dian-invoice-api",
        "version": settings.API_VERSION,
        "environment": settings.ENVIRONMENT,
        "metrics": {
            "rate_limit_per_minute": settings.RATE_LIMIT_PER_MINUTE,
            "dian_environment": settings.DIAN_ENVIRONMENT,
            "cache_enabled": settings.ENABLE_CACHE
        }
    }

@app.get("/dian/info")
async def dian_info():
    return {
        "environment": settings.DIAN_ENVIRONMENT,
        "url": settings.dian_url,
        "software_id": settings.SOFTWARE_ID,
        "software_provider": settings.SOFTWARE_PROVIDER_NIT,
        "retry_config": {
            "attempts": settings.DIAN_RETRY_ATTEMPTS,
            "delay_seconds": settings.DIAN_RETRY_DELAY,
            "timeout_seconds": settings.DIAN_TIMEOUT
        }
    }

@app.get("/system/status")
async def system_status():
    return {
        "api": {
            "status": "running",
            "version": settings.API_VERSION,
            "environment": settings.ENVIRONMENT
        },
        "dian": {
            "environment": settings.DIAN_ENVIRONMENT,
            "url": settings.dian_url,
            "software_id": settings.SOFTWARE_ID
        },
        "security": {
            "rate_limiting": f"{settings.RATE_LIMIT_PER_MINUTE}/minute",
            "cors_enabled": len(settings.CORS_ORIGINS) > 0
        },
        "features": {
            "cache": settings.ENABLE_CACHE,
            "metrics": settings.ENABLE_METRICS,
            "email": settings.EMAIL_ENABLED
        }
    }

# === ENDPOINTS DE SEGURIDAD ===
@app.get("/security/headers")
async def security_headers():
    return {
        "secure_headers_enabled": True,
        "cors": {
            "enabled": True,
            "allowed_origins": settings.CORS_ORIGINS
        },
        "rate_limiting": {
            "enabled": True,
            "limits": {
                "per_minute": settings.RATE_LIMIT_PER_MINUTE,
                "per_hour": settings.RATE_LIMIT_PER_HOUR
            }
        }
    }

@app.get("/errors/test")
async def test_error_handling():
    if settings.is_production:
        raise HTTPException(status_code=404, detail="Endpoint no encontrado")
    
    raise ValueError("Este es un error de prueba para validar el manejo de errores")

# === ENDPOINTS PRINCIPALES ===
@app.post("/generar-factura/", response_model=InvoiceResponse)
@limiter.limit(f"{settings.RATE_LIMIT_PER_MINUTE}/minute")
async def generar_factura(
    request: Request,
    invoice_request: InvoiceRequest,
    background_tasks: BackgroundTasks,
    enviar_dian: bool = True
):
    try:
        logger.info(f"Iniciando generación de factura: {invoice_request.invoice_number}")
        
        if settings.DIAN_ENVIRONMENT == "pilot":
            logger.warning("⚠️  Ejecutando en ambiente de PRUEBAS de la DIAN")
        
        certificate = load_certificate_from_request(invoice_request)
        logger.info("Certificado cargado exitosamente")
        
        invoice = await invoice_service.create_invoice_from_request(invoice_request.dict())
        logger.info(f"Factura {invoice.id} creada - CUFE: {invoice.uuid}")
        
        xml_content = xml_builder.build_complete_invoice(invoice)
        logger.info("XML generado exitosamente")
        
        signer = XAdESSigner(certificate)
        signed_xml = signer.sign_xml(xml_content)
        logger.info("XML firmado con XAdES exitosamente")
        
        is_valid = xml_builder.validate_against_xsd(signed_xml)
        if not is_valid:
            logger.warning("XML no pasa validación XSD, pero continuando...")
        
        dian_response = None
        if enviar_dian:
            try:
                dian_client.retry_attempts = settings.DIAN_RETRY_ATTEMPTS
                dian_client.retry_delay = settings.DIAN_RETRY_DELAY
                dian_client.timeout = settings.DIAN_TIMEOUT
                
                dian_response = dian_client.send_invoice(signed_xml)
                logger.info(f"Respuesta DIAN: {dian_response.get('message')}")
            except Exception as e:
                logger.error(f"Error enviando a DIAN: {str(e)}")
                if settings.is_production:
                    raise
        
        background_tasks.add_task(
            guardar_factura_en_db,
            invoice.id,
            invoice.uuid,
            signed_xml,
            dian_response
        )
        
        if settings.EMAIL_ENABLED and dian_response and dian_response.get('success'):
            background_tasks.add_task(
                enviar_notificacion_email,
                invoice.id,
                dian_response
            )
        
        return InvoiceResponse(
            success=True,
            invoice_id=invoice.id,
            cufe=invoice.uuid,
            xml_content=signed_xml if not enviar_dian else None,
            dian_response=dian_response,
            timestamp=datetime.now().isoformat(),
            message=f"Factura generada y {'enviada a DIAN' if enviar_dian else 'firmada'} exitosamente"
        )
        
    except ValueError as e:
        logger.error(f"Error de validación: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error generando factura: {str(e)}", exc_info=True)
        sanitized_message = sanitize_error_message(e)
        raise HTTPException(
            status_code=500, 
            detail=sanitized_message,
            headers={"X-Error-ID": str(uuid.uuid4())}
        )

@app.post("/validar-datos/")
async def validar_datos_factura(request: InvoiceRequest):
    try:
        validation_errors = []
        
        if not validators.validate_nit(request.supplier['nit']):
            validation_errors.append("NIT del emisor inválido")
        
        if not validators.validate_nit(request.customer['nit']):
            validation_errors.append("NIT del cliente inválido")
        
        for i, item in enumerate(request.items, 1):
            if not validators.validate_item_data(item):
                validation_errors.append(f"Item {i} tiene datos inválidos")
        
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

@app.post("/generar-factura-simple/")
async def generar_factura_simple(request: InvoiceRequest):
    try:
        certificate = load_certificate_from_request(request)
        
        invoice_service = InvoiceService()
        invoice = await invoice_service.create_invoice_from_request(request.dict())
        
        xml_builder = XMLBuilder()
        xml_content = xml_builder.build_complete_invoice(invoice)
        
        signer = XAdESSigner(certificate)
        signed_xml = signer.sign_xml(xml_content)
        
        return {
            "success": True,
            "invoice_id": invoice.id,
            "cufe": invoice.uuid,
            "xml_content": signed_xml,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error en factura simple: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/generar-factura-con-archivo/")
async def generar_factura_con_archivo(
    background_tasks: BackgroundTasks,
    invoice_number: str = Form(...),
    issue_date: str = Form(...),
    issue_time: str = Form(...),
    invoice_type: str = Form(...),
    supplier: str = Form(...),
    customer: str = Form(...),
    items: str = Form(...),
    software_security_code: str = Form(...),
    certificate_file: UploadFile = File(...),
    certificate_password: str = Form(...),
    enviar_dian: bool = Form(True)
):
    try:
        if not certificate_file.filename.endswith(('.p12', '.pfx')):
            raise HTTPException(status_code=400, detail="Solo se permiten archivos .p12 o .pfx")
        
        certificate_content = await certificate_file.read()
        
        request_data = {
            "invoice_number": invoice_number,
            "issue_date": issue_date,
            "issue_time": issue_time,
            "invoice_type": invoice_type,
            "supplier": json.loads(supplier),
            "customer": json.loads(customer),
            "items": json.loads(items),
            "software_security_code": software_security_code,
            "certificate_file": certificate_content,
            "certificate_password": certificate_password
        }
        
        request_obj = InvoiceRequest(**request_data)
        return await generar_factura(request_obj, background_tasks, enviar_dian)
        
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="JSON inválido en los datos")
    except Exception as e:
        logger.error(f"Error en endpoint con archivo: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/security/validate-certificate")
async def validate_certificate_endpoint(request: InvoiceRequest):
    try:
        certificate = load_certificate_from_request(request)
        
        is_valid = await validate_certificate_structure(certificate)
        
        return {
            "valid": is_valid,
            "message": "Certificado válido",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error validando certificado: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Certificado inválido: {str(e)}")

# === FUNCIONES AUXILIARES ===
def load_certificate_from_request(request: InvoiceRequest) -> Certificate:
    try:
        logger.info("Cargando certificado para firma...")
        
        if request.certificate_data and request.certificate_password:
            logger.info("Usando certificado desde certificate_data (Base64)")
            return Certificate(
                certificate_data=request.certificate_data,
                password=request.certificate_password
            )
        
        elif request.certificate_file_path and request.certificate_password:
            logger.info(f"Usando certificado desde archivo: {request.certificate_file_path}")
            if not os.path.exists(request.certificate_file_path):
                raise HTTPException(status_code=400, detail="Archivo de certificado no encontrado")
            
            with open(request.certificate_file_path, 'rb') as cert_file:
                certificate_data = base64.b64encode(cert_file.read()).decode('utf-8')
            
            return Certificate(
                certificate_data=certificate_data,
                password=request.certificate_password
            )
        
        elif settings.CERTIFICATE_PATH and settings.CERTIFICATE_PASSWORD:
            logger.info(f"Usando certificado desde configuración: {settings.CERTIFICATE_PATH}")
            if not os.path.exists(settings.CERTIFICATE_PATH):
                raise HTTPException(status_code=400, detail="Certificado por defecto no encontrado")
            
            with open(settings.CERTIFICATE_PATH, 'rb') as cert_file:
                certificate_data = base64.b64encode(cert_file.read()).decode('utf-8')
            
            return Certificate(
                certificate_data=certificate_data,
                password=settings.CERTIFICATE_PASSWORD
            )
        
        else:
            raise HTTPException(
                status_code=400, 
                detail="Se requiere certificado y contraseña para firmar la factura"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cargando certificado: {str(e)}")
        raise HTTPException(
            status_code=400, 
            detail=f"Error cargando certificado: {str(e)}"
        )

async def guardar_factura_en_db(invoice_id: str, cufe: str, xml_content: str, dian_response: Optional[Dict] = None):
    try:
        logger.info(f"Guardando factura {invoice_id} en base de datos")
        # Implementar lógica de base de datos aquí
        pass
    except Exception as e:
        logger.error(f"Error guardando en BD: {str(e)}")

async def enviar_notificacion_email(invoice_id: str, dian_response: Dict):
    if not settings.EMAIL_ENABLED:
        return
        
    try:
        logger.info(f"Enviando notificación email para factura {invoice_id}")
        # Implementar lógica de email
        pass
    except Exception as e:
        logger.error(f"Error enviando email: {str(e)}")

async def validate_startup_requirements():
    logger.info("🔍 Validando requisitos de inicio...")
    
    errors = []
    
    if settings.is_production:
        if not settings.CERTIFICATE_PATH or not os.path.exists(settings.CERTIFICATE_PATH):
            errors.append("❌ Certificado no encontrado en producción")
    
    if settings.SOFTWARE_ID == "SOFTWARE_001":
        logger.warning("⚠️  SOFTWARE_ID usando valor por defecto")
    
    if settings.SOFTWARE_PIN == "1234567890":
        logger.warning("⚠️  SOFTWARE_PIN usando valor por defecto")
    
    required_dirs = [settings.UPLOAD_DIR, os.path.dirname(settings.LOG_FILE)]
    for directory in required_dirs:
        os.makedirs(directory, exist_ok=True)
    
    if errors:
        for error in errors:
            logger.error(error)
        if settings.is_production:
            raise Exception("Errores críticos en startup")
    
    logger.info("✅ Validación de startup completada")

async def validate_certificate_structure(certificate: Certificate) -> bool:
    try:
        if not certificate.certificate_data:
            raise ValueError("Datos del certificado vacíos")
        
        if not certificate.password:
            raise ValueError("Contraseña del certificado vacía")
        
        signer = XAdESSigner(certificate)
        
        test_xml = '<?xml version="1.0"?><test/>'
        signed = signer.sign_xml(test_xml)
        
        return True
        
    except Exception as e:
        logger.error(f"Error en estructura del certificado: {str(e)}")
        return False

def sanitize_error_message(error: Exception) -> str:
    error_msg = str(error)
    
    if settings.is_production:
        error_msg = error_msg.replace(os.getcwd(), "[REDACTED]")
        sensitive_keywords = ["password", "secret", "key", "certificate"]
        for keyword in sensitive_keywords:
            if keyword in error_msg.lower():
                error_msg = "Error interno del servidor"
                break
    
    return error_msg

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.is_development,
        log_level=settings.LOG_LEVEL.lower()
    )