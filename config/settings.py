import os
from typing import List, Optional
from pydantic import BaseSettings
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

class Settings(BaseSettings):
    """
    Configuración completa para producción de Facturación DIAN
    """
    
    # === CONFIGURACIÓN DE LA API ===
    API_TITLE: str = "Sistema Facturación Electrónica DIAN"
    API_VERSION: str = "1.0.0"
    API_DESCRIPTION: str = "API para generación de facturas electrónicas DIAN"
    
    # === ENTORNO Y DEPLOYMENT ===
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")  # development, staging, production
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    
    # === CONFIGURACIÓN DIAN ===
    DIAN_ENVIRONMENT: str = os.getenv("DIAN_ENVIRONMENT", "pilot")  # pilot or production
    DIAN_TEST_SETID: str = os.getenv("DIAN_TEST_SETID", "SET_PRUEBAS")
    
    # === CERTIFICADOS Y SEGURIDAD DIAN ===
    CERTIFICATE_PATH: Optional[str] = os.getenv("CERTIFICATE_PATH")
    CERTIFICATE_PASSWORD: Optional[str] = os.getenv("CERTIFICATE_PASSWORD")
    CERTIFICATE_TYPE: str = os.getenv("CERTIFICATE_TYPE", "p12")  # p12, pem, crt
    
    # === SOFTWARE DIAN (OBLIGATORIO) ===
    SOFTWARE_ID: str = os.getenv("SOFTWARE_ID", "SOFTWARE_001")
    SOFTWARE_PIN: str = os.getenv("SOFTWARE_PIN", "1234567890")
    SOFTWARE_PROVIDER_NIT: str = os.getenv("SOFTWARE_PROVIDER_NIT", "9001234567")
    SOFTWARE_NAME: str = os.getenv("SOFTWARE_NAME", "Mi Software Facturación")
    SOFTWARE_VERSION: str = os.getenv("SOFTWARE_VERSION", "1.0.0")
    
    # === URLs DIAN ===
    DIAN_PILOT_URL: str = os.getenv(
        "DIAN_PILOT_URL", 
        "https://catalogo-vpfe.dian.gov.co/Document/ReceiveAsync"
    )
    DIAN_PRODUCTION_URL: str = os.getenv(
        "DIAN_PRODUCTION_URL", 
        "https://facturaelectronica.dian.gov.co/habilitacion/B2BIntegrationRest/FacturaElectronica"
    )
    DIAN_WEBSERVICE_URL: str = os.getenv(
        "DIAN_WEBSERVICE_URL",
        "https://facturaelectronica.dian.gov.co/habilitacion/B2BIntegrationRest/FacturaElectronica"
    )
    
    # === BASE DE DATOS ===
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "sqlite:///./facturas.db"
    )
    DATABASE_ECHO: bool = os.getenv("DATABASE_ECHO", "False").lower() == "true"
    
    # === SEGURIDAD Y AUTENTICACIÓN ===
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-super-secret-key-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    
    # CORS (Cross-Origin Resource Sharing)
    CORS_ORIGINS: List[str] = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    CORS_ALLOW_CREDENTIALS: bool = os.getenv("CORS_ALLOW_CREDENTIALS", "True").lower() == "true"
    CORS_ALLOW_METHODS: List[str] = os.getenv("CORS_ALLOW_METHODS", "GET,POST,PUT,DELETE").split(",")
    CORS_ALLOW_HEADERS: List[str] = os.getenv("CORS_ALLOW_HEADERS", "*").split(",")
    
    # === RATE LIMITING ===
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
    RATE_LIMIT_PER_HOUR: int = int(os.getenv("RATE_LIMIT_PER_HOUR", "1000"))
    RATE_LIMIT_PER_DAY: int = int(os.getenv("RATE_LIMIT_PER_DAY", "10000"))
    
    # === ALMACENAMIENTO DE ARCHIVOS ===
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./uploads")
    MAX_FILE_SIZE: int = int(os.getenv("MAX_FILE_SIZE", "10485760"))  # 10MB
    ALLOWED_EXTENSIONS: List[str] = os.getenv("ALLOWED_EXTENSIONS", "p12,pfx,xml,zip").split(",")
    
    # === CONFIGURACIÓN DE REINTENTOS DIAN ===
    DIAN_RETRY_ATTEMPTS: int = int(os.getenv("DIAN_RETRY_ATTEMPTS", "3"))
    DIAN_RETRY_DELAY: int = int(os.getenv("DIAN_RETRY_DELAY", "5"))  # segundos
    DIAN_TIMEOUT: int = int(os.getenv("DIAN_TIMEOUT", "30"))  # segundos
    
    # === MONITOREO Y LOGGING ===
    ENABLE_METRICS: bool = os.getenv("ENABLE_METRICS", "False").lower() == "true"
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "./logs/dian_invoice.log")
    LOG_FORMAT: str = os.getenv("LOG_FORMAT", "%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    LOG_MAX_SIZE: str = os.getenv("LOG_MAX_SIZE", "100MB")
    LOG_BACKUP_COUNT: int = int(os.getenv("LOG_BACKUP_COUNT", "5"))
    
    # === CACHE Y PERFORMANCE ===
    ENABLE_CACHE: bool = os.getenv("ENABLE_CACHE", "True").lower() == "true"
    CACHE_TTL: int = int(os.getenv("CACHE_TTL", "300"))  # 5 minutos
    CACHE_MAX_SIZE: int = int(os.getenv("CACHE_MAX_SIZE", "1000"))
    
    # === CONFIGURACIÓN DE EMAIL (PARA NOTIFICACIONES) ===
    EMAIL_ENABLED: bool = os.getenv("EMAIL_ENABLED", "False").lower() == "true"
    SMTP_SERVER: str = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME: str = os.getenv("SMTP_USERNAME", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    NOTIFICATION_EMAIL: str = os.getenv("NOTIFICATION_EMAIL", "")
    
    # === CONFIGURACIÓN DE BACKUP ===
    BACKUP_ENABLED: bool = os.getenv("BACKUP_ENABLED", "False").lower() == "true"
    BACKUP_DIR: str = os.getenv("BACKUP_DIR", "./backups")
    BACKUP_SCHEDULE: str = os.getenv("BACKUP_SCHEDULE", "0 2 * * *")  # 2 AM daily
    
    # === HEALTH CHECK CONFIG ===
    HEALTH_CHECK_TIMEOUT: int = int(os.getenv("HEALTH_CHECK_TIMEOUT", "10"))
    HEALTH_CHECK_INTERVAL: int = int(os.getenv("HEALTH_CHECK_INTERVAL", "30"))
    
    # === PROPERTIES ÚTILES ===
    
    @property
    def is_production(self) -> bool:
        """Retorna True si está en entorno de producción"""
        return self.ENVIRONMENT == "production"
    
    @property
    def is_development(self) -> bool:
        """Retorna True si está en entorno de desarrollo"""
        return self.ENVIRONMENT == "development"
    
    @property
    def dian_url(self) -> str:
        """Retorna la URL correcta según el ambiente DIAN"""
        return self.DIAN_PRODUCTION_URL if self.DIAN_ENVIRONMENT == "production" else self.DIAN_PILOT_URL
    
    @property
    def database_connection_params(self) -> dict:
        """Parámetros de conexión a base de datos"""
        return {
            "url": self.DATABASE_URL,
            "echo": self.DATABASE_ECHO,
            "pool_pre_ping": True,
            "pool_recycle": 300,
        }
    
    @property
    def logging_config(self) -> dict:
        """Configuración de logging"""
        return {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "standard": {
                    "format": self.LOG_FORMAT
                },
            },
            "handlers": {
                "file": {
                    "level": self.LOG_LEVEL,
                    "class": "logging.handlers.RotatingFileHandler",
                    "filename": self.LOG_FILE,
                    "maxBytes": self._parse_size(self.LOG_MAX_SIZE),
                    "backupCount": self.LOG_BACKUP_COUNT,
                    "formatter": "standard",
                },
                "console": {
                    "level": self.LOG_LEVEL,
                    "class": "logging.StreamHandler",
                    "formatter": "standard",
                }
            },
            "loggers": {
                "": {
                    "handlers": ["console", "file"] if self.is_production else ["console"],
                    "level": self.LOG_LEVEL,
                    "propagate": True
                }
            }
        }
    
    def _parse_size(self, size_str: str) -> int:
        """Convierte tamaño de string a bytes"""
        units = {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3}
        number = int(''.join(filter(str.isdigit, size_str)))
        unit = ''.join(filter(str.isalpha, size_str)).upper()
        return number * units.get(unit, 1)
    
    def validate_settings(self):
        """Valida que la configuración sea correcta"""
        errors = []
        
        # Validar certificado en producción
        if self.is_production and not self.CERTIFICATE_PATH:
            errors.append("CERTIFICATE_PATH es requerido en producción")
        
        # Validar software DIAN
        if not self.SOFTWARE_ID or self.SOFTWARE_ID == "SOFTWARE_001":
            errors.append("SOFTWARE_ID debe ser configurado con el ID real del software")
        
        if not self.SOFTWARE_PIN or self.SOFTWARE_PIN == "1234567890":
            errors.append("SOFTWARE_PIN debe ser configurado con el PIN real de la DIAN")
        
        # Validar URLs DIAN
        if not self.DIAN_PRODUCTION_URL:
            errors.append("DIAN_PRODUCTION_URL es requerido")
        
        if errors:
            raise ValueError("Errores de configuración: " + "; ".join(errors))
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# Instancia global de configuración
settings = Settings()

# Validar configuración al importar
try:
    settings.validate_settings()
    print(f"✅ Configuración cargada correctamente - Entorno: {settings.ENVIRONMENT}")
except ValueError as e:
    print(f"⚠️  Advertencia en configuración: {e}")