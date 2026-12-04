"""
Envío de Correos y SMS — punto de entrada.

Levanta el servidor local y abre la interfaz en una ventana propia
(WebView2 de Windows). Si WebView2 no está disponible, la abre en Edge
en modo aplicación y el programa se cierra solo al cerrar esa ventana.
"""
from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from core import servidor  # type: ignore
else:
    from .core import servidor

TITULO = "Envío de Correos y SMS"


def _mensaje(texto: str) -> None:
    ctypes.windll.user32.MessageBoxW(None, texto, TITULO, 0x40)


def _instancia_unica():
    """Evita abrir el programa dos veces (compartirían la misma sesión)."""
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "Global\\EnvioCorreosSMS_mutex")
    if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        _mensaje("El programa ya está abierto.")
        sys.exit(0)
    return mutex


def _con_webview(url: str) -> bool:
    try:
        import webview
    except Exception:
        return False

    ventana = webview.create_window(TITULO, url, width=1360, height=860, min_size=(1100, 700),
                                    background_color="#0A1A17", text_select=True)
    estado = {"cerrar": False}

    def al_cerrar():
        if estado["cerrar"] or not servidor.app.motor.activo:
            servidor.app.motor.detener()
            return True
        # Hay envío en curso: la interfaz pregunta qué hacer (desde otro hilo
        # para no bloquear el hilo de la ventana)
        def avisar():
            try:
                ventana.evaluate_js("window.pedirCierre && window.pedirCierre()")
            except Exception as e:
                print("pedirCierre falló:", repr(e), flush=True)
        threading.Thread(target=avisar, daemon=True).start()
        return False

    def salir():
        estado["cerrar"] = True
        try:
            ventana.destroy()
        except Exception:
            os._exit(0)

    servidor.app.al_salir = salir
    ventana.events.closing += al_cerrar
    try:
        webview.start(gui="edgechromium", private_mode=False,
                      storage_path=str(Path(os.environ.get("LOCALAPPDATA", ".")) / "EnvioCorreosSMS" / "webview"))
        return True
    except Exception:
        return False


def _con_edge(url: str) -> None:
    """Respaldo: ventana de Edge en modo aplicación; se cierra al dejar de recibir latidos."""
    rutas = [
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Microsoft/Edge/Application/msedge.exe",
    ]
    edge = next((str(r) for r in rutas if r.is_file()), None)
    if edge:
        subprocess.Popen([edge, f"--app={url}", "--window-size=1360,860"])
    else:
        import webbrowser
        webbrowser.open(url)
    servidor.app.al_salir = lambda: os._exit(0)
    servidor.app.ultimo_latido = time.time() + 60  # margen para que abra
    while True:
        time.sleep(5)
        if time.time() - servidor.app.ultimo_latido > 20 and not servidor.app.motor.activo:
            os._exit(0)


def main() -> None:
    _mutex = _instancia_unica()  # noqa: F841 — se mantiene vivo durante la ejecución
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass
    srv, puerto = servidor.iniciar_servidor()
    url = f"http://127.0.0.1:{puerto}/"
    if "--navegador" in sys.argv or not _con_webview(url):
        _con_edge(url)
    srv.shutdown()
    os._exit(0)


if __name__ == "__main__":
    main()
