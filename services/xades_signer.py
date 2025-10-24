import hashlib
import base64
from lxml import etree
from datetime import datetime
from typing import Optional
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography import x509
from models.signature import Certificate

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
            # Parsear el XML
            root = etree.fromstring(xml_content.encode('utf-8'))
            
            # Crear la firma digital
            signature_element = self._create_signature_element()
            
            # Agregar la firma a las extensiones UBL
            self._add_signature_to_extensions(root, signature_element)
            
            # Calcular y agregar digests
            self._calculate_digests(root, signature_element)
            
            # Firmar el documento
            self._calculate_signature_value(signature_element)
            
            return etree.tostring(root, encoding='utf-8', xml_declaration=True, pretty_print=True).decode('utf-8')
            
        except Exception as e:
            raise Exception(f"Error en firma XAdES: {str(e)}")
    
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
        
        # KeyInfo
        key_info = self._create_key_info()
        signature.append(key_info)
        
        # Object para XAdES
        signature_object = self._create_signature_object()
        signature.append(signature_object)
        
        return signature
    
    def _create_signed_info(self) -> etree.Element:
        """Crea el elemento SignedInfo"""
        signed_info = etree.Element('{http://www.w3.org/2000/09/xmldsig#}SignedInfo')
        
        # CanonicalizationMethod
        canonicalization = etree.SubElement(signed_info, '{http://www.w3.org/2000/09/xmldsig#}CanonicalizationMethod')
        canonicalization.set('Algorithm', 'http://www.w3.org/TR/2001/REC-xml-c14n-20010315')
        
        # SignatureMethod
        signature_method = etree.SubElement(signed_info, '{http://www.w3.org/2000/09/xmldsig#}SignatureMethod')
        signature_method.set('Algorithm', 'http://www.w3.org/2001/04/xmldsig-more#rsa-sha256')
        
        return signed_info
    
    def _create_key_info(self) -> etree.Element:
        """Crea el elemento KeyInfo con el certificado"""
        key_info = etree.Element('{http://www.w3.org/2000/09/xmldsig#}KeyInfo')
        
        x509_data = etree.SubElement(key_info, '{http://www.w3.org/2000/09/xmldsig#}X509Data')
        x509_certificate = etree.SubElement(x509_data, '{http://www.w3.org/2000/09/xmldsig#}X509Certificate')
        
        try:
            # Cargar certificado y extraer datos
            cert = x509.load_pem_x509_certificate(self.certificate.certificate_data.encode())
            cert_der = cert.public_bytes(serialization.Encoding.DER)
            cert_b64 = base64.b64encode(cert_der).decode('utf-8')
            x509_certificate.text = cert_b64
        except Exception as e:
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
        
        cert_digest = etree.SubElement(
            signing_certificate, 
            '{http://uri.etsi.org/01903/v1.3.2#}Cert'
        )
        
        cert_digest = etree.SubElement(cert_digest, '{http://uri.etsi.org/01903/v1.3.2#}CertDigest')
        
        digest_method = etree.SubElement(cert_digest, '{http://www.w3.org/2000/09/xmldsig#}DigestMethod')
        digest_method.set('Algorithm', 'http://www.w3.org/2000/09/xmldsig#sha1')
        
        digest_value = etree.SubElement(cert_digest, '{http://www.w3.org/2000/09/xmldsig#}DigestValue')
        
        try:
            # Calcular digest del certificado
            cert = x509.load_pem_x509_certificate(self.certificate.certificate_data.encode())
            cert_der = cert.public_bytes(serialization.Encoding.DER)
            cert_digest_value = hashlib.sha1(cert_der).digest()
            digest_value.text = base64.b64encode(cert_digest_value).decode('utf-8')
        except Exception as e:
            raise Exception(f"Error calculando digest del certificado: {str(e)}")
        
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
    
    def _calculate_digests(self, root: etree.Element, signature: etree.Element):
        """Calcula los digests del documento"""
        # Implementar cálculo de digests para las referencias
        pass
    
    def _calculate_signature_value(self, signature: etree.Element):
        """Calcula el valor de la firma"""
        # Implementar cálculo de la firma digital
        signature_value = signature.find('{http://www.w3.org/2000/09/xmldsig#}SignatureValue')
        signature_value.text = 'SIGNATURE_PLACEHOLDER'  # En producción, calcular realmente