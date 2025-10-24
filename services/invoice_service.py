from typing import Dict, Any, List, Optional
from decimal import Decimal
from datetime import datetime, date
import logging

from models.invoice import Invoice, CreditNote, DebitNote
from models.parties import SupplierParty, CustomerParty, Address, PartyIdentification, PartyTaxScheme, PartyLegalEntity, TaxScheme
from models.items import InvoiceLine, Item, Price
from models.tax import TaxTotal, TaxCategory, TaxSubtotal, WithholdingTaxTotal, WithholdingTaxSubtotal
from models.legal_monetary import LegalMonetaryTotal
from models.allowance_charge import AllowanceCharge
from models.payment import PaymentMeans, PaymentTerms, FinancialAccount
from models.delivery import Delivery, DeliveryLocation
from models.dian_mandatory import DianMandatoryFields
from models.cufe import CUFEData
from services.cufe_service import CUFEService
from utils.validators import DIANValidators

logger = logging.getLogger(__name__)

class InvoiceService:
    """Servicio completo para construcción y gestión de facturas DIAN"""
    
    def __init__(self):
        self.cufe_service = CUFEService()
        self.validators = DIANValidators()
    
    async def create_invoice_from_request(self, request_data: Dict[str, Any]) -> Invoice:
        """
        Crea un objeto Invoice completo a partir de datos de request
        """
        try:
            logger.info(f"Iniciando creación de factura: {request_data.get('invoice_number')}")
            
            # Validar datos básicos
            self._validate_request_data(request_data)
            
            # Construir componentes principales
            supplier = self._build_supplier_party(request_data['supplier'])
            customer = self._build_customer_party(request_data['customer'])
            invoice_lines = self._build_invoice_lines(request_data['items'])
            tax_totals = self._build_tax_totals(request_data.get('taxes', []))
            withholding_totals = self._build_withholding_totals(request_data.get('withholdings', []))
            
            # Calcular totales
            legal_monetary = self._calculate_legal_monetary_totals(
                invoice_lines, 
                request_data.get('allowances', []),
                request_data.get('charges', []),
                tax_totals
            )
            
            # Construir medios de pago
            payment_means = self._build_payment_means(request_data.get('payment_means', []))
            
            # Construir entrega si existe
            delivery = self._build_delivery(request_data.get('delivery'))
            
            # Preparar datos para CUFE (sin CUFE aún)
            cufe_data = self._prepare_cufe_data(
                request_data, 
                legal_monetary, 
                supplier, 
                customer,
                tax_totals,
                withholding_totals
            )
            
            # Calcular CUFE
            cufe_result = self.cufe_service.calculate_cufe(cufe_data)
            logger.info(f"CUFE calculado: {cufe_result.cufe}")
            
            # Construir campos obligatorios DIAN
            dian_mandatory = self._build_dian_mandatory_fields(request_data, cufe_result.cufe)
            
            # Construir objeto Invoice final
            invoice_data = {
                "ubl_extensions": {"ubl_extensions": [{"extension_content": {}}]},  # Se llena con firma después
                "ubl_version_id": "2.1",
                "customization_id": "10",
                "profile_id": "DIAN 2.1",
                "profile_execution_id": "1",
                "id": request_data['invoice_number'],
                "uuid": cufe_result.cufe,  # CUFE calculado
                "issue_date": datetime.strptime(request_data['issue_date'], '%Y-%m-%d').date(),
                "issue_time": datetime.strptime(request_data['issue_time'], '%H:%M:%S'),
                "invoice_type_code": request_data['invoice_type'],
                "document_currency_code": request_data.get('currency', 'COP'),
                "line_count_numeric": len(invoice_lines),
                "accounting_supplier_party": supplier,
                "accounting_customer_party": customer,
                "delivery": delivery,
                "payment_means": payment_means,
                "payment_terms": self._build_payment_terms(request_data.get('payment_terms')),
                "allowance_charge": self._build_allowance_charges(
                    request_data.get('allowances', []), 
                    request_data.get('charges', [])
                ),
                "tax_total": tax_totals,
                "withholding_tax_total": withholding_totals,
                "invoice_lines": invoice_lines,
                "legal_monetary_total": legal_monetary,
                "dian_mandatory": dian_mandatory,
                "notes": request_data.get('notes', [])
            }
            
            # Crear y validar objeto Invoice
            invoice = Invoice(**invoice_data)
            logger.info(f"Factura {invoice.id} creada exitosamente")
            
            return invoice
            
        except Exception as e:
            logger.error(f"Error creando factura: {str(e)}")
            raise
    
    def _validate_request_data(self, request_data: Dict[str, Any]):
        """Valida los datos del request"""
        required_fields = ['invoice_number', 'issue_date', 'issue_time', 'invoice_type', 'supplier', 'customer', 'items']
        
        for field in required_fields:
            if field not in request_data:
                raise ValueError(f"Campo requerido faltante: {field}")
        
        # Validar formato de fecha
        try:
            datetime.strptime(request_data['issue_date'], '%Y-%m-%d')
            datetime.strptime(request_data['issue_time'], '%H:%M:%S')
        except ValueError as e:
            raise ValueError(f"Formato de fecha/hora inválido: {str(e)}")
        
        # Validar items
        for item in request_data['items']:
            if not self.validators.validate_item_data(item):
                raise ValueError(f"Datos de ítem inválidos: {item}")
    
    def _build_supplier_party(self, supplier_data: Dict[str, Any]) -> SupplierParty:
        """Construye objeto SupplierParty completo"""
        logger.debug("Construyendo SupplierParty")
        
        address = Address(
            department=supplier_data['department'],
            department_code=supplier_data['department_code'],
            city=supplier_data['city'],
            city_code=supplier_data['city_code'],
            address_line=supplier_data['address'],
            postal_zone=supplier_data.get('postal_code', ''),
            country="CO",
            address_type_code=supplier_data.get('address_type_code', '01')
        )
        
        party_identification = PartyIdentification(
            id=supplier_data['nit'],
            scheme_id=supplier_data.get('scheme_id', '4'),
            scheme_name=supplier_data.get('scheme_name', 'CFDI'),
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
            registration_address=address,
            corporate_registration_scheme=supplier_data.get('corporate_registration_scheme'),
            company_language=supplier_data.get('company_language', 'es')
        )
        
        return SupplierParty(
            party_identification=party_identification,
            party_name=supplier_data['commercial_name'],
            physical_location=address,
            party_tax_scheme=party_tax_scheme,
            party_legal_entity=party_legal_entity,
            additional_account_id=supplier_data.get('additional_account_id')
        )
    
    def _build_customer_party(self, customer_data: Dict[str, Any]) -> CustomerParty:
        """Construye objeto CustomerParty completo"""
        logger.debug("Construyendo CustomerParty")
        
        address = Address(
            department=customer_data.get('department', ''),
            department_code=customer_data.get('department_code', ''),
            city=customer_data.get('city', ''),
            city_code=customer_data.get('city_code', ''),
            address_line=customer_data.get('address', ''),
            postal_zone=customer_data.get('postal_code', ''),
            country="CO",
            address_type_code=customer_data.get('address_type_code', '01')
        )
        
        party_identification = PartyIdentification(
            id=customer_data['nit'],
            scheme_id=customer_data.get('scheme_id', '4'),
            scheme_name=customer_data.get('scheme_name', 'CFDI'),
            scheme_agency_id="195",
            scheme_agency_name="CO-DIAN"
        )
        
        tax_scheme = TaxScheme(
            id=customer_data.get('tax_scheme_id', 'ZZ'),
            name=customer_data.get('tax_scheme_name', 'Not applicable'),
            tax_type_code=customer_data.get('tax_type_code', 'ZZ')
        )
        
        party_tax_scheme = PartyTaxScheme(
            tax_level_code=customer_data.get('responsibility_code', 'O-13'),
            tax_scheme=tax_scheme,
            registration_name=customer_data.get('legal_name', '')
        )
        
        party_legal_entity = PartyLegalEntity(
            registration_name=customer_data.get('legal_name', ''),
            company_id=customer_data['nit'],
            registration_address=address
        )
        
        return CustomerParty(
            party_identification=party_identification,
            party_name=customer_data.get('commercial_name', ''),
            physical_location=address,
            party_tax_scheme=party_tax_scheme,
            party_legal_entity=party_legal_entity,
            additional_account_id=customer_data.get('additional_account_id')
        )
    
    def _build_invoice_lines(self, items_data: List[Dict[str, Any]]) -> List[InvoiceLine]:
        """Construye líneas de factura con validación completa"""
        logger.debug(f"Construyendo {len(items_data)} líneas de factura")
        invoice_lines = []
        
        for i, item_data in enumerate(items_data, 1):
            try:
                # Validar datos del ítem
                if not self.validators.validate_item_data(item_data):
                    raise ValueError(f"Datos inválidos en ítem {i}")
                
                quantity = Decimal(str(item_data['quantity']))
                price_amount = Decimal(str(item_data['price']))
                line_extension = quantity * price_amount
                
                item = Item(
                    description=item_data['description'],
                    name=item_data.get('name'),
                    sellers_item_identification=item_data.get('sku'),
                    standard_item_identification=item_data.get('gtin'),
                    brand_name=item_data.get('brand_name'),
                    model_name=item_data.get('model_name')
                )
                
                price = Price(
                    price_amount=price_amount,
                    base_quantity=Decimal('1'),
                    price_type_code=item_data.get('price_type_code')
                )
                
                invoice_line = InvoiceLine(
                    id=str(i),
                    invoiced_quantity=quantity,
                    line_extension_amount=line_extension,
                    free_of_charge_indicator=item_data.get('free_of_charge', False),
                    item=item,
                    price=price,
                    quantity_unit_code=item_data.get('unit_code', 'C62'),
                    accounting_cost=item_data.get('accounting_cost')
                )
                
                # Agregar impuestos por línea si existen
                if 'taxes' in item_data:
                    line_taxes = self._build_tax_totals(item_data['taxes'])
                    invoice_line.tax_total = line_taxes
                
                invoice_lines.append(invoice_line)
                
            except Exception as e:
                logger.error(f"Error construyendo línea {i}: {str(e)}")
                raise
        
        return invoice_lines
    
    def _build_tax_totals(self, taxes_data: List[Dict[str, Any]]) -> List[TaxTotal]:
        """Construye totales de impuestos"""
        tax_totals = []
        
        for tax_data in taxes_data:
            if not self.validators.validate_tax_data(tax_data):
                logger.warning(f"Datos de impuesto inválidos: {tax_data}")
                continue
                
            tax_category = TaxCategory(
                id=tax_data['tax_id'],
                percent=Decimal(str(tax_data['percentage'])),
                tax_exemption_reason_code=tax_data.get('exemption_code'),
                tax_exemption_reason=tax_data.get('exemption_reason'),
                tax_scheme_id=tax_data.get('tax_scheme_id', '01'),
                tax_scheme_name=tax_data.get('tax_scheme_name', 'IVA'),
                tax_type_code=tax_data.get('tax_type_code', '01')
            )
            
            tax_subtotal = TaxSubtotal(
                taxable_amount=Decimal(str(tax_data['taxable_amount'])),
                tax_amount=Decimal(str(tax_data['tax_amount'])),
                percent=Decimal(str(tax_data['percentage'])),
                tax_category=tax_category
            )
            
            tax_total = TaxTotal(
                tax_amount=Decimal(str(tax_data['tax_amount'])),
                tax_subtotal=[tax_subtotal],
                currency_id=tax_data.get('currency', 'COP')
            )
            
            tax_totals.append(tax_total)
        
        return tax_totals
    
    def _build_withholding_totals(self, withholdings_data: List[Dict[str, Any]]) -> List[WithholdingTaxTotal]:
        """Construye totales de retenciones"""
        withholding_totals = []
        
        for withholding_data in withholdings_data:
            tax_category = TaxCategory(
                id=withholding_data['tax_id'],
                percent=Decimal(str(withholding_data['percentage'])),
                tax_scheme_id=withholding_data.get('tax_scheme_id', '06'),
                tax_scheme_name=withholding_data.get('tax_scheme_name', 'ReteFuente'),
                tax_type_code=withholding_data.get('tax_type_code', '06')
            )
            
            withholding_subtotal = WithholdingTaxSubtotal(
                taxable_amount=Decimal(str(withholding_data['taxable_amount'])),
                tax_amount=Decimal(str(withholding_data['tax_amount'])),
                tax_category=tax_category
            )
            
            withholding_total = WithholdingTaxTotal(
                tax_amount=Decimal(str(withholding_data['tax_amount'])),
                tax_subtotal=[withholding_subtotal],
                currency_id=withholding_data.get('currency', 'COP')
            )
            
            withholding_totals.append(withholding_total)
        
        return withholding_totals
    
    def _calculate_legal_monetary_totals(self, 
                                       invoice_lines: List[InvoiceLine], 
                                       allowances: List[Dict], 
                                       charges: List[Dict],
                                       tax_totals: List[TaxTotal]) -> LegalMonetaryTotal:
        """Calcula totales legales con precisión"""
        logger.debug("Calculando totales legales")
        
        # Line extension amount (suma de todas las líneas)
        line_extension = sum(line.line_extension_amount for line in invoice_lines)
        
        # Allowances total
        allowance_total = sum(Decimal(str(allowance['amount'])) for allowance in allowances)
        
        # Charges total  
        charge_total = sum(Decimal(str(charge['amount'])) for charge in charges)
        
        # Tax exclusive amount (antes de impuestos)
        tax_exclusive = line_extension - allowance_total + charge_total
        
        # Tax inclusive amount (después de impuestos)
        total_tax = sum(tax.tax_amount for tax in tax_totals)
        tax_inclusive = tax_exclusive + total_tax
        
        # Payable amount (igual a tax inclusive en este caso)
        payable_amount = tax_inclusive
        
        return LegalMonetaryTotal(
            line_extension_amount=line_extension,
            tax_exclusive_amount=tax_exclusive,
            tax_inclusive_amount=tax_inclusive,
            allowance_total_amount=allowance_total,
            charge_total_amount=charge_total,
            payable_amount=payable_amount
        )
    
    def _build_payment_means(self, payment_means_data: List[Dict[str, Any]]) -> List[PaymentMeans]:
        """Construye medios de pago"""
        payment_means = []
        
        for payment_data in payment_means_data:
            financial_account = None
            if 'financial_account' in payment_data:
                financial_account = FinancialAccount(
                    id=payment_data['financial_account'].get('id'),
                    name=payment_data['financial_account'].get('name')
                )
            
            payment_mean = PaymentMeans(
                id=payment_data.get('id'),
                payment_means_code=payment_data['payment_means_code'],
                payment_due_date=datetime.strptime(payment_data['payment_due_date'], '%Y-%m-%d').date() if payment_data.get('payment_due_date') else None,
                payment_id=payment_data.get('payment_id'),
                payee_financial_account=financial_account
            )
            
            payment_means.append(payment_mean)
        
        return payment_means
    
    def _build_payment_terms(self, payment_terms_data: Optional[Dict[str, Any]]) -> List[PaymentTerms]:
        """Construye términos de pago"""
        if not payment_terms_data:
            return []
        
        payment_terms = PaymentTerms(
            id=payment_terms_data.get('id'),
            payment_due_date=datetime.strptime(payment_terms_data['payment_due_date'], '%Y-%m-%d').date() if payment_terms_data.get('payment_due_date') else None,
            amount=Decimal(str(payment_terms_data['amount'])) if payment_terms_data.get('amount') else None,
            note=payment_terms_data.get('note')
        )
        
        return [payment_terms]
    
    def _build_allowance_charges(self, allowances: List[Dict], charges: List[Dict]) -> List[AllowanceCharge]:
        """Construye descuentos y cargos"""
        allowance_charges = []
        
        # Descuentos
        for i, allowance in enumerate(allowances, 1):
            allowance_charge = AllowanceCharge(
                id=str(i),
                charge_indicator=False,  # False para descuento
                allowance_charge_reason_code=allowance.get('reason_code', '2'),
                allowance_charge_reason=allowance.get('reason'),
                multiplier_factor_numeric=Decimal(str(allowance.get('factor', 1))),
                amount=Decimal(str(allowance['amount'])),
                base_amount=Decimal(str(allowance.get('base_amount', 0)))
            )
            allowance_charges.append(allowance_charge)
        
        # Cargos
        for i, charge in enumerate(charges, len(allowances) + 1):
            allowance_charge = AllowanceCharge(
                id=str(i),
                charge_indicator=True,  # True para cargo
                allowance_charge_reason_code=charge.get('reason_code', 'Z'),
                allowance_charge_reason=charge.get('reason'),
                multiplier_factor_numeric=Decimal(str(charge.get('factor', 1))),
                amount=Decimal(str(charge['amount'])),
                base_amount=Decimal(str(charge.get('base_amount', 0)))
            )
            allowance_charges.append(allowance_charge)
        
        return allowance_charges
    
    def _build_delivery(self, delivery_data: Optional[Dict[str, Any]]) -> Optional[Delivery]:
        """Construye información de entrega"""
        if not delivery_data:
            return None
        
        delivery_location = None
        if 'location' in delivery_data:
            location_data = delivery_data['location']
            address = Address(
                department=location_data.get('department', ''),
                department_code=location_data.get('department_code', ''),
                city=location_data.get('city', ''),
                city_code=location_data.get('city_code', ''),
                address_line=location_data.get('address', ''),
                postal_zone=location_data.get('postal_code', ''),
                country="CO"
            )
            delivery_location = DeliveryLocation(
                address=address,
                description=location_data.get('description')
            )
        
        return Delivery(
            actual_delivery_date=datetime.strptime(delivery_data['actual_delivery_date'], '%Y-%m-%d').date() if delivery_data.get('actual_delivery_date') else None,
            latest_delivery_date=datetime.strptime(delivery_data['latest_delivery_date'], '%Y-%m-%d').date() if delivery_data.get('latest_delivery_date') else None,
            delivery_location=delivery_location
        )
    
    def _prepare_cufe_data(self, 
                          request_data: Dict[str, Any],
                          legal_monetary: LegalMonetaryTotal,
                          supplier: SupplierParty,
                          customer: CustomerParty,
                          tax_totals: List[TaxTotal],
                          withholding_totals: List[WithholdingTaxTotal]) -> CUFEData:
        """Prepara datos para cálculo del CUFE"""
        
        # Calcular totales por tipo de impuesto
        total_iva = self._calculate_tax_by_type(tax_totals, '01')  # IVA
        total_inc = self._calculate_tax_by_type(tax_totals, '02')  # Impoconsumo
        total_ica = self._calculate_tax_by_type(tax_totals, '03')  # ICA
        
        return CUFEData(
            invoice_id=request_data['invoice_number'],
            issue_date=request_data['issue_date'],
            issue_time=request_data['issue_time'],
            invoice_type_code=request_data['invoice_type'],
            document_currency_code=request_data.get('currency', 'COP'),
            total_iva=total_iva,
            total_inc=total_inc,
            total_ica=total_ica,
            total_ipc=Decimal('0.00'),  # IPC (si aplica)
            total_other_taxes=Decimal('0.00'),  # Otros impuestos
            total_withholding_taxes=sum(wth.tax_amount for wth in withholding_totals),
            legal_monetary_total=legal_monetary.payable_amount,
            supplier_party_identification=supplier.party_identification.id,
            customer_party_identification=customer.party_identification.id,
            software_security_code=request_data['software_security_code'],
            payment_mean_code=request_data.get('payment_mean_code', '1')
        )
    
    def _calculate_tax_by_type(self, tax_totals: List[TaxTotal], tax_type: str) -> Decimal:
        """Calcula total por tipo de impuesto"""
        total = Decimal('0.00')
        for tax_total in tax_totals:
            for subtotal in tax_total.tax_subtotal:
                if subtotal.tax_category.tax_type_code == tax_type:
                    total += subtotal.tax_amount
        return total
    
    def _build_dian_mandatory_fields(self, request_data: Dict[str, Any], cufe: str) -> DianMandatoryFields:
        """Construye campos obligatorios DIAN"""
        return DianMandatoryFields(
            profile_execution_id="1",
            uuid=cufe,
            tax_point_date=request_data.get('tax_point_date'),
            accounting_cost=request_data.get('accounting_cost'),
            buyer_reference=request_data.get('buyer_reference'),
            customer_additional_account_id=request_data.get('customer_additional_account_id'),
            supplier_additional_account_id=request_data.get('supplier_additional_account_id'),
            payment_means_code=request_data.get('payment_means_code', '1'),
            tax_evidence_indicator=request_data.get('tax_evidence_indicator'),
            tax_amount_currency=request_data.get('currency', 'COP'),
            line_quantity_unit_code=request_data.get('default_unit_code', 'C62'),
            country_code="CO"
        )
    
    async def create_credit_note(self, request_data: Dict[str, Any]) -> CreditNote:
        """Crea una nota crédito"""
        # Similar a create_invoice_from_request pero con lógica específica de notas crédito
        pass
    
    async def create_debit_note(self, request_data: Dict[str, Any]) -> DebitNote:
        """Crea una nota débito"""
        # Similar a create_invoice_from_request pero con lógica específica de notas débito
        pass