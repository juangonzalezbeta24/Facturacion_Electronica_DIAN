from lxml import etree
from typing import Dict, Any, List, Optional
from decimal import Decimal
import logging
from datetime import datetime

from models.invoice import Invoice
from models.parties import SupplierParty, CustomerParty, Address, PartyIdentification, PartyTaxScheme, PartyLegalEntity, Contact
from models.items import InvoiceLine, Item, Price
from models.tax import TaxTotal, TaxCategory, TaxSubtotal, WithholdingTaxTotal, WithholdingTaxSubtotal
from models.legal_monetary import LegalMonetaryTotal
from models.allowance_charge import AllowanceCharge
from models.payment import PaymentMeans, PaymentTerms, FinancialAccount, FinancialInstitution
from models.delivery import Delivery, DeliveryLocation
from models.dian_mandatory import DianMandatoryFields

logger = logging.getLogger(__name__)

class XMLBuilder:
    """Construye XML DIAN completo a partir de objetos Invoice"""
    
    def __init__(self):
        self.namespaces = {
            '': 'urn:oasis:names:specification:ubl:schema:xsd:Invoice-2',
            'cac': 'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2',
            'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2',
            'cbc1': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2',
            'ds': 'http://www.w3.org/2000/09/xmldsig#',
            'ext': 'urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2',
            'sts': 'http://www.dian.gov.co/contratos/facturaelectronica/v1/Structures',
            'xades': 'http://uri.etsi.org/01903/v1.3.2#',
            'xsi': 'http://www.w3.org/2001/XMLSchema-instance'
        }
    
    def build_complete_invoice(self, invoice: Invoice) -> str:
        """Construye XML completo de factura DIAN"""
        try:
            logger.info(f"Construyendo XML para factura: {invoice.id}")
            
            # Crear elemento raíz
            root = etree.Element("Invoice", nsmap=self.namespaces)
            
            # 1. Agregar UBLExtensions (base para firma)
            self._add_ubl_extensions(root)
            
            # 2. Agregar datos básicos del documento
            self._add_basic_data(root, invoice)
            
            # 3. Agregar referencias documentales
            self._add_document_references(root, invoice)
            
            # 4. Agregar partes (emisor y receptor)
            self._add_accounting_supplier_party(root, invoice.accounting_supplier_party)
            self._add_accounting_customer_party(root, invoice.accounting_customer_party)
            
            # 5. Agregar información de entrega
            if invoice.delivery:
                self._add_delivery(root, invoice.delivery)
            
            # 6. Agregar medios de pago
            if invoice.payment_means:
                self._add_payment_means(root, invoice.payment_means)
            
            # 7. Agregar términos de pago
            if invoice.payment_terms:
                self._add_payment_terms(root, invoice.payment_terms)
            
            # 8. Agregar descuentos y cargos globales
            if invoice.allowance_charge:
                self._add_allowance_charges(root, invoice.allowance_charge)
            
            # 9. Agregar impuestos globales
            if invoice.tax_total:
                self._add_tax_totals(root, invoice.tax_total)
            
            # 10. Agregar retenciones globales
            if invoice.withholding_tax_total:
                self._add_withholding_tax_totals(root, invoice.withholding_tax_total)
            
            # 11. Agregar líneas de detalle
            self._add_invoice_lines(root, invoice.invoice_lines)
            
            # 12. Agregar totales legales
            self._add_legal_monetary_total(root, invoice.legal_monetary_total)
            
            # Convertir a string XML
            xml_string = etree.tostring(
                root, 
                pretty_print=True, 
                encoding='utf-8', 
                xml_declaration=True
            ).decode('utf-8')
            
            logger.info(f"XML generado exitosamente para factura {invoice.id}")
            return xml_string
            
        except Exception as e:
            logger.error(f"Error generando XML: {str(e)}")
            raise
    
    def _add_ubl_extensions(self, root):
        """Agrega extensiones UBL base (la firma se agregará después)"""
        extensions_elem = etree.SubElement(root, f"{{{self.namespaces['ext']}}}UBLExtensions")
        
        # Extension para DIAN (placeholder)
        extension_elem = etree.SubElement(extensions_elem, f"{{{self.namespaces['ext']}}}UBLExtension")
        
        # Extension para firma (placeholder - se llenará por XAdESSigner)
        extension_elem2 = etree.SubElement(extensions_elem, f"{{{self.namespaces['ext']}}}UBLExtension")
    
    def _add_basic_data(self, root, invoice: Invoice):
        """Agrega datos básicos de la factura"""
        logger.debug("Agregando datos básicos del documento")
        
        self._add_element(root, 'cbc:UBLVersionID', invoice.ubl_version_id)
        self._add_element(root, 'cbc:CustomizationID', invoice.customization_id)
        self._add_element(root, 'cbc:ProfileID', invoice.profile_id)
        self._add_element(root, 'cbc:ProfileExecutionID', invoice.profile_execution_id)
        self._add_element(root, 'cbc:ID', invoice.id)
        self._add_element(root, 'cbc:UUID', invoice.uuid)
        self._add_element(root, 'cbc:IssueDate', invoice.issue_date.strftime('%Y-%m-%d'))
        self._add_element(root, 'cbc:IssueTime', invoice.issue_time.strftime('%H:%M:%S'))
        
        if invoice.due_date:
            self._add_element(root, 'cbc:DueDate', invoice.due_date.strftime('%Y-%m-%d'))
        
        self._add_element(root, 'cbc:InvoiceTypeCode', invoice.invoice_type_code)
        
        # Notas
        if invoice.notes:
            for note in invoice.notes:
                self._add_element(root, 'cbc:Note', note)
        
        self._add_element(root, 'cbc:DocumentCurrencyCode', invoice.document_currency_code)
        self._add_element(root, 'cbc:LineCountNumeric', str(invoice.line_count_numeric))
    
    def _add_document_references(self, root, invoice: Invoice):
        """Agrega referencias a otros documentos"""
        # OrderReference
        if invoice.order_reference:
            order_ref_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}OrderReference")
            self._add_element(order_ref_elem, 'cbc:ID', invoice.order_reference)
        
        # BillingReference (para notas crédito/débito)
        if invoice.billing_reference:
            for billing_ref in invoice.billing_reference:
                self._add_billing_reference(root, billing_ref)
    
    def _add_billing_reference(self, root, billing_ref):
        """Agrega referencia de facturación"""
        billing_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}BillingReference")
        
        if billing_ref.invoice_document_reference:
            invoice_ref = etree.SubElement(billing_elem, f"{{{self.namespaces['cac']}}}InvoiceDocumentReference")
            self._add_element(invoice_ref, 'cbc:ID', billing_ref.invoice_document_reference.id)
            self._add_element(invoice_ref, 'cbc:IssueDate', 
                            billing_ref.invoice_document_reference.issue_date.strftime('%Y-%m-%d'))
    
    def _add_accounting_supplier_party(self, root, supplier: SupplierParty):
        """Agrega información completa del emisor"""
        logger.debug("Agregando AccountingSupplierParty")
        
        supplier_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}AccountingSupplierParty")
        
        # AdditionalAccountID
        if supplier.additional_account_id:
            self._add_element(supplier_elem, 'cbc:AdditionalAccountID', supplier.additional_account_id)
        
        # Party
        party_elem = etree.SubElement(supplier_elem, f"{{{self.namespaces['cac']}}}Party")
        
        # PartyIdentification
        party_identification = etree.SubElement(party_elem, f"{{{self.namespaces['cac']}}}PartyIdentification")
        self._add_element(party_identification, 'cbc:ID', supplier.party_identification.id, {
            'schemeID': supplier.party_identification.scheme_id or '4',
            'schemeName': supplier.party_identification.scheme_name or 'CFDI',
            'schemeAgencyID': supplier.party_identification.scheme_agency_id or '195',
            'schemeAgencyName': supplier.party_identification.scheme_agency_name or 'CO-DIAN'
        })
        
        # PartyName
        party_name = etree.SubElement(party_elem, f"{{{self.namespaces['cac']}}}PartyName")
        self._add_element(party_name, 'cbc:Name', supplier.party_name)
        
        # PhysicalLocation
        physical_location = etree.SubElement(party_elem, f"{{{self.namespaces['cac']}}}PhysicalLocation")
        self._add_address(physical_location, supplier.physical_location)
        
        # PartyTaxScheme
        party_tax_scheme = etree.SubElement(party_elem, f"{{{self.namespaces['cac']}}}PartyTaxScheme")
        self._add_element(party_tax_scheme, 'cbc:RegistrationName', supplier.party_tax_scheme.registration_name)
        self._add_element(party_tax_scheme, 'cbc:CompanyID', supplier.party_legal_entity.company_id)
        
        tax_scheme = etree.SubElement(party_tax_scheme, f"{{{self.namespaces['cac']}}}TaxScheme")
        self._add_element(tax_scheme, 'cbc:ID', supplier.party_tax_scheme.tax_scheme.id)
        self._add_element(tax_scheme, 'cbc:Name', supplier.party_tax_scheme.tax_scheme.name)
        
        # PartyLegalEntity
        party_legal_entity = etree.SubElement(party_elem, f"{{{self.namespaces['cac']}}}PartyLegalEntity")
        self._add_element(party_legal_entity, 'cbc:RegistrationName', supplier.party_legal_entity.registration_name)
        self._add_element(party_legal_entity, 'cbc:CompanyID', supplier.party_legal_entity.company_id)
        
        # RegistrationAddress
        registration_address = etree.SubElement(party_legal_entity, f"{{{self.namespaces['cac']}}}RegistrationAddress")
        self._add_address(registration_address, supplier.party_legal_entity.registration_address)
        
        # Contact
        if supplier.contact:
            self._add_contact(party_elem, supplier.contact)
    
    def _add_accounting_customer_party(self, root, customer: CustomerParty):
        """Agrega información completa del receptor"""
        logger.debug("Agregando AccountingCustomerParty")
        
        customer_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}AccountingCustomerParty")
        
        # AdditionalAccountID
        if customer.additional_account_id:
            self._add_element(customer_elem, 'cbc:AdditionalAccountID', customer.additional_account_id)
        
        # Party
        party_elem = etree.SubElement(customer_elem, f"{{{self.namespaces['cac']}}}Party")
        
        # PartyIdentification
        party_identification = etree.SubElement(party_elem, f"{{{self.namespaces['cac']}}}PartyIdentification")
        self._add_element(party_identification, 'cbc:ID', customer.party_identification.id, {
            'schemeID': customer.party_identification.scheme_id or '4',
            'schemeName': customer.party_identification.scheme_name or 'CFDI',
            'schemeAgencyID': customer.party_identification.scheme_agency_id or '195',
            'schemeAgencyName': customer.party_identification.scheme_agency_name or 'CO-DIAN'
        })
        
        # PartyName
        party_name = etree.SubElement(party_elem, f"{{{self.namespaces['cac']}}}PartyName")
        self._add_element(party_name, 'cbc:Name', customer.party_name)
        
        # PhysicalLocation
        physical_location = etree.SubElement(party_elem, f"{{{self.namespaces['cac']}}}PhysicalLocation")
        self._add_address(physical_location, customer.physical_location)
        
        # PartyTaxScheme
        party_tax_scheme = etree.SubElement(party_elem, f"{{{self.namespaces['cac']}}}PartyTaxScheme")
        self._add_element(party_tax_scheme, 'cbc:RegistrationName', customer.party_tax_scheme.registration_name)
        self._add_element(party_tax_scheme, 'cbc:CompanyID', customer.party_legal_entity.company_id)
        
        tax_scheme = etree.SubElement(party_tax_scheme, f"{{{self.namespaces['cac']}}}TaxScheme")
        self._add_element(tax_scheme, 'cbc:ID', customer.party_tax_scheme.tax_scheme.id)
        self._add_element(tax_scheme, 'cbc:Name', customer.party_tax_scheme.tax_scheme.name)
        
        # PartyLegalEntity
        party_legal_entity = etree.SubElement(party_elem, f"{{{self.namespaces['cac']}}}PartyLegalEntity")
        self._add_element(party_legal_entity, 'cbc:RegistrationName', customer.party_legal_entity.registration_name)
        self._add_element(party_legal_entity, 'cbc:CompanyID', customer.party_legal_entity.company_id)
        
        # RegistrationAddress
        registration_address = etree.SubElement(party_legal_entity, f"{{{self.namespaces['cac']}}}RegistrationAddress")
        self._add_address(registration_address, customer.party_legal_entity.registration_address)
        
        # Contact
        if customer.contact:
            self._add_contact(party_elem, customer.contact)
    
    def _add_address(self, parent, address: Address):
        """Agrega dirección completa"""
        address_elem = etree.SubElement(parent, f"{{{self.namespaces['cac']}}}Address")
        
        if address.id:
            self._add_element(address_elem, 'cbc:ID', address.id)
        
        self._add_element(address_elem, 'cbc:CityName', address.city)
        self._add_element(address_elem, 'cbc:CountrySubentity', address.department)
        self._add_element(address_elem, 'cbc:CountrySubentityCode', address.department_code)
        self._add_element(address_elem, 'cbc:AddressLine', address.address_line)
        self._add_element(address_elem, 'cbc:PostalZone', address.postal_zone)
        
        country = etree.SubElement(address_elem, f"{{{self.namespaces['cac']}}}Country")
        self._add_element(country, 'cbc:IdentificationCode', address.country)
    
    def _add_contact(self, parent, contact: Contact):
        """Agrega información de contacto"""
        contact_elem = etree.SubElement(parent, f"{{{self.namespaces['cac']}}}Contact")
        
        if contact.id:
            self._add_element(contact_elem, 'cbc:ID', contact.id)
        
        if contact.name:
            self._add_element(contact_elem, 'cbc:Name', contact.name)
        
        if contact.telephone:
            self._add_element(contact_elem, 'cbc:Telephone', contact.telephone)
        
        if contact.electronic_mail:
            self._add_element(contact_elem, 'cbc:ElectronicMail', contact.electronic_mail)
        
        if contact.telefax:
            self._add_element(contact_elem, 'cbc:Telefax', contact.telefax)
        
        if contact.note:
            self._add_element(contact_elem, 'cbc:Note', contact.note)
    
    def _add_delivery(self, root, delivery: Delivery):
        """Agrega información de entrega"""
        logger.debug("Agregando información de entrega")
        
        delivery_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}Delivery")
        
        if delivery.actual_delivery_date:
            self._add_element(delivery_elem, 'cbc:ActualDeliveryDate', 
                            delivery.actual_delivery_date.strftime('%Y-%m-%d'))
        
        if delivery.latest_delivery_date:
            self._add_element(delivery_elem, 'cbc:LatestDeliveryDate', 
                            delivery.latest_delivery_date.strftime('%Y-%m-%d'))
        
        if delivery.delivery_location:
            self._add_delivery_location(delivery_elem, delivery.delivery_location)
        
        if delivery.quantity:
            self._add_element(delivery_elem, 'cbc:Quantity', str(delivery.quantity))
    
    def _add_delivery_location(self, parent, delivery_location: DeliveryLocation):
        """Agrega ubicación de entrega"""
        location_elem = etree.SubElement(parent, f"{{{self.namespaces['cac']}}}DeliveryLocation")
        
        if delivery_location.id:
            self._add_element(location_elem, 'cbc:ID', delivery_location.id)
        
        if delivery_location.description:
            self._add_element(location_elem, 'cbc:Description', delivery_location.description)
        
        if delivery_location.address:
            self._add_address(location_elem, delivery_location.address)
    
    def _add_payment_means(self, root, payment_means_list: List[PaymentMeans]):
        """Agrega medios de pago"""
        logger.debug("Agregando medios de pago")
        
        for payment_means in payment_means_list:
            payment_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}PaymentMeans")
            
            if payment_means.id:
                self._add_element(payment_elem, 'cbc:ID', payment_means.id)
            
            self._add_element(payment_elem, 'cbc:PaymentMeansCode', payment_means.payment_means_code)
            
            if payment_means.payment_due_date:
                self._add_element(payment_elem, 'cbc:PaymentDueDate', 
                                payment_means.payment_due_date.strftime('%Y-%m-%d'))
            
            if payment_means.payment_id:
                self._add_element(payment_elem, 'cbc:PaymentID', payment_means.payment_id)
            
            if payment_means.payee_financial_account:
                self._add_financial_account(payment_elem, payment_means.payee_financial_account)
    
    def _add_payment_terms(self, root, payment_terms_list: List[PaymentTerms]):
        """Agrega términos de pago"""
        for payment_terms in payment_terms_list:
            terms_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}PaymentTerms")
            
            if payment_terms.id:
                self._add_element(terms_elem, 'cbc:ID', payment_terms.id)
            
            if payment_terms.payment_due_date:
                self._add_element(terms_elem, 'cbc:PaymentDueDate', 
                                payment_terms.payment_due_date.strftime('%Y-%m-%d'))
            
            if payment_terms.amount:
                self._add_element(terms_elem, 'cbc:Amount', f"{payment_terms.amount:.2f}", {
                    'currencyID': 'COP'
                })
            
            if payment_terms.settlement_discount_percent:
                self._add_element(terms_elem, 'cbc:SettlementDiscountPercent', 
                                f"{payment_terms.settlement_discount_percent:.2f}")
            
            if payment_terms.note:
                self._add_element(terms_elem, 'cbc:Note', payment_terms.note)
    
    def _add_financial_account(self, parent, financial_account: FinancialAccount):
        """Agrega cuenta financiera"""
        account_elem = etree.SubElement(parent, f"{{{self.namespaces['cac']}}}PayeeFinancialAccount")
        
        if financial_account.id:
            self._add_element(account_elem, 'cbc:ID', financial_account.id)
        
        if financial_account.name:
            self._add_element(account_elem, 'cbc:Name', financial_account.name)
        
        if financial_account.financial_institution_branch:
            institution_elem = etree.SubElement(account_elem, f"{{{self.namespaces['cac']}}}FinancialInstitutionBranch")
            self._add_element(institution_elem, 'cbc:ID', financial_account.financial_institution_branch)
    
    def _add_allowance_charges(self, root, allowance_charges: List[AllowanceCharge]):
        """Agrega descuentos y cargos globales"""
        logger.debug("Agregando allowance charges")
        
        for allowance_charge in allowance_charges:
            ac_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}AllowanceCharge")
            
            if allowance_charge.id:
                self._add_element(ac_elem, 'cbc:ID', allowance_charge.id)
            
            self._add_element(ac_elem, 'cbc:ChargeIndicator', 
                            'true' if allowance_charge.charge_indicator else 'false')
            
            if allowance_charge.allowance_charge_reason_code:
                self._add_element(ac_elem, 'cbc:AllowanceChargeReasonCode', 
                                allowance_charge.allowance_charge_reason_code)
            
            if allowance_charge.allowance_charge_reason:
                self._add_element(ac_elem, 'cbc:AllowanceChargeReason', 
                                allowance_charge.allowance_charge_reason)
            
            if allowance_charge.multiplier_factor_numeric:
                self._add_element(ac_elem, 'cbc:MultiplierFactorNumeric', 
                                f"{allowance_charge.multiplier_factor_numeric:.2f}")
            
            self._add_element(ac_elem, 'cbc:Amount', f"{allowance_charge.amount:.2f}", {
                'currencyID': 'COP'
            })
            
            if allowance_charge.base_amount:
                self._add_element(ac_elem, 'cbc:BaseAmount', f"{allowance_charge.base_amount:.2f}", {
                    'currencyID': 'COP'
                })
    
    def _add_tax_totals(self, root, tax_totals: List[TaxTotal]):
        """Agrega totales de impuestos"""
        logger.debug("Agregando tax totals")
        
        for tax_total in tax_totals:
            tax_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}TaxTotal")
            
            self._add_element(tax_elem, 'cbc:TaxAmount', f"{tax_total.tax_amount:.2f}", {
                'currencyID': tax_total.currency_id
            })
            
            if tax_total.tax_evidence_indicator is not None:
                self._add_element(tax_elem, 'cbc:TaxEvidenceIndicator', 
                                'true' if tax_total.tax_evidence_indicator else 'false')
            
            if tax_total.rounding_amount:
                self._add_element(tax_elem, 'cbc:RoundingAmount', f"{tax_total.rounding_amount:.2f}", {
                    'currencyID': tax_total.currency_id
                })
            
            for subtotal in tax_total.tax_subtotal:
                self._add_tax_subtotal(tax_elem, subtotal)
    
    def _add_tax_subtotal(self, parent, subtotal: TaxSubtotal):
        """Agrega subtotal de impuesto"""
        subtotal_elem = etree.SubElement(parent, f"{{{self.namespaces['cac']}}}TaxSubtotal")
        
        self._add_element(subtotal_elem, 'cbc:TaxableAmount', f"{subtotal.taxable_amount:.2f}", {
            'currencyID': 'COP'
        })
        
        self._add_element(subtotal_elem, 'cbc:TaxAmount', f"{subtotal.tax_amount:.2f}", {
            'currencyID': 'COP'
        })
        
        if subtotal.percent:
            self._add_element(subtotal_elem, 'cbc:Percent', f"{subtotal.percent:.2f}")
        
        self._add_tax_category(subtotal_elem, subtotal.tax_category)
    
    def _add_tax_category(self, parent, tax_category: TaxCategory):
        """Agrega categoría de impuesto"""
        category_elem = etree.SubElement(parent, f"{{{self.namespaces['cac']}}}TaxCategory")
        
        self._add_element(category_elem, 'cbc:ID', tax_category.id)
        
        if tax_category.percent:
            self._add_element(category_elem, 'cbc:Percent', f"{tax_category.percent:.2f}")
        
        if tax_category.tax_exemption_reason_code:
            self._add_element(category_elem, 'cbc:TaxExemptionReasonCode', 
                            tax_category.tax_exemption_reason_code)
        
        if tax_category.tax_exemption_reason:
            self._add_element(category_elem, 'cbc:TaxExemptionReason', 
                            tax_category.tax_exemption_reason)
        
        tax_scheme = etree.SubElement(category_elem, f"{{{self.namespaces['cac']}}}TaxScheme")
        self._add_element(tax_scheme, 'cbc:ID', tax_category.tax_scheme_id)
        self._add_element(tax_scheme, 'cbc:Name', tax_category.tax_scheme_name)
    
    def _add_withholding_tax_totals(self, root, withholding_totals: List[WithholdingTaxTotal]):
        """Agrega totales de retenciones"""
        logger.debug("Agregando withholding tax totals")
        
        for withholding_total in withholding_totals:
            wth_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}WithholdingTaxTotal")
            
            self._add_element(wth_elem, 'cbc:TaxAmount', f"{withholding_total.tax_amount:.2f}", {
                'currencyID': withholding_total.currency_id
            })
            
            for subtotal in withholding_total.tax_subtotal:
                self._add_withholding_tax_subtotal(wth_elem, subtotal)
    
    def _add_withholding_tax_subtotal(self, parent, subtotal: WithholdingTaxSubtotal):
        """Agrega subtotal de retención"""
        subtotal_elem = etree.SubElement(parent, f"{{{self.namespaces['cac']}}}WithholdingTaxSubtotal")
        
        self._add_element(subtotal_elem, 'cbc:TaxableAmount', f"{subtotal.taxable_amount:.2f}", {
            'currencyID': 'COP'
        })
        
        self._add_element(subtotal_elem, 'cbc:TaxAmount', f"{subtotal.tax_amount:.2f}", {
            'currencyID': 'COP'
        })
        
        if subtotal.percent:
            self._add_element(subtotal_elem, 'cbc:Percent', f"{subtotal.percent:.2f}")
        
        self._add_tax_category(subtotal_elem, subtotal.tax_category)
    
    def _add_invoice_lines(self, root, invoice_lines: List[InvoiceLine]):
        """Agrega líneas de detalle de la factura"""
        logger.debug(f"Agregando {len(invoice_lines)} líneas de factura")
        
        for line in invoice_lines:
            line_elem = etree.SubElement(root, f"{{{self.namespaces['cac']}}}InvoiceLine")
            
            self._add_element(line_elem, 'cbc:ID', line.id)
            
            self._add_element(line_elem, 'cbc:InvoicedQuantity', f"{line.invoiced_quantity:.2f}", {
                'unitCode': line.quantity_unit_code
            })
            
            self._add_element(line_elem, 'cbc:LineExtensionAmount', f"{line.line_extension_amount:.2f}", {
                'currencyID': 'COP'
            })
            
            if line.free_of_charge_indicator is not None:
                self._add_element(line_elem, 'cbc:FreeOfChargeIndicator', 
                                'true' if line.free_of_charge_indicator else 'false')
            
            if line.notes:
                for note in line.notes:
                    self._add_element(line_elem, 'cbc:Note', note)
            
            if line.accounting_cost:
                self._add_element(line_elem, 'cbc:AccountingCost', line.accounting_cost)
            
            # Item
            self._add_item(line_elem, line.item)
            
            # Price
            self._add_price(line_elem, line.price)
            
            # AllowanceCharge por línea
            if line.allowance_charge:
                for allowance_charge in line.allowance_charge:
                    self._add_allowance_charge_line(line_elem, allowance_charge)
            
            # TaxTotal por línea
            if line.tax_total:
                for tax_total in line.tax_total:
                    self._add_tax_total_line(line_elem, tax_total)
            
            # WithholdingTaxTotal por línea
            if line.withholding_tax_total:
                for withholding_total in line.withholding_tax_total:
                    self._add_withholding_tax_total_line(line_elem, withholding_total)
    
    def _add_item(self, parent, item: Item):
        """Agrega ítem de la línea"""
        item_elem = etree.SubElement(parent, f"{{{self.namespaces['cac']}}}Item")
        
        self._add_element(item_elem, 'cbc:Description', item.description)
        
        if item.name:
            self._add_element(item_elem, 'cbc:Name', item.name)
        
        if item.sellers_item_identification:
            sellers_id = etree.SubElement(item_elem, f"{{{self.namespaces['cac']}}}SellersItemIdentification")
            self._add_element(sellers_id, 'cbc:ID', item.sellers_item_identification)
        
        if item.standard_item_identification:
            standard_id = etree.SubElement(item_elem, f"{{{self.namespaces['cac']}}}StandardItemIdentification")
            self._add_element(standard_id, 'cbc:ID', item.standard_item_identification)
    
    def _add_price(self, parent, price: Price):
        """Agrega precio de la línea"""
        price_elem = etree.SubElement(parent, f"{{{self.namespaces['cac']}}}Price")
        
        self._add_element(price_elem, 'cbc:PriceAmount', f"{price.price_amount:.2f}", {
            'currencyID': 'COP'
        })
        
        if price.base_quantity:
            self._add_element(price_elem, 'cbc:BaseQuantity', f"{price.base_quantity:.2f}", {
                'unitCode': 'C62'
            })
    
    def _add_allowance_charge_line(self, parent, allowance_charge: AllowanceCharge):
        """Agrega allowance charge a nivel de línea"""
        ac_elem = etree.SubElement(parent, f"{{{self.namespaces['cac']}}}AllowanceCharge")
        
        self._add_element(ac_elem, 'cbc:ChargeIndicator', 
                        'true' if allowance_charge.charge_indicator else 'false')
        
        self._add_element(ac_elem, 'cbc:Amount', f"{allowance_charge.amount:.2f}", {
            'currencyID': 'COP'
        })
    
    def _add_tax_total_line(self, parent, tax_total: TaxTotal):
        """Agrega tax total a nivel de línea"""
        tax_elem = etree.SubElement(parent, f"{{{self.namespaces['cac']}}}TaxTotal")
        
        self._add_element(tax_elem, 'cbc:TaxAmount', f"{tax_total.tax_amount:.2f}", {
            'currencyID': tax_total.currency_id
        })
    
    def _add_withholding_tax_total_line(self, parent, withholding_total: WithholdingTaxTotal):
        """Agrega withholding tax total a nivel de línea"""
        wth_elem = etree.SubElement(parent, f"{{{self.namespaces['cac']}}}WithholdingTaxTotal")
        
        self._add_element(wth_elem, 'cbc:TaxAmount', f"{withholding_total.tax_amount:.2f}", {
            'currencyID': withholding_total.currency_id
        })
    
    def _add_legal_monetary_total(self, root, legal_monetary: LegalMonetaryTotal):
        """Agrega totales legales"""
        logger.debug("Agregando legal monetary total")
        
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
        
        if legal_monetary.allowance_total_amount > 0:
            self._add_element(monetary_elem, 'cbc:AllowanceTotalAmount', 
                            f"{legal_monetary.allowance_total_amount:.2f}", {
                                'currencyID': 'COP'
                            })
        
        if legal_monetary.charge_total_amount > 0:
            self._add_element(monetary_elem, 'cbc:ChargeTotalAmount', 
                            f"{legal_monetary.charge_total_amount:.2f}", {
                                'currencyID': 'COP'
                            })
        
        if legal_monetary.prepaid_amount > 0:
            self._add_element(monetary_elem, 'cbc:PrepaidAmount', 
                            f"{legal_monetary.prepaid_amount:.2f}", {
                                'currencyID': 'COP'
                            })
        
        self._add_element(monetary_elem, 'cbc:PayableAmount', f"{legal_monetary.payable_amount:.2f}", {
            'currencyID': 'COP'
        })
    
    def _add_element(self, parent, tag: str, text: str = None, attrs: Dict[str, str] = None):
        """Helper para agregar elementos con namespaces"""
        try:
            if ':' in tag:
                prefix, local_name = tag.split(':')
                namespace = self.namespaces.get(prefix)
                if not namespace:
                    raise ValueError(f"Namespace no encontrado para prefijo: {prefix}")
                element = etree.SubElement(parent, f"{{{namespace}}}{local_name}")
            else:
                element = etree.SubElement(parent, tag)
            
            if attrs:
                for key, value in attrs.items():
                    element.set(key, value)
            
            if text is not None:
                element.text = text
            
            return element
            
        except Exception as e:
            logger.error(f"Error agregando elemento {tag}: {str(e)}")
            raise
    
    def validate_against_xsd(self, xml_content: str) -> bool:
        """
        Valida el XML contra los esquemas XSD de la DIAN
        Nota: Necesitas descargar los XSD oficiales de la DIAN
        """
        try:
            # TODO: Implementar validación contra XSD oficiales DIAN
            # Por ahora retornamos True como placeholder
            logger.info("Validación XSD skipped (implementar con esquemas oficiales)")
            return True
            
        except Exception as e:
            logger.error(f"Error en validación XSD: {str(e)}")
            return False