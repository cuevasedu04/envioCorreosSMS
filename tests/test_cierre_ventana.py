"""Cerrar la ventana durante un envío debe pedir confirmación y, al aceptar, cerrar."""
import os, sys, tempfile, threading, time, json, pathlib, base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp()
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "app"))
from core import almacen
almacen.DIR_BITACORAS = pathlib.Path(tempfile.mkdtemp())
import main as M
from core import servidor
import webview, win32gui, win32con

class Cel(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _r(self, o, c=200):
        b = json.dumps(o).encode(); self.send_response(c); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self._r({"status": "pass"})
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"])); self._r({"id": "x", "state": "Pending"})
cel = ThreadingHTTPServer(("127.0.0.1", 0), Cel); threading.Thread(target=cel.serve_forever, daemon=True).start()

orig = webview.create_window
def cw(*a, **k):
    w = orig(*a, **k)
    def guion():
        app = servidor.app
        app.alm.guardar_config({"sms_modo": "wifi", "sms_ip": "127.0.0.1", "sms_puerto": cel.server_address[1],
                                "sms_pausa_min": 30, "sms_pausa_max": 30, "sms_horario": False})
        for i in range(3):
            app.alm.destinatarios.append(app.nuevo_dest({"nombre": f"P{i}", "correo": "", "correo_ok": False,
                "telefono": f"+52550000000{i}", "telefono_original": "", "telefono_ok": True}))
        print("iniciar:", app.motor.iniciar(["sms"], [d["id"] for d in app.alm.destinatarios], {"sms": "hola"}, True), flush=True)
        time.sleep(2)
        hs = []
        win32gui.EnumWindows(lambda h, _: hs.append(h) if win32gui.GetWindowText(h) == "Envío de Correos y SMS" and win32gui.IsWindowVisible(h) else None, None)
        print("ventanas:", [(h, win32gui.GetClassName(h)) for h in hs], flush=True)
        hwnd = hs[0]
        win32gui.PostMessage(hwnd, win32con.WM_SYSCOMMAND, win32con.SC_CLOSE, 0)
        time.sleep(2)
        print("ventana sigue abierta:", bool(win32gui.IsWindow(hwnd)), flush=True)
        print("modal visible:", w.evaluate_js("document.querySelector('#modal').classList.contains('visible')"), flush=True)
        print("titulo modal:", w.evaluate_js("document.querySelector('#modal-titulo').textContent"), flush=True)
        w.evaluate_js("[...document.querySelectorAll('#modal-acciones button')].pop().click()")
        time.sleep(4)
        print("ERROR: no se cerró", flush=True); os._exit(1)
    w.events.loaded += lambda: threading.Thread(target=guion, daemon=True).start()
    return w
webview.create_window = cw
t0 = time.time()
threading.Timer(45, lambda: (print("WATCHDOG: colgado", flush=True), os._exit(2))).start()
try:
    M.main()
finally:
    print("cerró correctamente en", round(time.time() - t0, 1), "s", flush=True)
