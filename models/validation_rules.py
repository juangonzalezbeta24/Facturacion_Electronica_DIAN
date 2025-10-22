from .base import BaseModel, Field, validator
from typing import List, Optional
import re

class DianValidationRules:
    """Reglas de validación específicas de la DIAN"""
    
    @staticmethod
    def validate_nit(nit: str) -> bool:
        """Valida formato de NIT colombiano"""
        pattern = r'^\d{5,15}-\d$'
        return bool(re.match(pattern, nit))
    
    @staticmethod
    def validate_city_code(city_code: str) -> bool:
        """Valida código DIAN de ciudad/municipio"""
        pattern = r'^\d{5}$'
        return bool(re.match(pattern, city_code))
    
    @staticmethod
    def validate_department_code(dept_code: str) -> bool:
        """Valida código DIAN de departamento"""
        pattern = r'^\d{2}$'
        return bool(re.match(pattern, dept_code))
    
    @staticmethod
    def validate_currency_code(currency: str) -> bool:
        """Valida código de moneda"""
        valid_currencies = ['COP', 'USD', 'EUR']
        return currency in valid_currencies
    
    @staticmethod
    def validate_invoice_type(invoice_type: str) -> bool:
        """Valida tipo de documento"""
        valid_types = ['01', '02', '03', '04', '05']
        return invoice_type in valid_types
    
    @staticmethod
    def validate_payment_means(payment_means: str) -> bool:
        """Valida medio de pago"""
        valid_means = ['10', '20', '27', '48', '49', '1']
        return payment_means in valid_means
    
    @staticmethod
    def validate_responsibility_code(resp_code: str) -> bool:
        """Valida código de responsabilidad fiscal"""
        valid_codes = ['O-48', 'O-12', 'O-22', 'O-47', 'O-99', 'O-00', 'O-13', 'O-14', 'O-15', 'O-23']
        return resp_code in valid_codes
    
    @staticmethod
    def validate_quantity_unit_code(unit_code: str) -> bool:
        """Valida código de unidad de medida"""
        valid_units = ['C62', 'KGM', 'LTR', 'MTR', 'H87']
        return unit_code in valid_units
    
    @staticmethod
    def validate_tax_type_code(tax_type: str) -> bool:
        """Valida tipo de impuesto"""
        valid_types = ['01', '02', '03', '04', '05', '06']
        return tax_type in valid_types