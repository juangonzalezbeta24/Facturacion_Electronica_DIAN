from typing import Dict, Any, List
from decimal import Decimal
from datetime import datetime
from models.invoice import Invoice
from models.parties import SupplierParty, CustomerParty, Address, PartyIdentification, PartyTaxScheme, PartyLegalEntity
from models.items import InvoiceLine, Item, Price
from models.tax import TaxTotal, TaxCategory, TaxSubtotal
from models.legal_monetary import LegalMonetaryTotal
from models.allowance_charge import AllowanceCharge
from models.payment import PaymentMeans
from models.dian_extensions import DianExtensions, SoftwareProvider, SoftwareSecurityCode, AuthorizationProvider
from models.dian_mandatory import DianMandatoryFields

class InvoiceService:
    """Servicio para construir objetos Invoice a partir de datos JSON"""
    
    async def build_invoice_data(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Construye todos los datos para crear un objeto Invoice válido"""
        
        # Construir partes
        supplier = self._build_supplier_party(request_data['supplier'])
        customer = self._build_customer_party(request_data['customer'])
        
        # Construir líneas
        invoice_lines = self._build_invoice_lines(request_data['items'])
        
        # Construir impuestos
        tax_totals = self._build_tax_totals(request_data.get('taxes', []))
        
        # Calcular totales legales
        legal_monetary = self._calculate_legal_monetary_totals(invoice_lines, request_data.get('allowances', []))
        
        # Construir medios de pago
        payment_means = self._build_payment_means(request_data.get('payment_means', []))
        
        # Construir extensiones DIAN
        dian_extensions = self._build_dian_extensions(request_data)
        
        # Campos obligatorios DIAN
        dian_mandatory = self._build_dian_mandatory_fields(request_data)
        
        return {
            "ubl_extensions": {"ubl_extensions": [{"extension_content": dian_extensions.dict()}]},
            "ubl_version_id": "2.1",
            "customization_id": "10",
            "profile_id": "DIAN 2.1",
            "profile_execution_id": "1",
            "id": request_data['invoice_number'],
            "uuid": "",  # Se llenará después con el CUFE
            "issue_date": datetime.strptime(request_data['issue_date'], '%Y-%m-%d').date(),
            "issue_time": datetime.strptime(request_data['issue_time'], '%H:%M:%S'),
            "invoice_type_code": request_data['invoice_type'],
            "document_currency_code": "COP",
            "line_count_numeric": len(invoice_lines),
            "accounting_supplier_party": supplier,
            "accounting_customer_party": customer,
            "invoice_lines": invoice_lines,
            "tax_total": tax_totals,
            "legal_monetary_total": legal_monetary,
            "payment_means": payment_means,
            "dian_mandatory": dian_mandatory
        }
    
    def _build_supplier_party(self, supplier_data: Dict[str, Any]) -> SupplierParty:
        """Construye objeto SupplierParty"""
        address = Address(
            department=supplier_data['department'],
            department_code=supplier_data['department_code'],
            city=supplier_data['city'],
            city_code=supplier_data['city_code'],
            address_line=supplier_data['address'],
            postal_zone=supplier_data.get('postal_code', ''),
            country="CO"
        )
        
        party_identification = PartyIdentification(
            id=supplier_data['nit'],
            scheme_agency_id="195",
            scheme_agency_name="CO-DIAN"
        )
        
        tax_scheme = TaxScheme(
            id=supplier_data['tax_scheme_id'],
            name=supplier_data['tax_scheme_name'],
            tax_type_code=supplier_data['tax_type_code']
        )
        
        party_tax_scheme = PartyTaxScheme(
            tax_level_code=supplier_data['responsibility_code'],
            tax_scheme=tax_scheme,
            registration_name=supplier_data['legal_name']
        )
        
        party_legal_entity = PartyLegalEntity(
            registration_name=supplier_data['legal_name'],
            company_id=supplier_data['nit'],
            registration_address=address
        )
        
        return SupplierParty(
            party_identification=party_identification,
            party_name=supplier_data['commercial_name'],
            physical_location=address,
            party_tax_scheme=party_tax_scheme,
            party_legal_entity=party_legal_entity
        )
    
    def _build_customer_party(self, customer_data: Dict[str, Any]) -> CustomerParty:
        """Construye objeto CustomerParty (similar a supplier)"""
        # Implementación similar a _build_supplier_party
        pass
    
    def _build_invoice_lines(self, items_data: List[Dict[str, Any]]) -> List[InvoiceLine]:
        """Construye líneas de factura"""
        invoice_lines = []
        
        for i, item_data in enumerate(items_data, 1):
            item = Item(
                description=item_data['description'],
                name=item_data.get('name'),
                sellers_item_identification=item_data.get('sku'),
                standard_item_identification=item_data.get('gtin')
            )
            
            price = Price(
                price_amount=Decimal(str(item_data['price'])),
                base_quantity=Decimal('1')
            )
            
            line_extension = Decimal(str(item_data['quantity'])) * Decimal(str(item_data['price']))
            
            invoice_line = InvoiceLine(
                id=str(i),
                invoiced_quantity=Decimal(str(item_data['quantity'])),
                line_extension_amount=line_extension,
                item=item,
                price=price,
                quantity_unit_code=item_data.get('unit_code', 'C62')
            )
            
            invoice_lines.append(invoice_line)
        
        return invoice_lines
    
    def _build_tax_totals(self, taxes_data: List[Dict[str, Any]]) -> List[TaxTotal]:
        """Construye totales de impuestos"""
        tax_totals = []
        
        for tax_data in taxes_data:
            tax_category = TaxCategory(
                id=tax_data['tax_id'],
                percent=Decimal(str(tax_data['percentage'])),
                tax_scheme_id=tax_data['tax_scheme_id'],
                tax_scheme_name=tax_data['tax_scheme_name'],
                tax_type_code=tax_data['tax_type_code']
            )
            
            tax_subtotal = TaxSubtotal(
                taxable_amount=Decimal(str(tax_data['taxable_amount'])),
                tax_amount=Decimal(str(tax_data['tax_amount'])),
                tax_category=tax_category
            )
            
            tax_total = TaxTotal(
                tax_amount=Decimal(str(tax_data['tax_amount'])),
                tax_subtotal=[tax_subtotal]
            )
            
            tax_totals.append(tax_total)
        
        return tax_totals
    
    def _calculate_legal_monetary_totals(self, invoice_lines: List[InvoiceLine], allowances: List[Dict]) -> LegalMonetaryTotal:
        """Calcula totales legales"""
        line_extension = sum(line.line_extension_amount for line in invoice_lines)
        tax_exclusive = line_extension
        tax_inclusive = line_extension  # Se ajustaría con impuestos
        payable_amount = tax_inclusive
        
        return LegalMonetaryTotal(
            line_extension_amount=line_extension,
            tax_exclusive_amount=tax_exclusive,
            tax_inclusive_amount=tax_inclusive,
            payable_amount=payable_amount
        )
    
    def calculate_total_tax(self, invoice: Invoice, tax_type: str) -> Decimal:
        """Calcula total por tipo de impuesto"""
        total = Decimal('0.00')
        if invoice.tax_total:
            for tax_total in invoice.tax_total:
                for subtotal in tax_total.tax_subtotal:
                    if subtotal.tax_category.tax_type_code == tax_type:
                        total += subtotal.tax_amount
        return total
    
    def calculate_total_withholding(self, invoice: Invoice) -> Decimal:
        """Calcula total de retenciones"""
        total = Decimal('0.00')
        if invoice.withholding_tax_total:
            for withholding in invoice.withholding_tax_total:
                total += withholding.tax_amount
        return total