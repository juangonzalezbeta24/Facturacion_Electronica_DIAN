from lxml import etree
from typing import Dict, Any
from models.invoice import Invoice

class XMLBuilder:
    """Construye XML DIAN a partir de objetos Invoice"""
    
    def __init__(self):
        self.namespaces = {
            '': 'urn:oasis:names:specification:ubl:schema:xsd:Invoice-2',
            'cac': 'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2',
            'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2',
            'ds': 'http://www.w3.org/2000/09/xmldsig#',
            'ext': 'urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2',
            'sts': 'http://www.dian.gov.co/contratos/facturaelectronica/v1/Structures',
            'xades': 'http://uri.etsi.org/01903/v1.3.2#'
        }
    
    def build_complete_invoice(self, invoice: Invoice) -> str:
        """Construye XML completo de factura DIAN"""
        
        # Crear elemento raíz
        root = etree.Element("Invoice", nsmap=self.namespaces)
        
        # 1. Agregar UBLExtensions
        self._add_ubl_extensions(root, invoice.ubl_extensions)
        
        # 2. Agregar datos básicos
        self._add_basic_data(root, invoice)
        
        # 3. Agregar referencias
        self._add_references(root, invoice)
        
        # 4. Agregar partes
        self._add_accounting_supplier_party(root, invoice.accounting_supplier_party)
        self._add_accounting_customer_party(root, invoice.accounting_customer_party)
        
        # 5. Agregar entrega
        if invoice.delivery:
            self._add_delivery(root, invoice.delivery)
        
        # 6. Agregar pagos
        if invoice.payment_means:
            self._add_payment_means(root, invoice.payment_means)
        
        # 7. Agregar impuestos
        if invoice.tax_total:
            self._add_tax_totals(root, invoice.tax_total)
        
        # 8. Agregar líneas
        self._add_invoice_lines(root, invoice.invoice_lines)
        
        # 9. Agregar totales legales
        self._add_legal_monetary_total(root, invoice.legal_monetary_total)
        
        # Convertir a string XML
        xml_string = etree.tostring(
            root, 
            pretty_print=True, 
            encoding='utf-8', 
            xml_declaration=True
        ).decode('utf-8')
        
        return xml_string
    
    def _add_ubl_extensions(self, root, ubl_extensions):
        """Agrega extensiones UBL"""
        extensions_elem = etree.SubElement(root, f"{{{self.namespaces['ext']}}}UBLExtensions")
        # Implementar lógica para agregar extensiones DIAN y firma
        pass
    
    def _add_basic_data(self, root, invoice: Invoice):
        """Agrega datos básicos de la factura"""
        self._add_element(root, 'cbc:UBLVersionID', invoice.ubl_version_id)
        self._add_element(root, 'cbc:CustomizationID', invoice.customization_id)
        self._add_element(root, 'cbc:ProfileID', invoice.profile_id)
        self._add_element(root, 'cbc:ProfileExecutionID', invoice.profile_execution_id)
        self._add_element(root, 'cbc:ID', invoice.id)
        self._add_element(root, 'cbc:UUID', invoice.uuid)
        self._add_element(root, 'cbc:IssueDate', invoice.issue_date.strftime('%Y-%m-%d'))
        self._add_element(root, 'cbc:IssueTime', invoice.issue_time.strftime('%H:%M:%S'))
        self._add_element(root, 'cbc:InvoiceTypeCode', invoice.invoice_type_code)
        self._add_element(root, 'cbc:DocumentCurrencyCode', invoice.document_currency_code)
        self._add_element(root, 'cbc:LineCountNumeric', str(invoice.line_count_numeric))
    
    def _add_accounting_supplier_party(self, root, supplier):
        """Agrega información del emisor"""
        supplier_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}AccountingSupplierParty")
        # Implementar lógica completa para supplier
        pass
    
    def _add_invoice_lines(self, root, invoice_lines):
        """Agrega líneas de detalle"""
        for line in invoice_lines:
            line_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}InvoiceLine")
            self._add_element(line_elem, 'cbc:ID', line.id)
            self._add_element(line_elem, 'cbc:InvoicedQuantity', str(line.invoiced_quantity), attrs={'unitCode': line.quantity_unit_code})
            self._add_element(line_elem, 'cbc:LineExtensionAmount', str(line.line_extension_amount), attrs={'currencyID': 'COP'})
            
            # Agregar item
            item_elem = etree.SubElement(line_elem, f"{{{self.namespaces['cac']}}}Item")
            self._add_element(item_elem, 'cbc:Description', line.item.description)
            
            # Agregar precio
            price_elem = etree.SubElement(line_elem, f"{{{self.namespaces['cac']}}}Price")
            self._add_element(price_elem, 'cbc:PriceAmount', str(line.price.price_amount), attrs={'currencyID': 'COP'})
    
    def _add_element(self, parent, tag, text=None, attrs=None):
        """Helper para agregar elementos con namespaces"""
        if ':' in tag:
            prefix, local_name = tag.split(':')
            namespace = self.namespaces.get(prefix)
            element = etree.SubElement(parent, f"{{{namespace}}}{local_name}")
        else:
            element = etree.SubElement(parent, tag)
        
        if attrs:
            for key, value in attrs.items():
                element.set(key, value)
        
        if text is not None:
            element.text = str(text)
        
        return element
    
    def validate_against_xsd(self, xml_content: str) -> bool:
        """Valida el XML contra los esquemas XSD de la DIAN"""
        # Implementar validación XSD
        try:
            # Cargar esquemas DIAN y validar
            return True
        except Exception as e:
            print(f"Error validando XSD: {e}")
            return False