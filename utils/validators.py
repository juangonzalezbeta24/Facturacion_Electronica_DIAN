import re
from typing import Dict, Any
from decimal import Decimal

class DIANValidators:
    """Validadores específicos para datos DIAN"""
    
    @staticmethod
    def validate_nit(nit: str) -> bool:
        """Valida formato de NIT colombiano"""
        pattern = r'^\d{5,15}-\d$'
        return bool(re.match(pattern, nit))
    
    @staticmethod
    def validate_invoice_number(number: str) -> bool:
        """Valida número de factura"""
        return bool(re.match(r'^[A-Za-z0-9\-_]{1,20}$', number))
    
    @staticmethod
    def validate_amount(amount: Any) -> bool:
        """Valida que el monto sea positivo"""
        try:
            decimal_amount = Decimal(str(amount))
            return decimal_amount >= 0
        except:
            return False
    
    @staticmethod
    def validate_tax_data(tax_data: Dict[str, Any]) -> bool:
        """Valida datos de impuestos"""
        required_fields = ['tax_id', 'percentage', 'tax_amount']
        return all(field in tax_data for field in required_fields)
    
    @staticmethod
    def validate_item_data(item_data: Dict[str, Any]) -> bool:
        """Valida datos de ítems"""
        required_fields = ['description', 'quantity', 'price']
        if not all(field in item_data for field in required_fields):
            return False
        
        try:
            quantity = Decimal(str(item_data['quantity']))
            price = Decimal(str(item_data['price']))
            return quantity > 0 and price >= 0
        except:
            return False