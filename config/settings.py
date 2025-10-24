import os
from typing import Optional

class Settings:
    """Configuración de la aplicación"""
    
    # API
    API_TITLE: str = "Sistema Facturación Electrónica DIAN"
    API_VERSION: str = "1.0.0"
    API_DESCRIPTION: str = "API para generación de facturas electrónicas DIAN"
    
    # DIAN
    DIAN_ENVIRONMENT: str = os.getenv("DIAN_ENVIRONMENT", "pilot")  # pilot o production
    DIAN_TEST_SETID: str = os.getenv("DIAN_TEST_SETID", "SET_PRUEBAS")
    
    # Certificados
    CERTIFICATE_PATH: Optional[str] = os.getenv("CERTIFICATE_PATH")
    CERTIFICATE_PASSWORD: Optional[str] = os.getenv("CERTIFICATE_PASSWORD")
    
    # Software DIAN
    SOFTWARE_ID: str = os.getenv("SOFTWARE_ID", "SOFTWARE_001")
    SOFTWARE_PIN: str = os.getenv("SOFTWARE_PIN", "1234567890")
    SOFTWARE_PROVIDER_NIT: str = os.getenv("SOFTWARE_PROVIDER_NIT", "9001234567")
    
    # URLs DIAN
    DIAN_PILOT_URL: str = "https://catalogo-vpfe.dian.gov.co/Document/ReceiveAsync"
    DIAN_PRODUCTION_URL: str = "https://facturaelectronica.dian.gov.co/habilitacion/B2BIntegrationRest/FacturaElectronica"
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "dian_invoice.log")
    
    # Seguridad
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-here")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    @property
    def dian_url(self) -> str:
        """Retorna la URL correcta según el ambiente"""
        return self.DIAN_PILOT_URL if self.DIAN_ENVIRONMENT == "pilot" else self.DIAN_PRODUCTION_URL

settings = Settings()