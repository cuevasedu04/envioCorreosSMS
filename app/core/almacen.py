"""
Persistencia: configuración, plantillas, sesión (lista y estados) y bitácora CSV.

- Datos internos:  %LOCALAPPDATA%\\EnvioCorreosSMS
- Bitácoras:       Documentos\\Envio Correos y SMS\\Bitacoras  (visibles para el usuario)
"""
from __future__ import annotations

import csv
import json
import os
import threading
from datetime import datetime
from pathlib import Path

APP_NOMBRE = "EnvioCorreosSMS"


def _documentos() -> Path:
    try:
        import ctypes
        from ctypes import wintypes
        buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        # CSIDL_PERSONAL = 5 (Documentos, respeta OneDrive/redirecciones)
        ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf)
        if buf.value:
            return Path(buf.value)
    except Exception:
        pass
    return Path.home() / "Documents"


DIR_DATOS = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / APP_NOMBRE
DIR_ADJUNTOS = DIR_DATOS / "adjuntos"
DIR_SALIDA = _documentos() / "Envio Correos y SMS"
DIR_BITACORAS = DIR_SALIDA / "Bitacoras"

ARCH_CONFIG = DIR_DATOS / "config.json"
ARCH_PLANTILLAS = DIR_DATOS / "plantillas.json"
ARCH_SESION = DIR_DATOS / "sesion.json"

for _d in (DIR_DATOS, DIR_ADJUNTOS):
    _d.mkdir(parents=True, exist_ok=True)

CONFIG_DEFECTO = {
    # Correo
    "correo_modo": "compartido",          # "compartido" | "propia"
    "correo_buzon": "",                   # buzón compartido (nombre o dirección)
    "correo_cuenta": "",                  # cuenta propia (SMTP) — vacío = predeterminada
    "correo_pausa_min": 2,
    "correo_pausa_max": 4,
    "correo_lote": 50,
    "correo_pausa_lote": 30,
    # SMS
    "sms_numero": "",                     # número del chip (informativo)
    "sms_modo": "usb",                    # "usb" | "wifi"
    "sms_ip": "",
    "sms_puerto": 8080,
    "sms_usuario": "sms",
    "sms_contrasena": "",
    "sms_sim": 0,                         # 0 = la predeterminada del celular
    "sms_pausa_min": 10,
    "sms_pausa_max": 20,
    "sms_lote": 100,
    "sms_pausa_lote": 300,
    "sms_horario": True,
    "sms_hora_inicio": "09:00",
    "sms_hora_fin": "20:00",
    "sms_quitar_acentos": True,
    # Pruebas
    "prueba_correo": "",
    "prueba_telefono": "",
    # Último mensaje usado
    "msg_asunto": "",
    "msg_html": "",
    "msg_sms": "",
}


def _leer_json(ruta: Path, defecto):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return defecto


def _escribir_json(ruta: Path, datos) -> None:
    tmp = ruta.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    os.replace(tmp, ruta)


class Almacen:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        cfg = _leer_json(ARCH_CONFIG, {})
        self.config = {**CONFIG_DEFECTO, **{k: v for k, v in cfg.items() if k in CONFIG_DEFECTO}}
        self.plantillas: list[dict] = _leer_json(ARCH_PLANTILLAS, None) or plantillas_iniciales()
        ses = _leer_json(ARCH_SESION, {})
        self.destinatarios: list[dict] = ses.get("destinatarios", [])
        self.adjuntos: list[dict] = [a for a in ses.get("adjuntos", []) if Path(a.get("ruta", "")).is_file()]
        self.siguiente_id = max([d["id"] for d in self.destinatarios] + [0]) + 1

    # -- configuración -------------------------------------------------------
    def guardar_config(self, cambios: dict) -> dict:
        with self._lock:
            for k, v in cambios.items():
                if k in CONFIG_DEFECTO:
                    self.config[k] = v
            _escribir_json(ARCH_CONFIG, self.config)
            return self.config

    def guardar_plantillas(self) -> None:
        with self._lock:
            _escribir_json(ARCH_PLANTILLAS, self.plantillas)

    def guardar_sesion(self) -> None:
        with self._lock:
            _escribir_json(ARCH_SESION, {"destinatarios": self.destinatarios, "adjuntos": self.adjuntos})

    # -- bitácora --------------------------------------------------------------
    def bitacora(self, canal: str, dest: dict, estado: str, detalle: str = "", referencia: str = "") -> None:
        with self._lock:
            DIR_BITACORAS.mkdir(parents=True, exist_ok=True)
            ruta = DIR_BITACORAS / f"Bitacora_{datetime.now():%Y-%m-%d}.csv"
            nuevo = not ruta.exists()
            try:
                with open(ruta, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
                    w = csv.writer(f)
                    if nuevo:
                        w.writerow(["Fecha y hora", "Canal", "Nombre", "Destino", "Estado", "Detalle", "Referencia"])
                    destino = dest.get("correo") if canal == "Correo" else dest.get("telefono")
                    w.writerow([f"{datetime.now():%Y-%m-%d %H:%M:%S}", canal, dest.get("nombre", ""),
                                destino, estado, detalle, referencia])
            except PermissionError:
                # El archivo está abierto en Excel: se escribe en uno alterno
                alterno = DIR_BITACORAS / f"Bitacora_{datetime.now():%Y-%m-%d}_alterna.csv"
                with open(alterno, "a", newline="", encoding="utf-8-sig") as f:
                    destino = dest.get("correo") if canal == "Correo" else dest.get("telefono")
                    csv.writer(f).writerow([f"{datetime.now():%Y-%m-%d %H:%M:%S}", canal, dest.get("nombre", ""),
                                            destino, estado, detalle, referencia])

    def exportar_resultados(self) -> Path:
        with self._lock:
            DIR_SALIDA.mkdir(parents=True, exist_ok=True)
            ruta = DIR_SALIDA / f"Resultados_{datetime.now():%Y-%m-%d_%H%M}.csv"
            with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f)
                w.writerow(["Nombre", "Correo", "Teléfono", "Estado correo", "Detalle correo", "Fecha correo",
                            "Estado SMS", "Detalle SMS", "Fecha SMS"])
                for d in self.destinatarios:
                    w.writerow([d["nombre"], d["correo"], d["telefono"] or d.get("telefono_original", ""),
                                ETIQUETAS.get(d["correo_estado"], d["correo_estado"]), d.get("correo_detalle", ""),
                                d.get("correo_fecha", ""),
                                ETIQUETAS.get(d["sms_estado"], d["sms_estado"]), d.get("sms_detalle", ""),
                                d.get("sms_fecha", "")])
            return ruta


ETIQUETAS = {
    "pendiente": "Pendiente", "en_cola": "En cola", "enviando": "Enviando", "enviado": "Enviado",
    "entregado": "Entregado", "error": "Error", "omitido": "Omitido", "invalido": "Dato inválido",
}


def plantillas_iniciales() -> list[dict]:
    return [
        {
            "id": "bienvenida",
            "nombre": "Aviso general",
            "asunto": "Proceso de contratación — información importante",
            "html": (
                "<p>Hola {nombre}:</p>"
                "<p>Te escribimos con relación a tu proceso de contratación. "
                "Por favor revisa la siguiente información.</p>"
                "<p>[Escribe aquí el detalle del aviso]</p>"
                "<p>Saludos cordiales.</p>"
            ),
            "sms": "Hola {primer_nombre}, te enviamos un correo sobre tu proceso de contratacion. Por favor revisalo.",
        },
        {
            "id": "pendientes",
            "nombre": "Documentos pendientes",
            "asunto": "Documentación pendiente — proceso de contratación",
            "html": (
                "<p>Hola {nombre}:</p>"
                "<p>Te recordamos que aún tienes <b>documentos pendientes</b> por entregar en el formulario "
                "de registro. Te pedimos completarlos a la brevedad para continuar con tu proceso.</p>"
                "<p>Saludos cordiales.</p>"
            ),
            "sms": "Hola {primer_nombre}, aun tienes documentos pendientes para tu contratacion. Revisa tu correo para mas detalles.",
        },
    ]
