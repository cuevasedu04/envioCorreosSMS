"""
Utilidades de texto: lectura de la lista pegada desde Excel, normalización de
teléfonos (México), formato de nombres, plantillas y cálculo de segmentos SMS.
"""
from __future__ import annotations

import html
import re
import unicodedata

# ---------------------------------------------------------------------------
# Correo y teléfono
# ---------------------------------------------------------------------------
RE_CORREO = re.compile(r"^[A-Za-z0-9._%+\-']+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
RE_CORREO_EN_TEXTO = re.compile(r"[A-Za-z0-9._%+\-']+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


def limpiar_correo(valor: str) -> str:
    v = (valor or "").strip().strip("<>").strip()
    if v.lower().startswith("mailto:"):
        v = v[7:]
    return v.replace(" ", "").lower()


def correo_valido(valor: str) -> bool:
    return bool(valor) and bool(RE_CORREO.match(valor)) and ".." not in valor


def normalizar_telefono(valor: str) -> str | None:
    """
    Devuelve el teléfono en formato E.164 de México (+52 + 10 dígitos) o None.
    Acepta: 5512345678, 55 1234 5678, (55) 1234-5678, +52 55..., 52 55...,
    +52 1 55... (prefijo de celular antiguo) y 044/045 + 10 dígitos.
    """
    if valor is None:
        return None
    digitos = re.sub(r"\D", "", str(valor))
    # Excel a veces convierte el número en flotante: 5512345678.0
    if re.fullmatch(r"\d+\.0", str(valor).strip()):
        digitos = str(valor).strip()[:-2]
    if len(digitos) == 13 and digitos.startswith("044") or len(digitos) == 13 and digitos.startswith("045"):
        digitos = digitos[3:]
    if len(digitos) == 13 and digitos.startswith("521"):
        digitos = digitos[3:]
    elif len(digitos) == 12 and digitos.startswith("52"):
        digitos = digitos[2:]
    if len(digitos) != 10 or digitos[0] == "0":
        return None
    return "+52" + digitos


def formato_telefono(e164: str | None) -> str:
    """+525512345678 -> 55 1234 5678 (solo para mostrar)."""
    if not e164 or len(e164) != 13:
        return e164 or ""
    d = e164[3:]
    return f"{d[:2]} {d[2:6]} {d[6:]}"


def parece_telefono(valor: str) -> bool:
    v = (valor or "").strip()
    if not v or "@" in v:
        return False
    if re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]", v):
        return False
    return 10 <= len(re.sub(r"\D", "", v)) <= 13


# ---------------------------------------------------------------------------
# Nombres
# ---------------------------------------------------------------------------
_PARTICULAS = {"de", "del", "la", "las", "los", "y", "e", "da", "van", "von", "di"}


def formato_nombre(valor: str) -> str:
    """'JUAN DE LA CRUZ  pérez' -> 'Juan de la Cruz Pérez'."""
    palabras = re.sub(r"\s+", " ", (valor or "").strip()).split(" ")
    salida = []
    for i, p in enumerate(palabras):
        if not p:
            continue
        baja = p.lower()
        if i > 0 and baja in _PARTICULAS:
            salida.append(baja)
        else:
            # Respeta nombres compuestos con guion o apóstrofo
            salida.append("-".join(s[:1].upper() + s[1:] for s in baja.split("-")))
    return " ".join(salida)


def primer_nombre(nombre: str) -> str:
    partes = formato_nombre(nombre).split(" ")
    return partes[0] if partes and partes[0] else ""


# ---------------------------------------------------------------------------
# Lectura de lo pegado desde Excel
# ---------------------------------------------------------------------------
_ENCABEZADOS = ("nombre", "correo", "email", "e-mail", "mail", "telefono", "teléfono",
                "celular", "numero", "número", "tel", "movil", "móvil", "whatsapp")


def _es_encabezado(celdas: list[str]) -> bool:
    if any("@" in c for c in celdas) or any(parece_telefono(c) for c in celdas):
        return False
    texto = " ".join(celdas).lower()
    return any(h in texto for h in _ENCABEZADOS)


def _dividir_fila(linea: str) -> list[str]:
    if "\t" in linea:
        return [c.strip().strip('"').strip() for c in linea.split("\t")]
    for sep in (";", ","):
        if linea.count(sep) >= 2 or ("@" in linea and sep in linea):
            return [c.strip().strip('"').strip() for c in linea.split(sep)]
    # Sin separador: intenta separar correo y teléfono por espacios
    correo = RE_CORREO_EN_TEXTO.search(linea)
    resto = RE_CORREO_EN_TEXTO.sub(" ", linea) if correo else linea
    tel = re.search(r"\+?\d[\d\s\-().]{8,18}\d", resto)
    celdas = []
    if tel:
        celdas.append(tel.group(0))
        resto = resto.replace(tel.group(0), " ")
    if correo:
        celdas.append(correo.group(0))
    celdas.insert(0, resto.strip())
    return celdas


def leer_lista_pegada(texto: str) -> dict:
    """
    Interpreta texto copiado de Excel/Sheets. Cada fila se acomoda en
    nombre / correo / teléfono detectando el contenido de cada celda, así que
    el orden de las columnas no importa. Las celdas de texto restantes se unen
    como nombre (sirve si nombre y apellidos vienen en columnas separadas).
    """
    filas = []
    omitidas = 0
    encabezado_omitido = False
    lineas = [l for l in (texto or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    for n, linea in enumerate(lineas):
        if not linea.strip():
            continue
        celdas = [c for c in _dividir_fila(linea)]
        if not encabezado_omitido and not filas and _es_encabezado([c for c in celdas if c]):
            encabezado_omitido = True
            continue
        correo, tel_original, nombres = "", "", []
        for c in celdas:
            if not c:
                continue
            if not correo and "@" in c:
                correo = c
            elif not tel_original and parece_telefono(c):
                tel_original = c
            else:
                nombres.append(c)
        nombre = " ".join(nombres)
        if not (correo or tel_original or nombre):
            omitidas += 1
            continue
        correo_l = limpiar_correo(correo)
        tel = normalizar_telefono(tel_original) if tel_original else None
        filas.append({
            "nombre": formato_nombre(nombre),
            "correo": correo_l,
            "correo_ok": correo_valido(correo_l),
            "telefono": tel or "",
            "telefono_original": tel_original.strip(),
            "telefono_ok": tel is not None,
        })
    return {"filas": filas, "encabezado_omitido": encabezado_omitido, "omitidas": omitidas}


# ---------------------------------------------------------------------------
# Plantillas
# ---------------------------------------------------------------------------
VARIABLES = ("nombre", "primer_nombre", "correo", "telefono")


def valores_variables(dest: dict) -> dict:
    return {
        "nombre": dest.get("nombre", ""),
        "primer_nombre": primer_nombre(dest.get("nombre", "")),
        "correo": dest.get("correo", ""),
        "telefono": formato_telefono(dest.get("telefono", "")),
    }


def aplicar_plantilla(plantilla: str, dest: dict, escapar_html: bool = False) -> str:
    valores = valores_variables(dest)

    def reemplazo(m: re.Match) -> str:
        clave = m.group(1).strip().lower()
        if clave not in valores:
            return m.group(0)
        v = valores[clave]
        return html.escape(v) if escapar_html else v

    return re.sub(r"\{\s*([A-Za-z_]+)\s*\}", reemplazo, plantilla or "")


# ---------------------------------------------------------------------------
# SMS: acentos y segmentos
# ---------------------------------------------------------------------------
_GSM7 = set(
    "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?"
    "¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà"
)
_GSM7_EXT = set("^{}\\[~]|€")


def quitar_acentos(texto: str) -> str:
    """Quita acentos y diéresis pero conserva la ñ/Ñ (que sí cabe en GSM-7)."""
    salida = []
    for ch in texto:
        if ch in "ñÑ":
            salida.append(ch)
            continue
        base = unicodedata.normalize("NFKD", ch)
        base = "".join(c for c in base if not unicodedata.combining(c))
        salida.append(base)
    texto = "".join(salida)
    for a, b in (("“", '"'), ("”", '"'), ("‘", "'"), ("’", "'"), ("–", "-"), ("—", "-"), ("…", "..."), ("¨", "")):
        texto = texto.replace(a, b)
    return texto


def info_segmentos(texto: str) -> dict:
    if all(c in _GSM7 or c in _GSM7_EXT for c in texto):
        largo = sum(2 if c in _GSM7_EXT else 1 for c in texto)
        por = 160 if largo <= 160 else 153
        codificacion = "GSM-7"
    else:
        largo = len(texto.encode("utf-16-le")) // 2
        por = 70 if largo <= 70 else 67
        codificacion = "Unicode"
    segmentos = max(1, -(-largo // por))
    return {"caracteres": largo, "segmentos": segmentos, "codificacion": codificacion,
            "limite": 160 if codificacion == "GSM-7" else 70}
