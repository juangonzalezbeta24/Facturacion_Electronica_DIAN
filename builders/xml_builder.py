from lxml import etree
from typing import Dict, Any, List
from models.invoice import Invoice
from models.parties import SupplierParty, CustomerParty
from models.items import InvoiceLine
from models.tax import TaxTotal
import logging

logger = logging.getLogger(__name__)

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
        try:
            # Crear elemento raíz
            root = etree.Element("Invoice", nsmap=self.namespaces)
            
            # 1. Agregar UBLExtensions (placeholder para firma)
            self._add_ubl_extensions(root)
            
            # 2. Agregar datos básicos
            self._add_basic_data(root, invoice)
            
            # 3. Agregar partes
            self._add_accounting_supplier_party(root, invoice.accounting_supplier_party)
            self._add_accounting_customer_party(root, invoice.accounting_customer_party)
            
            # 4. Agregar líneas
            self._add_invoice_lines(root, invoice.invoice_lines)
            
            # 5. Agregar impuestos
            if invoice.tax_total:
                self._add_tax_totals(root, invoice.tax_total)
            
            # 6. Agregar totales legales
            self._add_legal_monetary_total(root, invoice.legal_monetary_total)
            
            # Convertir a string XML
            xml_string = etree.tostring(
                root, 
                pretty_print=True, 
                encoding='utf-8', 
                xml_declaration=True
            ).decode('utf-8')
            
            logger.info("XML generado exitosamente")
            return xml_string
            
        except Exception as e:
            logger.error(f"Error generando XML: {str(e)}")
            raise
    
    def _add_ubl_extensions(self, root):
        """Agrega extensiones UBL base"""
        extensions_elem = etree.SubElement(root, f"{{{self.namespaces['ext']}}}UBLExtensions")
        extension_elem = etree.SubElement(extensions_elem, f"{{{self.namespaces['ext']}}}UBLExtension")
        # La firma se agregará después por XAdESSigner
    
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
    
    def _add_accounting_supplier_party(self, root, supplier: SupplierParty):
        """Agrega información del emisor"""
        supplier_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}AccountingSupplierParty")
        
        # PartyIdentification
        party_identification = etree.SubElement(supplier_elem, f"{{{self.namespaces['cac']}}}PartyIdentification")
        self._add_element(party_identification, 'cbc:ID', supplier.party_identification.id, {
            'schemeID': supplier.party_identification.scheme_id,
            'schemeName': supplier.party_identification.scheme_name,
            'schemeAgencyID': supplier.party_identification.scheme_agency_id,
            'schemeAgencyName': supplier.party_identification.scheme_agency_name
        })
        
        # PartyName
        party_name = etree.SubElement(supplier_elem, f"{{{self.namespaces['cac']}}}PartyName")
        self._add_element(party_name, 'cbc:Name', supplier.party_name)
        
        # PhysicalLocation
        physical_location = etree.SubElement(supplier_elem, f"{{{self.namespaces['cac']}}}PhysicalLocation")
        self._add_address(physical_location, supplier.physical_location)
        
        # PartyTaxScheme
        party_tax_scheme = etree.SubElement(supplier_elem, f"{{{self.namespaces['cac']}}}PartyTaxScheme")
        self._add_element(party_tax_scheme, 'cbc:RegistrationName', supplier.party_tax_scheme.registration_name)
        self._add_element(party_tax_scheme, 'cbc:CompanyID', supplier.party_legal_entity.company_id)
        
        tax_scheme = etree.SubElement(party_tax_scheme, f"{{{self.namespaces['cac']}}}TaxScheme")
        self._add_element(tax_scheme, 'cbc:ID', supplier.party_tax_scheme.tax_scheme.id)
        self._add_element(tax_scheme, 'cbc:Name', supplier.party_tax_scheme.tax_scheme.name)
    
    def _add_address(self, parent, address):
        """Agrega dirección"""
        address_elem = etree.SubElement(parent, f"{{{self.namespaces['cac']}}}Address")
        self._add_element(address_elem, 'cbc:Department', address.department)
        self._add_element(address_elem, 'cbc:CityName', address.city)
        self._add_element(address_elem, 'cbc:AddressLine', address.address_line)
        self._add_element(address_elem, 'cbc:PostalZone', address.postal_zone)
        
        country = etree.SubElement(address_elem, f"{{{self.namespaces['cac']}}}Country")
        self._add_element(country, 'cbc:IdentificationCode', address.country)
    
    def _add_invoice_lines(self, root, invoice_lines: List[InvoiceLine]):
        """Agrega líneas de detalle"""
        for line in invoice_lines:
            line_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}InvoiceLine")
            self._add_element(line_elem, 'cbc:ID', line.id)
            self._add_element(line_elem, 'cbc:InvoicedQuantity', str(line.invoiced_quantity), {
                'unitCode': line.quantity_unit_code
            })
            self._add_element(line_elem, 'cbc:LineExtensionAmount', f"{line.line_extension_amount:.2f}", {
                'currencyID': 'COP'
            })
            
            # Item
            item_elem = etree.SubElement(line_elem, f"{{{self.namespaces['cac']}}}Item")
            self._add_element(item_elem, 'cbc:Description', line.item.description)
            
            # Price
            price_elem = etree.SubElement(line_elem, f"{{{self.namespaces['cac']}}}Price")
            self._add_element(price_elem, 'cbc:PriceAmount', f"{line.price.price_amount:.2f}", {
                'currencyID': 'COP'
            })
    
    def _add_tax_totals(self, root, tax_totals: List[TaxTotal]):
        """Agrega totales de impuestos"""
        for tax_total in tax_totals:
            tax_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}TaxTotal")
            self._add_element(tax_elem, 'cbc:TaxAmount', f"{tax_total.tax_amount:.2f}", {
                'currencyID': tax_total.currency_id
            })
            
            for subtotal in tax_total.tax_subtotal:
                subtotal_elem = etree.SubElement(tax_elem, f"{{{self.namespaces['cac']}}}TaxSubtotal")
                self._add_element(subtotal_elem, 'cbc:TaxableAmount', f"{subtotal.taxable_amount:.2f}", {
                    'currencyID': 'COP'
                })
                self._add_element(subtotal_elem, 'cbc:TaxAmount', f"{subtotal.tax_amount:.2f}", {
                    'currencyID': 'COP'
                })
                
                tax_category = etree.SubElement(subtotal_elem, f"{{{self.namespaces['cac']}}}TaxCategory")
                self._add_element(tax_category, 'cbc:ID', subtotal.tax_category.id)
                self._add_element(tax_category, 'cbc:Percent', f"{subtotal.tax_category.percent:.2f}")
    
    def _add_legal_monetary_total(self, root, legal_monetary: LegalMonetaryTotal):
        """Agrega totales legales"""
        monetary_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}LegalMonetaryTotal")
        self._add_element(monetary_elem, 'cbc:LineExtensionAmount', f"{legal_monetary.line_extension_amount:.2f}", {
            'currencyID': 'COP'
        })
        self._add_element(monetary_elem, 'cbc:TaxExclusiveAmount', f"{legal_monetary.tax_exclusive_amount:.2f}", {
            'currencyID': 'COP'
        })
        self._add_element(monetary_elem, 'cbc:TaxInclusiveAmount', f"{legal_monetary.tax_inclusive_amount:.2f}", {
            'currencyID': 'COP'
        })
        self._add_element(monetary_elem, 'cbc:PayableAmount', f"{legal_monetary.payable_amount:.2f}", {
            'currencyID': 'COP'
        })
    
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