"""Lectura de la ficha pública visible. No se envía tráfico web desde Flask."""

import re
import secrets
import unicodedata
from itsdangerous import BadData, URLSafeSerializer
import padron

PORTAL = (
    "https://e-consultaruc.sunat.gob.pe/cl-ti-itmrconsruc/FrameCriterioBusquedaWeb.jsp"
)
# La constancia efímera evita cambios de datos entre la revisión y la venta.
# No autentica la procedencia del texto pegado por un operador.
recibos = URLSafeSerializer(secrets.token_bytes(32), salt="killa-comparacion")
CAMPOS = ("nombre", "estado", "condicion")
ETIQUETAS = {"nombre": "Razón social", "estado": "Estado", "condicion": "Condición"}


def normalizar(s):
    return " ".join(unicodedata.normalize("NFC", s).upper().split())


def extraer(texto, ruc):
    if not padron.valido(ruc):
        raise ValueError("Ingresa un RUC 20 válido.")
    if not isinstance(texto, str) or not 30 <= len(texto) <= 14000:
        raise ValueError(
            "Copia solo la ficha pública, desde Número de RUC hasta Condición."
        )
    s = normalizar(texto)
    # Se exige una única ficha. Las etiquetas importan, su distribución en líneas no.
    cab = re.findall(r"(?:N[ÚU]MERO (?:DE )?|N[°º.] ?)?\bRUC\s*:?\s*(\d{11})\b", s)
    if len(cab) != 1:
        raise ValueError("Incluye una sola ficha con el campo Número de RUC.")
    if cab[0] != ruc:
        raise ValueError(
            "La ficha corresponde a otro RUC. Revisa el número consultado."
        )
    resto = s.split(ruc, 1)[1]
    nombre = re.match(
        r"\s*(?:[-–—:]\s*)?(?:RAZ[ÓO]N SOCIAL\s*:\s*)?(.{1,240}?)\s+"
        r"(?=(?:TIPO (?:DE )?CONTRIBUYENTE|NOMBRE COMERCIAL|ESTADO (?:DEL )?CONTRIBUYENTE)\s*:)",
        resto,
    )
    estados = re.findall(
        r"\bESTADO (?:DEL )?CONTRIBUYENTE\s*:\s*(.{1,60}?)\s+"
        r"(?=(?:FECHA DE BAJA|CONDICI[ÓO]N (?:DEL )?CONTRIBUYENTE)\s*:)",
        resto,
    )
    condiciones = re.findall(
        r"\bCONDICI[ÓO]N (?:DEL )?CONTRIBUYENTE\s*:\s*(.{1,55}?)"
        r"(?=\s+(?:DOMICILIO FISCAL|DIRECCI[ÓO]N (?:DEL )?DOMICILIO FISCAL|SISTEMA DE EMISI[ÓO]N[^:]{0,30})\s*:|$)",
        resto,
    )
    if not nombre or len(estados) != 1 or len(condiciones) != 1:
        raise ValueError(
            "No se reconocen la razón social, el estado y la condición. Copia las etiquetas y los valores de una ficha completa."
        )
    fila = dict(
        ruc=ruc, nombre=nombre.group(1), estado=estados[0], condicion=condiciones[0]
    )
    if any(not v.isprintable() or "<" in v or ">" in v for v in fila.values()):
        raise ValueError("Utiliza únicamente texto visible de la ficha.")
    return fila


def validar_fila(local, ficha):
    return [c for c in CAMPOS if normalizar(local[c]) != normalizar(ficha[c])]


def comparar(ruc, texto, canal, fecha):
    if canal not in ("extension", "pegado"):
        raise ValueError("Canal desconocido.")
    ficha = extraer(texto, ruc)
    try:
        local = padron.buscar(ruc)
    except ValueError:
        local = None
    cambios = validar_fila(local, ficha) if local else list(CAMPOS)
    resultado = dict(
        local=local,
        ficha=ficha,
        corte=padron.indice()[1]["fecha"],
        canal=canal,
        fecha=fecha,
        diferencias=cambios,
        pase=None,
    )
    if (
        local
        and not cambios
        and local["estado"] == "ACTIVO"
        and local["condicion"] == "HABIDO"
    ):
        resultado["pase"] = recibos.dumps(
            dict(ficha=ficha, canal=canal, fecha=fecha, corte=resultado["corte"])
        )
    return resultado


def procedencia(cliente, pase):
    corte = padron.indice()[1]["fecha"]
    if pase is None:
        return dict(canal="local", corte=corte)
    if not isinstance(pase, str) or len(pase) > 3000:
        raise ValueError("Repite la comparación de la ficha.")
    try:
        datos = recibos.loads(pase)
    except BadData as exc:
        raise ValueError(
            "Comparación inválida o de otra sesión. Repite la consulta."
        ) from exc
    ficha = datos.pop("ficha")
    if (
        cliente["ruc"] != ficha["ruc"]
        or datos["corte"] != corte
        or validar_fila(cliente, ficha)
    ):
        raise ValueError("El RUC o el padrón cambió. Repite la consulta.")
    return datos
