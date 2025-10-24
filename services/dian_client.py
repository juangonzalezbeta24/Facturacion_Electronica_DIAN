import requests
import logging
from typing import Dict, Any, Optional
from config.settings import settings

logger = logging.getLogger(__name__)

class DIANClient:
    """Cliente para comunicación con los servicios DIAN"""
    
    def __init__(self):
        self.base_url = settings.dian_url
        self.timeout = 30
    
    def send_invoice(self, xml_content: str, headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Envía factura electrónica a la DIAN
        
        Args:
            xml_content: XML de la factura firmada
            headers: Headers personalizados
            
        Returns:
            Dict con respuesta de la DIAN
        """
        try:
            default_headers = {
                'Content-Type': 'application/xml',
                'Accept': 'application/xml'
            }
            
            if headers:
                default_headers.update(headers)
            
            response = requests.post(
                self.base_url,
                data=xml_content.encode('utf-8'),
                headers=default_headers,
                timeout=self.timeout,
                verify=True  # Important for production
            )
            
            logger.info(f"Respuesta DIAN - Status: {response.status_code}")
            
            if response.status_code == 200:
                return {
                    "success": True,
                    "status_code": response.status_code,
                    "data": response.text,
                    "message": "Factura enviada exitosamente"
                }
            else:
                return {
                    "success": False,
                    "status_code": response.status_code,
                    "error": response.text,
                    "message": f"Error en envío a DIAN: {response.status_code}"
                }
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Error de conexión con DIAN: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "message": "Error de conexión con los servidores DIAN"
            }
        except Exception as e:
            logger.error(f"Error inesperado enviando a DIAN: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "message": "Error inesperado enviando factura"
            }
    
    def get_invoice_status(self, track_id: str) -> Dict[str, Any]:
        """
        Consulta estado de una factura enviada
        """
        # Implementar consulta de estado
        pass