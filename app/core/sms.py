"""
Cliente para la app "SMS Gateway for Android" (https://sms-gate.app) en modo
Servidor Local.

Dos formas de conectar:
- USB:   la PC habla con 127.0.0.1:<puerto local> y `adb forward` lo redirige
         al puerto 8080 del celular por el cable. No depende de la red.
- Wi-Fi: la PC habla directo con http://<IP del celular>:8080 (misma red).
"""
from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

PUERTO_LOCAL_USB = 18080
SIN_VENTANA = 0x08000000  # CREATE_NO_WINDOW


# ---------------------------------------------------------------------------
# adb (modo USB)
# ---------------------------------------------------------------------------
def ruta_adb() -> str | None:
    candidatos = []
    if getattr(sys, "frozen", False):
        candidatos.append(Path(getattr(sys, "_MEIPASS", "")) / "adb" / "adb.exe")
        candidatos.append(Path(sys.executable).parent / "adb" / "adb.exe")
    raiz = Path(__file__).resolve().parents[2]
    candidatos.append(raiz / "tools" / "adb" / "adb.exe")
    for c in candidatos:
        if c.is_file():
            return str(c)
    return shutil.which("adb")


def _adb(*args: str, timeout: int = 20) -> subprocess.CompletedProcess:
    adb = ruta_adb()
    if not adb:
        raise RuntimeError("No se encontró adb.exe. Usa el modo Wi-Fi o incluye adb en el programa.")
    return subprocess.run([adb, *args], capture_output=True, text=True, timeout=timeout,
                          creationflags=SIN_VENTANA)


def preparar_usb(puerto_celular: int = 8080) -> dict:
    """Detecta el celular por USB y crea el túnel 127.0.0.1:18080 -> celular:8080."""
    try:
        r = _adb("devices")
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "adb no respondió. Desconecta y vuelve a conectar el cable."}
    except RuntimeError as e:
        return {"ok": False, "error": str(e)}
    equipos = []
    for linea in r.stdout.splitlines()[1:]:
        partes = linea.split()
        if len(partes) >= 2:
            equipos.append((partes[0], partes[1]))
    if not equipos:
        return {"ok": False, "error": "No se detecta ningún celular por USB. Revisa el cable y que la "
                                      "Depuración USB esté activada."}
    listos = [e for e in equipos if e[1] == "device"]
    if not listos:
        if any(e[1] == "unauthorized" for e in equipos):
            return {"ok": False, "error": "El celular pide autorización: desbloquéalo y acepta "
                                          "\"Permitir depuración USB\" (marca \"Permitir siempre\")."}
        return {"ok": False, "error": f"El celular está en estado '{equipos[0][1]}'. Reconecta el cable."}
    serie = listos[0][0]
    f = _adb("-s", serie, "forward", f"tcp:{PUERTO_LOCAL_USB}", f"tcp:{puerto_celular}")
    if f.returncode != 0:
        return {"ok": False, "error": f"No se pudo crear el túnel USB: {f.stderr.strip() or f.stdout.strip()}"}
    return {"ok": True, "serie": serie}


# ---------------------------------------------------------------------------
# Cliente HTTP de la pasarela
# ---------------------------------------------------------------------------
class ErrorPasarela(Exception):
    pass


class Pasarela:
    def __init__(self, cfg: dict) -> None:
        self.modo = cfg.get("sms_modo", "usb")
        puerto = int(cfg.get("sms_puerto") or 8080)
        self.puerto_celular = puerto
        if self.modo == "usb":
            self.base = f"http://127.0.0.1:{PUERTO_LOCAL_USB}"
        else:
            ip = (cfg.get("sms_ip") or "").strip().replace("http://", "").rstrip("/")
            if ":" in ip:
                ip, puerto = ip.split(":", 1)[0], int(ip.split(":", 1)[1])
            self.base = f"http://{ip}:{puerto}"
            self.ip = ip
        token = f"{cfg.get('sms_usuario', '')}:{cfg.get('sms_contrasena', '')}".encode()
        self.auth = "Basic " + base64.b64encode(token).decode()
        sim = int(cfg.get("sms_sim") or 0)
        self.sim = sim if sim in (1, 2, 3) else None
        self.legacy = False

    def preparar(self) -> None:
        if self.modo == "usb":
            r = preparar_usb(self.puerto_celular)
            if not r["ok"]:
                raise ErrorPasarela(r["error"])
        elif not getattr(self, "ip", ""):
            raise ErrorPasarela("Escribe la IP del celular en Configuración.")

    def _peticion(self, metodo: str, ruta: str, cuerpo: dict | None = None, timeout: int = 20):
        datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
        req = urllib.request.Request(self.base + ruta, data=datos, method=metodo)
        req.add_header("Authorization", self.auth)
        if datos is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                texto = resp.read().decode("utf-8", "replace")
                return resp.status, (json.loads(texto) if texto.strip().startswith(("{", "[")) else texto)
        except urllib.error.HTTPError as e:
            texto = e.read().decode("utf-8", "replace")
            if e.code == 401:
                raise ErrorPasarela("Usuario o contraseña incorrectos (revísalos en la app del celular).")
            return e.code, texto
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            razon = getattr(e, "reason", e)
            raise ErrorPasarela(
                "No hay conexión con el celular. Verifica que la app esté abierta con el "
                f"Servidor Local iniciado{' y el cable conectado' if self.modo == 'usb' else ' y que estén en la misma red'}. "
                f"({razon})")

    def estado(self) -> dict:
        """Prueba de conexión. Devuelve batería y datos del equipo si la app los informa."""
        self.preparar()
        codigo, datos = self._peticion("GET", "/health", timeout=8)
        if codigo == 404:
            codigo, datos = self._peticion("GET", "/", timeout=8)
        if codigo >= 500:
            raise ErrorPasarela(f"La app respondió con error {codigo}.")
        info = {"ok": True, "url": self.base}
        if isinstance(datos, dict):
            checks = datos.get("checks") or {}
            for clave, destino in (("battery:level", "bateria"), ("battery:charging", "cargando"),
                                   ("connection:cellular", "senal")):
                c = checks.get(clave)
                if isinstance(c, dict):
                    info[destino] = c.get("observedValue")
            info["version"] = datos.get("version")
        return info

    def enviar(self, telefono: str, texto: str) -> dict:
        cuerpo = {"phoneNumbers": [telefono], "withDeliveryReport": True}
        if self.legacy:
            cuerpo["message"] = texto
        else:
            cuerpo["textMessage"] = {"text": texto}
        if self.sim:
            cuerpo["simNumber"] = self.sim
        codigo, datos = self._peticion("POST", "/message", cuerpo)
        if codigo == 400 and not self.legacy and "message" in str(datos).lower():
            # Versiones anteriores de la app solo aceptan el campo "message"
            self.legacy = True
            return self.enviar(telefono, texto)
        if codigo not in (200, 201, 202):
            raise ErrorPasarela(f"La app rechazó el mensaje ({codigo}): {str(datos)[:200]}")
        if isinstance(datos, dict):
            estado = datos.get("state") or "Pending"
            if estado == "Failed":
                raise ErrorPasarela(_detalle_fallo(datos))
            return {"id": datos.get("id", ""), "estado": estado}
        return {"id": "", "estado": "Pending"}

    def consultar(self, id_mensaje: str) -> dict | None:
        if not id_mensaje:
            return None
        for ruta in (f"/message/{id_mensaje}", f"/messages/{id_mensaje}"):
            codigo, datos = self._peticion("GET", ruta, timeout=10)
            if codigo == 200 and isinstance(datos, dict):
                return {"estado": datos.get("state", ""), "detalle": _detalle_fallo(datos)
                        if datos.get("state") == "Failed" else ""}
        return None


def _detalle_fallo(datos: dict) -> str:
    for r in datos.get("recipients") or []:
        if r.get("error"):
            return str(r["error"])
    return "El celular no pudo enviar el SMS."


def tiene_adb() -> bool:
    return ruta_adb() is not None


if __name__ == "__main__":  # prueba rápida manual
    print(ruta_adb(), os.getcwd())
