"""Factura de laboratorio. No hay ruta a producción ni claves SOL reales."""

import base64
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED

import requests
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from lxml import etree as ET
from num2words import num2words
from signxml import XMLSigner, XMLVerifier

BETA = "https://e-beta.sunat.gob.pe/ol-ti-itcpfegem-beta/billService"
EMISOR = "20123456789"
EMPRESA = "KILLA TECNOLOGIA DEMO S.A.C."
UBL = "urn:oasis:names:specification:ubl:schema:xsd:"
NS = {
    None: UBL + "Invoice-2",
    "cac": UBL + "CommonAggregateComponents-2",
    "cbc": UBL + "CommonBasicComponents-2",
    "ext": UBL + "CommonExtensionComponents-2",
    "ds": "http://www.w3.org/2000/09/xmldsig#",
}
LIMA = timezone(timedelta(hours=-5))


def credencial():
    """Identidad efímera del laboratorio, sin exportar la clave privada."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    dn = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, EMPRESA),
            x509.NameAttribute(NameOID.SERIAL_NUMBER, EMISOR),
        ]
    )
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(dn)
        .issuer_name(dn)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=30))
        .sign(key, hashes.SHA256())
    )
    return key, cert


def nodo(parent, tag, value=None, **attrs):
    prefijo, nombre = tag.split(":") if ":" in tag else ("cbc", tag)
    el = ET.SubElement(parent, ET.QName(NS[prefijo], nombre), **attrs)
    if value is not None:
        el.text = str(value)
    return el


def monto(padre, tag, centimos):
    nodo(padre, tag, f"{Decimal(centimos) / 100:.2f}", currencyID="PEN")


def parte(doc, rol, ruc, nombre):
    party = nodo(nodo(doc, "cac:Accounting" + rol + "Party"), "cac:Party")
    nodo(nodo(party, "cac:PartyIdentification"), "ID", ruc, schemeID="6")
    legal = nodo(party, "cac:PartyLegalEntity")
    nodo(legal, "RegistrationName", nombre)
    if rol == "Supplier":
        addr = nodo(legal, "cac:RegistrationAddress")
        for k, v in [
            ("ID", "210101"),
            ("AddressTypeCode", "0000"),
            ("CityName", "PUNO"),
            ("CountrySubentity", "PUNO"),
            ("District", "PUNO"),
        ]:
            nodo(addr, k, v)
        nodo(nodo(addr, "cac:AddressLine"), "Line", "AV. DE PRUEBA 123")
        nodo(nodo(addr, "cac:Country"), "IdentificationCode", "PE")


def impuestos(padre, datos, detalle=False):
    tax = nodo(padre, "cac:TaxTotal")
    monto(tax, "TaxAmount", datos["igv"])
    sub = nodo(tax, "cac:TaxSubtotal")
    monto(sub, "TaxableAmount", datos["base"])
    monto(sub, "TaxAmount", datos["igv"])
    cat = nodo(sub, "cac:TaxCategory")
    if detalle:
        nodo(cat, "Percent", 18)
        nodo(cat, "TaxExemptionReasonCode", "10")
    scheme = nodo(cat, "cac:TaxScheme")
    nodo(scheme, "ID", "1000")
    nodo(scheme, "Name", "IGV")
    nodo(scheme, "TaxTypeCode", "VAT")


def factura(v, identidad):
    doc = ET.Element(ET.QName(NS[None], "Invoice"), nsmap=NS)
    ext = nodo(
        nodo(nodo(doc, "ext:UBLExtensions"), "ext:UBLExtension"), "ext:ExtensionContent"
    )
    nodo(ext, "ds:Signature", Id="placeholder")
    nodo(doc, "UBLVersionID", "2.1")
    nodo(doc, "CustomizationID", "2.0")
    nodo(doc, "ID", v["numero"])
    nodo(doc, "IssueDate", v["fecha"][:10])
    nodo(doc, "IssueTime", v["fecha"][11:19])
    nodo(doc, "DueDate", v["fecha"][:10])
    nodo(doc, "InvoiceTypeCode", "01", listID="0101")
    enteros, fraccion = divmod(v["total"], 100)
    letras = num2words(enteros, lang="es").upper()
    nodo(doc, "Note", f"{letras} CON {fraccion:02}/100 SOLES", languageLocaleID="1000")
    nodo(doc, "DocumentCurrencyCode", "PEN")
    sig = nodo(doc, "cac:Signature")
    nodo(sig, "ID", EMISOR)
    party = nodo(sig, "cac:SignatoryParty")
    nodo(nodo(party, "cac:PartyIdentification"), "ID", EMISOR)
    nodo(nodo(party, "cac:PartyName"), "Name", EMPRESA)
    ref = nodo(nodo(sig, "cac:DigitalSignatureAttachment"), "cac:ExternalReference")
    nodo(ref, "URI", "#FirmaKilla")
    parte(doc, "Supplier", EMISOR, EMPRESA)
    parte(doc, "Customer", v["cliente"]["ruc"], v["cliente"]["nombre"])
    terms = nodo(doc, "cac:PaymentTerms")
    nodo(terms, "ID", "FormaPago")
    nodo(terms, "PaymentMeansID", "Contado")
    impuestos(doc, v)
    totals = nodo(doc, "cac:LegalMonetaryTotal")
    monto(totals, "LineExtensionAmount", v["base"])
    monto(totals, "TaxInclusiveAmount", v["total"])
    monto(totals, "PayableAmount", v["total"])
    for i, p in enumerate(v["lineas"], 1):
        line = nodo(doc, "cac:InvoiceLine")
        nodo(line, "ID", i)
        nodo(line, "InvoicedQuantity", p["cantidad"], unitCode="NIU")
        monto(line, "LineExtensionAmount", p["base"])
        price = nodo(
            nodo(line, "cac:PricingReference"), "cac:AlternativeConditionPrice"
        )
        monto(price, "PriceAmount", p["precio"])
        nodo(price, "PriceTypeCode", "01")
        impuestos(line, p, True)
        item = nodo(line, "cac:Item")
        nodo(item, "Description", p["nombre"])
        nodo(nodo(item, "cac:SellersItemIdentification"), "ID", p["sku"])
        nodo(
            nodo(line, "cac:Price"),
            "PriceAmount",
            f"{Decimal(p['precio']) / 118:.10f}",
            currencyID="PEN",
        )
    key, cert = identidad
    firmado = XMLSigner(
        c14n_algorithm="http://www.w3.org/TR/2001/REC-xml-c14n-20010315"
    ).sign(doc, key=key, cert=[cert], exclude_c14n_transform_element=True)
    firmado.find(".//ds:Signature", NS).set("Id", "FirmaKilla")
    xml = ET.tostring(firmado, encoding="UTF-8", xml_declaration=True)
    XMLVerifier().verify(xml, x509_cert=cert)
    return xml


def empaquetar(nombre, xml):
    buf = BytesIO()
    with ZipFile(buf, "w", ZIP_DEFLATED) as z:
        z.writestr(nombre + ".xml", xml)
    return buf.getvalue()


def xml_constancia(blob):
    """Obtiene los bytes del XML recibido sin modificar el documento original."""
    with ZipFile(BytesIO(blob)) as z:
        files = [f for f in z.infolist() if not f.is_dir()]
        if (
            len(files) != 1
            or files[0].file_size > 2_000_000
            or not files[0].filename.lower().endswith(".xml")
        ):
            raise ValueError("Formato de CDR inesperado")
        return z.read(files[0])


def analizar(raw, numero):
    def leer(datos):
        return ET.fromstring(
            datos, ET.XMLParser(resolve_entities=False, no_network=True)
        )

    soap = leer(raw)
    fault = soap.find(".//{*}faultstring")
    if fault is not None:
        codigo = soap.findtext(".//{*}faultcode", default="SOAP")
        raise ValueError(f"{codigo} · {fault.text}"[:450])
    contenido = soap.findtext(".//{*}applicationResponse")
    if not contenido:
        raise ValueError("La respuesta SOAP no incluye una constancia.")
    blob = base64.b64decode("".join(contenido.split()), validate=True)
    cdr = leer(xml_constancia(blob))
    if cdr.findtext("{*}ReceiverParty/{*}PartyIdentification/{*}ID") != EMISOR:
        raise ValueError("Destinatario de la CDR incorrecto.")
    respuesta = cdr.find(".//{*}DocumentResponse/{*}Response")
    if respuesta is None or respuesta.findtext("{*}ReferenceID") != numero:
        raise ValueError("La CDR no corresponde a la factura.")
    codigo = respuesta.findtext("{*}ResponseCode", default="")
    if not codigo.isdigit():
        raise ValueError("CDR sin código válido")
    notas = [n.text for n in cdr.findall("{*}Note") if n.text]
    mensaje = " · ".join(
        [codigo, respuesta.findtext("{*}Description", default=""), *notas]
    )
    return ("Aceptada" if codigo == "0" else "Rechazada", mensaje, blob)


def enviar(nombre, xml):
    contenido = base64.b64encode(empaquetar(nombre, xml)).decode()
    sobre = f"""<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"
      xmlns:ser="http://service.sunat.gob.pe"
      xmlns:w="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd">
    <s:Header><w:Security><w:UsernameToken><w:Username>{EMISOR}MODDATOS</w:Username>
    <w:Password>MODDATOS</w:Password></w:UsernameToken></w:Security></s:Header>
    <s:Body><ser:sendBill><fileName>{nombre}.zip</fileName><contentFile>{contenido}</contentFile>
    </ser:sendBill></s:Body></s:Envelope>"""
    resp = requests.post(
        BETA,
        data=sobre.encode(),
        headers={
            "Content-Type": "text/xml; charset=utf-8",
            "SOAPAction": '"urn:sendBill"',
        },
        timeout=(6, 25),
        allow_redirects=False,
    )
    if len(resp.content) > 3_000_000:
        raise ValueError("Respuesta excesiva")
    try:
        return analizar(resp.content, nombre.split("-", 2)[2])
    except ET.XMLSyntaxError as exc:
        raise ValueError(
            f"HTTP {resp.status_code} · SUNAT no devolvió un XML legible."
        ) from exc


def contrato(xml):
    """Lee el contrato SOAP 1.1 sin seguir importaciones externas."""
    ns = {
        "w": "http://schemas.xmlsoap.org/wsdl/",
        "s": "http://schemas.xmlsoap.org/wsdl/soap/",
    }
    try:
        raiz = ET.fromstring(xml, ET.XMLParser(resolve_entities=False, no_network=True))
    except ET.XMLSyntaxError as exc:
        raise ValueError("SUNAT no devolvió un documento WSDL legible.") from exc
    puerto = raiz.find("w:service[@name='billService']/w:port", ns)
    direccion = None if puerto is None else puerto.find("s:address", ns)
    if direccion is None or direccion.get("location") not in {
        BETA,
        BETA.replace(".pe/", ".pe:443/"),
    }:
        raise ValueError("El WSDL no identifica el servicio Beta esperado.")
    binding = puerto.get("binding", "").split(":")[-1]
    operaciones = {}
    for b in raiz.findall("w:binding", ns):
        if b.get("name") != binding:
            continue
        for op in b.findall("w:operation", ns):
            soap = op.find("s:operation", ns)
            if soap is not None and op.get("name"):
                operaciones[op.get("name")] = soap.get("soapAction")
    if operaciones.get("sendBill") != "urn:sendBill":
        raise ValueError("No se encontró la acción SOAP de sendBill.")
    return {
        "servicio": "billService",
        "operaciones": sorted(operaciones),
        "accion": operaciones["sendBill"],
        "destino": BETA,
    }


def comprobar():
    """Única consulta GET al WSDL público. No envía datos de la caja."""
    try:
        with requests.get(
            BETA + "?wsdl", timeout=(5, 10), allow_redirects=False, stream=True
        ) as r:
            if r.status_code != 200:
                raise ValueError(f"El servicio WSDL devolvió HTTP {r.status_code}.")
            data = bytearray()
            for bloque in r.iter_content(16384):
                if len(data) + len(bloque) > 524288:
                    raise ValueError("El contrato excede el tamaño previsto.")
                data.extend(bloque)
            return dict(contrato(bytes(data)), http=r.status_code)
    except requests.RequestException as exc:
        raise ValueError(
            "No se pudo consultar SUNAT Beta. Revise la conexión y vuelva a intentarlo."
        ) from exc
