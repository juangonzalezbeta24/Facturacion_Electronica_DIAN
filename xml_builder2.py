from lxml import etree

# Declaración completa de namespaces exigidos por DIAN (Tabla 5.3.1)
NSMAP = {
    None: "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",  # namespace por defecto
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "ext": "urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2",
    "sts": "dian:gov:co:facturaelectronica:Structures-2-1",
    "xades": "http://uri.etsi.org/01903/v1.3.2#",
    "xades141": "http://uri.etsi.org/01903/v1.4.1#",
    "ds": "http://www.w3.org/2000/09/xmldsig#",
}

# === Atajos para los namespaces
EXT = NSMAP["ext"]   
STS = NSMAP["sts"]
DS  = NSMAP["ds"]

# FAA01 → Crear raíz <Invoice>
invoice = etree.Element("Invoice", nsmap=NSMAP)

# FAA02 → Crear <ext:UBLExtensions> obligatorio usando QName
ublext = etree.SubElement(invoice, etree.QName(EXT, "UBLExtensions"))
# FAB01 → Crear <ext:UBLExtension>---DEBE EXISTIR DOS EN TODO EL XML POR CARDINALIDAD OC: 2..N
ext1 = etree.SubElement(ublext, etree.QName(EXT, "UBLExtension"))
# FAB02
ext1_content = etree.SubElement(ext1, etree.QName(EXT, "ExtensionContent"))

print(etree.tostring(invoice, pretty_print=True, encoding="utf-8").decode())
