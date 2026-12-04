"""
Servidor HTTP local (solo 127.0.0.1) que sirve la interfaz y la API JSON.
"""
from __future__ import annotations

import base64
import json
import mimetypes
import os
import re
import sys
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import outlook
from .almacen import DIR_ADJUNTOS, DIR_BITACORAS, DIR_SALIDA, Almacen
from .envio import Motor, render_correo, render_sms
from .sms import ErrorPasarela, Pasarela, tiene_adb
from .textos import correo_valido, info_segmentos, leer_lista_pegada, normalizar_telefono

VERSION = "1.0.0"


def dir_web() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS")) / "web"
    return Path(__file__).resolve().parents[1] / "web"


class App:
    """Estado compartido por las peticiones."""

    def __init__(self) -> None:
        self.alm = Almacen()
        self.motor = Motor(self.alm)
        self.ultimo_latido = 0.0
        self.al_salir = None  # callback para cerrar la ventana

    # -- destinatarios --------------------------------------------------------
    def nuevo_dest(self, fila: dict) -> dict:
        d = {"id": self.alm.siguiente_id, "sel": True, **fila,
             "correo_estado": "pendiente", "correo_detalle": "", "correo_fecha": "",
             "sms_estado": "pendiente", "sms_detalle": "", "sms_fecha": "", "sms_id": ""}
        self.alm.siguiente_id += 1
        return d


app: App | None = None


def _json(handler: BaseHTTPRequestHandler, datos, codigo: int = 200) -> None:
    cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
    handler.send_response(codigo)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(cuerpo)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(cuerpo)


def _abrir_carpeta(ruta: Path) -> None:
    ruta.mkdir(parents=True, exist_ok=True)
    os.startfile(str(ruta))  # noqa: S606 — abre el Explorador


# ---------------------------------------------------------------------------
# Rutas API
# ---------------------------------------------------------------------------
def api_estado(_):
    m = app.motor
    return {
        "version": VERSION,
        "config": app.alm.config,
        "plantillas": app.alm.plantillas,
        "destinatarios": app.alm.destinatarios,
        "adjuntos": [{"id": a["id"], "nombre": a["nombre"], "tamano": a["tamano"]} for a in app.alm.adjuntos],
        "envio": m.estado(),
        "log": list(m.log),
        "rev": m.rev,
        "adb": tiene_adb(),
        "carpeta_bitacoras": str(DIR_BITACORAS),
    }


def api_sondeo(datos):
    """Consulta ligera durante el envío: solo lo que cambió."""
    m = app.motor
    desde = int(datos.get("seq", 0))
    if int(datos.get("rev", -1)) == m.rev:
        return {"sin_cambios": True, "rev": m.rev}
    return {"rev": m.rev, "envio": m.estado(), "log": [l for l in m.log if l["seq"] > desde],
            "destinatarios": app.alm.destinatarios}


def api_config(datos):
    cfg = app.alm.guardar_config(datos.get("config", {}))
    return {"ok": True, "config": cfg}


def api_pegar(datos):
    if app.motor.activo:
        return {"ok": False, "error": "Espera a que termine el envío para modificar la lista."}
    r = leer_lista_pegada(datos.get("texto", ""))
    if datos.get("modo") == "reemplazar":
        app.alm.destinatarios = []
        app.alm.siguiente_id = 1
    existentes = {(d["correo"], d["telefono"]) for d in app.alm.destinatarios}
    agregados = repetidos = 0
    for f in r["filas"]:
        clave = (f["correo"], f["telefono"])
        if clave in existentes and any(clave):
            repetidos += 1
            continue
        existentes.add(clave)
        app.alm.destinatarios.append(app.nuevo_dest(f))
        agregados += 1
    app.alm.guardar_sesion()
    app.motor.tocar()
    return {"ok": True, "agregados": agregados, "repetidos": repetidos,
            "encabezado": r["encabezado_omitido"], "destinatarios": app.alm.destinatarios}


def api_editar_dest(datos):
    """Selección, edición en línea, eliminación y reinicio de estados."""
    accion = datos.get("accion")
    ids = set(datos.get("ids", []))
    ds = app.alm.destinatarios
    if app.motor.activo and accion in ("eliminar", "editar", "limpiar", "reiniciar"):
        return {"ok": False, "error": "Espera a que termine el envío para modificar la lista."}
    if accion == "seleccionar":
        valor = bool(datos.get("valor"))
        for d in ds:
            if d["id"] in ids:
                d["sel"] = valor
    elif accion == "eliminar":
        app.alm.destinatarios = [d for d in ds if d["id"] not in ids]
    elif accion == "limpiar":
        app.alm.destinatarios = []
        app.alm.siguiente_id = 1
    elif accion == "reiniciar":
        canal = datos.get("canal")
        for d in ds:
            if d["id"] in ids:
                for pref in (("correo", "sms") if canal == "ambos" else (canal,)):
                    d[f"{pref}_estado"] = "pendiente"
                    d[f"{pref}_detalle"] = ""
                    d[f"{pref}_fecha"] = ""
                    if pref == "sms":
                        d["sms_id"] = ""
    elif accion == "editar":
        campos = datos.get("campos", {})
        for d in ds:
            if d["id"] in ids:
                if "nombre" in campos:
                    d["nombre"] = campos["nombre"].strip()
                if "correo" in campos:
                    d["correo"] = campos["correo"].strip().lower()
                    d["correo_ok"] = correo_valido(d["correo"])
                    if d["correo_estado"] == "invalido":
                        d["correo_estado"] = "pendiente"
                if "telefono" in campos:
                    tel = normalizar_telefono(campos["telefono"])
                    d["telefono_original"] = campos["telefono"].strip()
                    d["telefono"] = tel or ""
                    d["telefono_ok"] = tel is not None
                    if d["sms_estado"] == "invalido":
                        d["sms_estado"] = "pendiente"
    else:
        return {"ok": False, "error": "Acción desconocida"}
    app.alm.guardar_sesion()
    app.motor.tocar()
    return {"ok": True, "destinatarios": app.alm.destinatarios}


def api_cuentas(_):
    return outlook.listar_cuentas()


def _dest_ejemplo(datos) -> dict:
    ds = app.alm.destinatarios
    did = datos.get("dest_id")
    d = next((x for x in ds if x["id"] == did), None) or next((x for x in ds if x.get("sel")), None)
    return d or {"nombre": "Nombre de Ejemplo", "correo": "ejemplo@correo.com", "telefono": "+525512345678"}


def api_vista_previa(datos):
    d = _dest_ejemplo(datos)
    msg = datos.get("mensaje", {})
    asunto, html = render_correo(msg.get("asunto", ""), msg.get("html", ""), d)
    sms = render_sms(msg.get("sms", ""), d, app.alm.config)
    return {"asunto": asunto, "html": html, "sms": sms, "segmentos": info_segmentos(sms)}


def api_probar_correo(datos):
    para = (datos.get("para") or "").strip()
    if not correo_valido(para.lower()):
        return {"ok": False, "error": "Escribe un correo de prueba válido."}
    cfg = app.alm.config
    msg = datos.get("mensaje", {})
    d = dict(_dest_ejemplo(datos))
    asunto, html = render_correo(msg.get("asunto") or "Prueba de envío", msg.get("html") or "<p>Prueba</p>", d)
    outlook.com_inicio()
    try:
        em = outlook.EmisorOutlook(cfg["correo_modo"], cfg["correo_buzon"], cfg["correo_cuenta"])
        em.enviar(para, "[PRUEBA] " + asunto, html, [a["ruta"] for a in app.alm.adjuntos])
        app.motor.registrar("ok", f"Correo de prueba enviado a {para}.")
        return {"ok": True}
    except Exception as e:
        from .envio import _texto_error
        return {"ok": False, "error": _texto_error(e)}
    finally:
        outlook.com_fin()


def api_probar_conexion_sms(_):
    try:
        return Pasarela(app.alm.config).estado()
    except ErrorPasarela as e:
        return {"ok": False, "error": str(e)}


def api_probar_sms(datos):
    tel = normalizar_telefono(datos.get("telefono", ""))
    if not tel:
        return {"ok": False, "error": "Escribe un teléfono de prueba de 10 dígitos."}
    d = _dest_ejemplo(datos)
    texto = render_sms(datos.get("texto") or "Prueba de envio de SMS.", d, app.alm.config)
    try:
        pas = Pasarela(app.alm.config)
        pas.preparar()
        r = pas.enviar(tel, texto)
        app.motor.registrar("ok", f"SMS de prueba enviado a {tel}.")
        return {"ok": True, **r}
    except ErrorPasarela as e:
        return {"ok": False, "error": str(e)}


def api_adjunto(datos):
    nombre = os.path.basename(datos.get("nombre", "archivo"))
    nombre = re.sub(r'[<>:"/\\|?*]', "_", nombre) or "archivo"
    contenido = base64.b64decode(datos.get("datos", ""))
    if len(contenido) > 20 * 1024 * 1024:
        return {"ok": False, "error": "El archivo pesa más de 20 MB; la mayoría de los servidores lo rechazarían."}
    aid = uuid.uuid4().hex[:10]
    carpeta = DIR_ADJUNTOS / aid
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / nombre
    ruta.write_bytes(contenido)
    app.alm.adjuntos.append({"id": aid, "nombre": nombre, "ruta": str(ruta), "tamano": len(contenido)})
    app.alm.guardar_sesion()
    return {"ok": True, "adjuntos": [{"id": a["id"], "nombre": a["nombre"], "tamano": a["tamano"]}
                                     for a in app.alm.adjuntos]}


def api_quitar_adjunto(datos):
    if app.motor.activo:
        return {"ok": False, "error": "No se pueden quitar adjuntos durante el envío."}
    aid = datos.get("id")
    for a in app.alm.adjuntos:
        if a["id"] == aid:
            try:
                os.remove(a["ruta"])
                os.rmdir(os.path.dirname(a["ruta"]))
            except OSError:
                pass
    app.alm.adjuntos = [a for a in app.alm.adjuntos if a["id"] != aid]
    app.alm.guardar_sesion()
    return {"ok": True, "adjuntos": [{"id": a["id"], "nombre": a["nombre"], "tamano": a["tamano"]}
                                     for a in app.alm.adjuntos]}


def api_plantilla(datos):
    accion = datos.get("accion")
    if accion == "guardar":
        p = datos.get("plantilla", {})
        nombre = (p.get("nombre") or "").strip()
        if not nombre:
            return {"ok": False, "error": "Escribe un nombre para la plantilla."}
        existente = next((x for x in app.alm.plantillas if x["nombre"].lower() == nombre.lower()), None)
        nueva = {"id": existente["id"] if existente else uuid.uuid4().hex[:8], "nombre": nombre,
                 "asunto": p.get("asunto", ""), "html": p.get("html", ""), "sms": p.get("sms", "")}
        if existente:
            app.alm.plantillas[app.alm.plantillas.index(existente)] = nueva
        else:
            app.alm.plantillas.append(nueva)
    elif accion == "eliminar":
        app.alm.plantillas = [x for x in app.alm.plantillas if x["id"] != datos.get("id")]
    app.alm.guardar_plantillas()
    return {"ok": True, "plantillas": app.alm.plantillas}


def api_iniciar(datos):
    msg = datos.get("mensaje", {})
    app.alm.guardar_config({"msg_asunto": msg.get("asunto", ""), "msg_html": msg.get("html", ""),
                            "msg_sms": msg.get("sms", "")})
    return app.motor.iniciar(datos.get("canales", []), datos.get("ids", []), msg,
                             bool(datos.get("solo_pendientes", True)), datos.get("filtro") == "errores")


def api_control(datos):
    a = datos.get("accion")
    if a == "pausar":
        app.motor.pausar()
    elif a == "reanudar":
        app.motor.reanudar()
    elif a == "detener":
        app.motor.detener()
    elif a == "refrescar_sms":
        return app.motor.refrescar_sms()
    return {"ok": True}


def api_exportar(_):
    ruta = app.alm.exportar_resultados()
    os.startfile(str(ruta.parent))
    return {"ok": True, "ruta": str(ruta)}


def api_abrir(datos):
    _abrir_carpeta(DIR_BITACORAS if datos.get("que") == "bitacoras" else DIR_SALIDA)
    return {"ok": True}


def api_latido(_):
    import time
    app.ultimo_latido = time.time()
    return {"ok": True, "activo": app.motor.activo}


def api_salir(_):
    app.motor.detener()
    if app.al_salir:
        threading.Timer(0.3, app.al_salir).start()
    return {"ok": True}


RUTAS = {
    "/api/estado": api_estado, "/api/sondeo": api_sondeo, "/api/config": api_config,
    "/api/pegar": api_pegar, "/api/destinatarios": api_editar_dest, "/api/cuentas": api_cuentas,
    "/api/vista-previa": api_vista_previa, "/api/probar-correo": api_probar_correo,
    "/api/probar-conexion-sms": api_probar_conexion_sms, "/api/probar-sms": api_probar_sms,
    "/api/adjunto": api_adjunto, "/api/quitar-adjunto": api_quitar_adjunto, "/api/plantilla": api_plantilla,
    "/api/iniciar": api_iniciar, "/api/control": api_control, "/api/exportar": api_exportar,
    "/api/abrir": api_abrir, "/api/latido": api_latido, "/api/salir": api_salir,
}


class Manejador(BaseHTTPRequestHandler):
    server_version = "EnvioCorreosSMS"

    def log_message(self, *args):  # silencioso
        pass

    def _origen_valido(self) -> bool:
        # Evita que páginas web externas llamen a la API local
        origen = self.headers.get("Origin")
        host = self.headers.get("Host", "")
        if not host.startswith(("127.0.0.1:", "localhost:")):
            return False
        return origen is None or origen.startswith(("http://127.0.0.1:", "http://localhost:"))

    def do_GET(self):
        if not self._origen_valido():
            self.send_error(403)
            return
        ruta = self.path.split("?", 1)[0]
        if ruta == "/":
            ruta = "/index.html"
        if ruta.startswith("/api/"):
            fn = RUTAS.get(ruta)
            return _json(self, fn({}) if fn else {"error": "no existe"}, 200 if fn else 404)
        base = dir_web().resolve()
        archivo = (base / ruta.lstrip("/")).resolve()
        if base not in archivo.parents or not archivo.is_file():
            self.send_error(404)
            return
        datos = archivo.read_bytes()
        tipo = mimetypes.guess_type(str(archivo))[0] or "application/octet-stream"
        if archivo.suffix == ".woff2":
            tipo = "font/woff2"
        self.send_response(200)
        self.send_header("Content-Type", tipo + ("; charset=utf-8" if tipo.startswith("text/") or tipo.endswith("javascript") else ""))
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(datos)

    def do_POST(self):
        if not self._origen_valido():
            self.send_error(403)
            return
        fn = RUTAS.get(self.path.split("?", 1)[0])
        if not fn:
            return _json(self, {"error": "no existe"}, 404)
        largo = int(self.headers.get("Content-Length") or 0)
        try:
            datos = json.loads(self.rfile.read(largo) or b"{}")
        except json.JSONDecodeError:
            return _json(self, {"ok": False, "error": "Petición inválida"}, 400)
        try:
            _json(self, fn(datos))
        except Exception as e:  # el error se muestra en la interfaz
            _json(self, {"ok": False, "error": f"Error interno: {e}"}, 500)


def iniciar_servidor() -> tuple[ThreadingHTTPServer, int]:
    global app
    app = App()
    class Servidor(ThreadingHTTPServer):
        def handle_error(self, request, client_address):
            pass  # conexiones cortadas al cerrar la ventana: no es un error

    srv = Servidor(("127.0.0.1", 0), Manejador)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]
