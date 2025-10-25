import hashlib
import base64
from lxml import etree
from datetime import datetime
from typing import Optional
import logging
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography import x509
from cryptography.hazmat.backends import default_backend
from OpenSSL.crypto import load_pkcs12

from models.signature import Certificate

logger = logging.getLogger(__name__)

class XAdESSigner:
    """
    Servicio para firma digital XAdES EPES para facturación DIAN
    """
    
    def __init__(self, certificate: Certificate):
        self.certificate = certificate
        self.namespaces = {
            'ds': 'http://www.w3.org/2000/09/xmldsig#',
            'xades': 'http://uri.etsi.org/01903/v1.3.2#',
            'ext': 'urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2',
            'cac': 'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2',
            'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2'
        }
    
    def sign_xml(self, xml_content: str) -> str:
        """Firma un documento XML con XAdES EPES"""
        try:
            logger.info("Iniciando proceso de firma XAdES")
            
            # Parsear el XML
            root = etree.fromstring(xml_content.encode('utf-8'))
            
            # Crear la firma digital
            signature_element = self._create_signature_element()
            
            # Agregar la firma a las extensiones UBL
            self._add_signature_to_extensions(root, signature_element)
            
            # === PARTE CRÍTICA: CALCULAR DIGESTS Y FIRMA REAL ===
            self._calculate_and_set_digests(root, signature_element)
            self._calculate_and_set_signature_value(signature_element)
            # === FIN PARTE CRÍTICA ===
            
            signed_xml = etree.tostring(root, encoding='utf-8', xml_declaration=True, pretty_print=True).decode('utf-8')
            
            logger.info("XML firmado exitosamente con XAdES")
            return signed_xml
            
        except Exception as e:
            logger.error(f"Error en firma XAdES: {str(e)}")
            raise
    
    def _create_signature_element(self) -> etree.Element:
        """Crea el elemento Signature con la estructura XAdES"""
        signature = etree.Element('{http://www.w3.org/2000/09/xmldsig#}Signature')
        signature.set('Id', 'Signature')
        
        # SignedInfo
        signed_info = self._create_signed_info()
        signature.append(signed_info)
        
        # SignatureValue (se calculará después)
        signature_value = etree.SubElement(signature, '{http://www.w3.org/2000/09/xmldsig#}SignatureValue')
        signature_value.set('Id', 'SignatureValue')
        signature_value.text = ''  # Se llenará después
        
        # KeyInfo
        key_info = self._create_key_info()
        signature.append(key_info)
        
        # Object para XAdES
        signature_object = self._create_signature_object()
        signature.append(signature_object)
        
        return signature
    
    def _create_signed_info(self) -> etree.Element:
        """Crea el elemento SignedInfo con referencias"""
        signed_info = etree.Element('{http://www.w3.org/2000/09/xmldsig#}SignedInfo')
        
        # CanonicalizationMethod
        canonicalization = etree.SubElement(signed_info, '{http://www.w3.org/2000/09/xmldsig#}CanonicalizationMethod')
        canonicalization.set('Algorithm', 'http://www.w3.org/TR/2001/REC-xml-c14n-20010315')
        
        # SignatureMethod
        signature_method = etree.SubElement(signed_info, '{http://www.w3.org/2000/09/xmldsig#}SignatureMethod')
        signature_method.set('Algorithm', 'http://www.w3.org/2001/04/xmldsig-more#rsa-sha256')
        
        # Referencia para el documento completo (enveloped signature)
        reference1 = etree.SubElement(signed_info, '{http://www.w3.org/2000/09/xmldsig#}Reference')
        reference1.set('URI', '')
        
        transforms1 = etree.SubElement(reference1, '{http://www.w3.org/2000/09/xmldsig#}Transforms')
        transform1 = etree.SubElement(transforms1, '{http://www.w3.org/2000/09/xmldsig#}Transform')
        transform1.set('Algorithm', 'http://www.w3.org/2000/09/xmldsig#enveloped-signature')
        
        digest_method1 = etree.SubElement(reference1, '{http://www.w3.org/2000/09/xmldsig#}DigestMethod')
        digest_method1.set('Algorithm', 'http://www.w3.org/2000/09/xmldsig#sha1')
        
        digest_value1 = etree.SubElement(reference1, '{http://www.w3.org/2000/09/xmldsig#}DigestValue')
        digest_value1.text = ''  # Se calculará después
        
        # Referencia para las propiedades firmadas
        reference2 = etree.SubElement(signed_info, '{http://www.w3.org/2000/09/xmldsig#}Reference')
        reference2.set('URI', '#SignedProperties')
        reference2.set('Type', 'http://uri.etsi.org/01903#SignedProperties')
        
        digest_method2 = etree.SubElement(reference2, '{http://www.w3.org/2000/09/xmldsig#}DigestMethod')
        digest_method2.set('Algorithm', 'http://www.w3.org/2000/09/xmldsig#sha1')
        
        digest_value2 = etree.SubElement(reference2, '{http://www.w3.org/2000/09/xmldsig#}DigestValue')
        digest_value2.text = ''  # Se calculará después
        
        return signed_info
    
    def _create_key_info(self) -> etree.Element:
        """Crea el elemento KeyInfo con el certificado"""
        key_info = etree.Element('{http://www.w3.org/2000/09/xmldsig#}KeyInfo')
        
        x509_data = etree.SubElement(key_info, '{http://www.w3.org/2000/09/xmldsig#}X509Data')
        x509_certificate = etree.SubElement(x509_data, '{http://www.w3.org/2000/09/xmldsig#}X509Certificate')
        
        try:
            # Cargar certificado y extraer datos
            if self.certificate.certificate_data.startswith('---'):
                # Certificado PEM
                cert = x509.load_pem_x509_certificate(
                    self.certificate.certificate_data.encode(), 
                    default_backend()
                )
            else:
                # Certificado DER en base64
                cert_der = base64.b64decode(self.certificate.certificate_data)
                cert = x509.load_der_x509_certificate(cert_der, default_backend())
            
            cert_der = cert.public_bytes(serialization.Encoding.DER)
            cert_b64 = base64.b64encode(cert_der).decode('utf-8')
            x509_certificate.text = cert_b64
            
        except Exception as e:
            logger.error(f"Error cargando certificado: {str(e)}")
            raise Exception(f"Error cargando certificado: {str(e)}")
        
        return key_info
    
    def _create_signature_object(self) -> etree.Element:
        """Crea el elemento Object con SignedProperties XAdES"""
        signature_object = etree.Element('{http://www.w3.org/2000/09/xmldsig#}Object')
        
        qualifying_properties = etree.SubElement(
            signature_object, 
            '{http://uri.etsi.org/01903/v1.3.2#}QualifyingProperties'
        )
        qualifying_properties.set('Target', '#Signature')
        
        signed_properties = etree.SubElement(
            qualifying_properties, 
            '{http://uri.etsi.org/01903/v1.3.2#}SignedProperties'
        )
        signed_properties.set('Id', 'SignedProperties')
        
        # SignedSignatureProperties
        signed_signature_props = etree.SubElement(
            signed_properties, 
            '{http://uri.etsi.org/01903/v1.3.2#}SignedSignatureProperties'
        )
        
        # SigningTime
        signing_time = etree.SubElement(
            signed_signature_props, 
            '{http://uri.etsi.org/01903/v1.3.2#}SigningTime'
        )
        signing_time.text = datetime.now().isoformat()
        
        # SigningCertificate
        signing_certificate = etree.SubElement(
            signed_signature_props, 
            '{http://uri.etsi.org/01903/v1.3.2#}SigningCertificate'
        )
        
        cert = etree.SubElement(
            signing_certificate, 
            '{http://uri.etsi.org/01903/v1.3.2#}Cert'
        )
        
        cert_digest = etree.SubElement(cert, '{http://uri.etsi.org/01903/v1.3.2#}CertDigest')
        
        digest_method = etree.SubElement(cert_digest, '{http://www.w3.org/2000/09/xmldsig#}DigestMethod')
        digest_method.set('Algorithm', 'http://www.w3.org/2000/09/xmldsig#sha1')
        
        digest_value = etree.SubElement(cert_digest, '{http://www.w3.org/2000/09/xmldsig#}DigestValue')
        
        try:
            # Calcular digest del certificado
            if self.certificate.certificate_data.startswith('---'):
                cert_obj = x509.load_pem_x509_certificate(
                    self.certificate.certificate_data.encode(), 
                    default_backend()
                )
            else:
                cert_der = base64.b64decode(self.certificate.certificate_data)
                cert_obj = x509.load_der_x509_certificate(cert_der, default_backend())
            
            cert_der = cert_obj.public_bytes(serialization.Encoding.DER)
            cert_digest_value = hashlib.sha1(cert_der).digest()
            digest_value.text = base64.b64encode(cert_digest_value).decode('utf-8')
            
        except Exception as e:
            logger.error(f"Error calculando digest del certificado: {str(e)}")
            raise
        
        # IssuerSerial
        issuer_serial = etree.SubElement(cert, '{http://uri.etsi.org/01903/v1.3.2#}IssuerSerial')
        x509_issuer_name = etree.SubElement(issuer_serial, '{http://www.w3.org/2000/09/xmldsig#}X509IssuerName')
        x509_serial_number = etree.SubElement(issuer_serial, '{http://www.w3.org/2000/09/xmldsig#}X509SerialNumber')
        
        try:
            if self.certificate.certificate_data.startswith('---'):
                cert_obj = x509.load_pem_x509_certificate(
                    self.certificate.certificate_data.encode(), 
                    default_backend()
                )
            else:
                cert_der = base64.b64decode(self.certificate.certificate_data)
                cert_obj = x509.load_der_x509_certificate(cert_der, default_backend())
            
            x509_issuer_name.text = cert_obj.issuer.rfc4514_string()
            x509_serial_number.text = str(cert_obj.serial_number)
            
        except Exception as e:
            logger.error(f"Error obteniendo issuer/serial: {str(e)}")
            x509_issuer_name.text = 'CN=AC DIAN, O=Direccion de Impuestos y Aduanas Nacionales, C=CO'
            x509_serial_number.text = '123456789'
        
        # SignaturePolicyIdentifier
        signature_policy = etree.SubElement(
            signed_signature_props, 
            '{http://uri.etsi.org/01903/v1.3.2#}SignaturePolicyIdentifier'
        )
        
        signature_policy_implied = etree.SubElement(
            signature_policy, 
            '{http://uri.etsi.org/01903/v1.3.2#}SignaturePolicyId'
        )
        
        sig_policy_id = etree.SubElement(
            signature_policy_implied, 
            '{http://uri.etsi.org/01903/v1.3.2#}SigPolicyId'
        )
        
        identifier = etree.SubElement(sig_policy_id, '{http://uri.etsi.org/01903/v1.3.2#}Identifier')
        identifier.text = 'https://facturaelectronica.dian.gov.co/politicadefirma/v2/politicadefirmav2.pdf'
        
        sig_policy_hash = etree.SubElement(
            signature_policy_implied, 
            '{http://uri.etsi.org/01903/v1.3.2#}SigPolicyHash'
        )
        
        digest_method_policy = etree.SubElement(sig_policy_hash, '{http://www.w3.org/2000/09/xmldsig#}DigestMethod')
        digest_method_policy.set('Algorithm', 'http://www.w3.org/2000/09/xmldsig#sha256')
        
        digest_value_policy = etree.SubElement(sig_policy_hash, '{http://www.w3.org/2000/09/xmldsig#}DigestValue')
        digest_value_policy.text = 'Ohixl6upD6av8N7pEvDABhEL6hM='
        
        # SignerRole
        signer_role = etree.SubElement(
            signed_signature_props, 
            '{http://uri.etsi.org/01903/v1.3.2#}SignerRole'
        )
        
        claimed_roles = etree.SubElement(signer_role, '{http://uri.etsi.org/01903/v1.3.2#}ClaimedRoles')
        claimed_role = etree.SubElement(claimed_roles, '{http://uri.etsi.org/01903/v1.3.2#}ClaimedRole')
        claimed_role.text = 'supplier'
        
        return signature_object
    
    def _add_signature_to_extensions(self, root: etree.Element, signature: etree.Element):
        """Agrega la firma a las extensiones UBL"""
        # Buscar o crear UBLExtensions
        extensions = root.find('{urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2}UBLExtensions')
        if extensions is None:
            extensions = etree.SubElement(root, '{urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2}UBLExtensions')
        
        # Crear UBLExtension para la firma
        extension = etree.SubElement(extensions, '{urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2}UBLExtension')
        extension.append(signature)
    
    # === PARTE CRÍTICA - FIRMA REAL ===
    
    def _calculate_and_set_digests(self, root: etree.Element, signature: etree.Element):
        """Calcula y establece los digests del documento y propiedades firmadas"""
        try:
            logger.info("Calculando digests para firma...")
            
            # Obtener referencias
            signed_info = signature.find('{http://www.w3.org/2000/09/xmldsig#}SignedInfo')
            references = signed_info.findall('{http://www.w3.org/2000/09/xmldsig#}Reference')
            
            # Referencia 1: Documento completo (enveloped signature)
            ref1 = references[0]
            digest_value1 = ref1.find('{http://www.w3.org/2000/09/xmldsig#}DigestValue')
            
            # Calcular digest del documento (excluyendo la firma)
            doc_digest = self._calculate_document_digest(root)
            digest_value1.text = doc_digest
            
            # Referencia 2: Propiedades firmadas
            ref2 = references[1]
            digest_value2 = ref2.find('{http://www.w3.org/2000/09/xmldsig#}DigestValue')
            
            # Calcular digest de las propiedades firmadas
            signed_props_digest = self._calculate_signed_properties_digest(signature)
            digest_value2.text = signed_props_digest
            
            logger.info("Digests calculados exitosamente")
            
        except Exception as e:
            logger.error(f"Error calculando digests: {str(e)}")
            raise
    
    def _calculate_document_digest(self, root: etree.Element) -> str:
        """Calcula el digest del documento (excluyendo la firma)"""
        try:
            # Crear una copia del documento sin la firma
            doc_copy = etree.fromstring(etree.tostring(root))
            
            # Remover la firma si existe
            extensions = doc_copy.find('{urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2}UBLExtensions')
            if extensions:
                # Buscar y remover la extensión de firma
                for extension in extensions:
                    if extension.find('{http://www.w3.org/2000/09/xmldsig#}Signature') is not None:
                        extensions.remove(extension)
                        break
            
            # Canonicalizar y calcular digest
            doc_canonical = etree.tostring(doc_copy, method='c14n')
            digest = hashlib.sha1(doc_canonical).digest()
            return base64.b64encode(digest).decode('utf-8')
            
        except Exception as e:
            logger.error(f"Error calculando digest del documento: {str(e)}")
            raise
    
    def _calculate_signed_properties_digest(self, signature: etree.Element) -> str:
        """Calcula el digest de las propiedades firmadas"""
        try:
            # Obtener elemento SignedProperties
            signed_props = signature.find('.//{http://uri.etsi.org/01903/v1.3.2#}SignedProperties')
            if signed_props is None:
                raise Exception("No se encontraron SignedProperties")
            
            # Canonicalizar y calcular digest
            props_canonical = etree.tostring(signed_props, method='c14n')
            digest = hashlib.sha1(props_canonical).digest()
            return base64.b64encode(digest).decode('utf-8')
            
        except Exception as e:
            logger.error(f"Error calculando digest de propiedades: {str(e)}")
            raise
    
    def _calculate_and_set_signature_value(self, signature: etree.Element):
        """Calcula y establece el valor REAL de la firma"""
        try:
            logger.info("Calculando valor de firma...")
            
            # Obtener elemento SignedInfo
            signed_info = signature.find('{http://www.w3.org/2000/09/xmldsig#}SignedInfo')
            if signed_info is None:
                raise Exception("No se encontró SignedInfo")
            
            # Canonicalizar SignedInfo
            signed_info_canonical = etree.tostring(signed_info, method='c14n')
            
            # Obtener la clave privada
            private_key = self._get_private_key()
            
            # Firmar con la clave privada
            signature_value_bytes = private_key.sign(
                signed_info_canonical,
                padding.PKCS1v15(),
                hashes.SHA256()
            )
            
            # Codificar en Base64
            signature_b64 = base64.b64encode(signature_value_bytes).decode('utf-8')
            
            # Establecer el valor en el XML
            signature_value_elem = signature.find('{http://www.w3.org/2000/09/xmldsig#}SignatureValue')
            signature_value_elem.text = signature_b64
            
            logger.info("Firma calculada exitosamente")
            
        except Exception as e:
            logger.error(f"Error calculando firma: {str(e)}")
            raise
    
    def _get_private_key(self):
        """Obtiene la clave privada del certificado"""
        try:
            # Si ya tenemos la private key separada
            if self.certificate.private_key:
                return serialization.load_pem_private_key(
                    self.certificate.private_key.encode(),
                    password=self.certificate.password.encode() if self.certificate.password else None,
                    backend=default_backend()
                )
            
            # Si es un archivo .p12 (PKCS12)
            if hasattr(self.certificate, 'pkcs12_data'):
                p12 = load_pkcs12(
                    self.certificate.pkcs12_data,
                    self.certificate.password.encode() if self.certificate.password else None
                )
                return p12.get_privatekey().to_cryptography_key()
            
            # Intentar cargar desde certificate_data si es PEM con private key
            if self.certificate.certificate_data and 'PRIVATE KEY' in self.certificate.certificate_data:
                return serialization.load_pem_private_key(
                    self.certificate.certificate_data.encode(),
                    password=self.certificate.password.encode() if self.certificate.password else None,
                    backend=default_backend()
                )
            
            raise Exception("No se pudo obtener la clave privada. Verifique el certificado.")
            
        except Exception as e:
            logger.error(f"Error obteniendo private key: {str(e)}")
            raise Exception(f"Error obteniendo clave privada: {str(e)}")
    
    # === FIN PARTE CRÍTICA ===