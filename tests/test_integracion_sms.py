"""Envío SMS de punta a punta contra una pasarela simulada (sin celular real)."""
import json, os, sys, tempfile, threading, time, pathlib, urllib.request, base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

tmp = tempfile.mkdtemp()
os.environ["LOCALAPPDATA"] = tmp
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "app"))
from core import almacen
almacen.DIR_BITACORAS = pathlib.Path(tmp) / "Bitacoras"
almacen.DIR_SALIDA = pathlib.Path(tmp) / "Salida"
from core import servidor

RECIBIDOS = []
class Celular(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _ok_auth(self):
        esperado = "Basic " + base64.b64encode(b"sms:secreto").decode()
        if self.headers.get("Authorization") != esperado:
            self.send_response(401); self.end_headers(); return False
        return True
    def _resp(self, obj, code=200):
        b = json.dumps(obj).encode(); self.send_response(code)
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if not self._ok_auth(): return
        if self.path == "/health":
            return self._resp({"status": "pass", "version": "1.50.0", "checks": {"battery:level": {"observedValue": 87}, "battery:charging": {"observedValue": 1}}})
        if self.path.startswith("/message/"):
            i = self.path.split("/")[-1]
            return self._resp({"id": i, "state": "Failed" if i == "m2" else "Delivered", "recipients": [{"phoneNumber": "x", "state": "Failed", "error": "RESULT_ERROR_GENERIC_FAILURE"}]})
        self._resp({}, 404)
    def do_POST(self):
        if not self._ok_auth(): return
        cuerpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        RECIBIDOS.append(cuerpo)
        self._resp({"id": f"m{len(RECIBIDOS)}", "state": "Pending"}, 202)

cel = ThreadingHTTPServer(("127.0.0.1", 0), Celular)
threading.Thread(target=cel.serve_forever, daemon=True).start()
srv, puerto = servidor.iniciar_servidor()
BASE = f"http://127.0.0.1:{puerto}/api/"

def api(r, d=None):
    req = urllib.request.Request(BASE + r, data=json.dumps(d or {}).encode(), method="POST", headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req).read())

api("config", {"config": {"sms_modo": "wifi", "sms_ip": "127.0.0.1", "sms_puerto": cel.server_address[1],
                          "sms_usuario": "sms", "sms_contrasena": "mala", "sms_pausa_min": 0.1, "sms_pausa_max": 0.2,
                          "sms_lote": 2, "sms_pausa_lote": 1, "sms_horario": False}})
r = api("probar-conexion-sms"); assert not r["ok"] and "contraseña" in r["error"], r
api("config", {"config": {"sms_contrasena": "secreto"}})
r = api("probar-conexion-sms"); assert r["ok"] and r["bateria"] == 87, r

r = api("pegar", {"texto": "Nombre\tCorreo\tTel\nJosé Pérez\tjose@x.com\t5511111111\nAna Ruiz\tana@x.com\t5522222222\nLuis\tluis@x.com\t5533333333\nSin Tel\ts@x.com\t\n", "modo": "reemplazar"})
assert r["agregados"] == 4, r
ids = [d["id"] for d in r["destinatarios"]]
r = api("iniciar", {"canales": ["sms"], "ids": ids, "mensaje": {"sms": "Hola {primer_nombre}, revisa tu correo. Gracias"}, "solo_pendientes": True})
assert r["ok"], r
t0 = time.time()
while api("estado")["envio"]["activo"]:
    time.sleep(0.3); assert time.time() - t0 < 20
e = api("estado")
print("\n".join(l["texto"] for l in e["log"]))
assert len(RECIBIDOS) == 3
assert RECIBIDOS[0] == {"phoneNumbers": ["+525511111111"], "withDeliveryReport": True, "textMessage": {"text": "Hola Jose, revisa tu correo. Gracias"}}, RECIBIDOS[0]
estados = [d["sms_estado"] for d in e["destinatarios"]]
assert estados == ["enviado", "enviado", "enviado", "invalido"], estados
# Repetir: no debe reenviar a los ya enviados
r = api("iniciar", {"canales": ["sms"], "ids": ids, "mensaje": {"sms": "x"}, "solo_pendientes": True})
assert not r["ok"], r
# Confirmación de entregas
api("control", {"accion": "refrescar_sms"})
time.sleep(1.5)
e = api("estado")
estados = [d["sms_estado"] for d in e["destinatarios"]]
assert estados == ["entregado", "error", "entregado", "invalido"], estados
# Reintentar solo errores
r = api("iniciar", {"canales": ["sms"], "ids": ids, "mensaje": {"sms": "Reintento {nombre}"}, "solo_pendientes": True, "filtro": "errores"})
assert r["ok"], r
while api("estado")["envio"]["activo"]: time.sleep(0.2)
assert len(RECIBIDOS) == 4 and RECIBIDOS[3]["phoneNumbers"] == ["+525522222222"], RECIBIDOS[3]
# Bitácora y exportación
bit = list(almacen.DIR_BITACORAS.glob("*.csv"))
print(bit[0].read_text(encoding="utf-8-sig"))
print("TODO OK")
