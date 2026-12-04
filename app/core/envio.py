"""
Motor de envío: corre correos y SMS en hilos separados (en paralelo), con
pausas aleatorias, tandas, horario permitido, pausa/reanudar/detener,
reintentos ante caídas de conexión y bitácora.
"""
from __future__ import annotations

import random
import threading
import time
from collections import deque
from datetime import datetime, timedelta

from . import outlook
from .almacen import Almacen
from .sms import ErrorPasarela, Pasarela
from .textos import aplicar_plantilla, quitar_acentos


def _ahora() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _hhmm(valor: str, defecto: str) -> tuple[int, int]:
    try:
        h, m = (valor or defecto).split(":")
        return int(h), int(m)
    except Exception:
        h, m = defecto.split(":")
        return int(h), int(m)


def render_sms(texto: str, dest: dict, cfg: dict) -> str:
    t = aplicar_plantilla(texto, dest)
    t = " ".join(t.split()) if "\n" not in texto else t.strip()
    return quitar_acentos(t) if cfg.get("sms_quitar_acentos", True) else t


def render_correo(asunto: str, html: str, dest: dict) -> tuple[str, str]:
    return aplicar_plantilla(asunto, dest), outlook.html_correo(aplicar_plantilla(html, dest, escapar_html=True))


class Motor:
    def __init__(self, almacen: Almacen) -> None:
        self.alm = almacen
        self._lock = threading.RLock()
        self.log: deque = deque(maxlen=600)
        self.seq = 0
        self.rev = 0                       # cambia cada vez que algo se actualiza
        self.activo = False
        self.pausado = False
        self.motivo_pausa = ""
        self._detener = threading.Event()
        self._reanudar = threading.Event()
        self._reanudar.set()
        self.canales: dict[str, dict] = {}
        self.hilos: list[threading.Thread] = []
        self.inicio = None
        self.refrescando_sms = False

    # -- utilidades ---------------------------------------------------------------
    def registrar(self, nivel: str, texto: str) -> None:
        with self._lock:
            self.seq += 1
            self.rev += 1
            self.log.append({"seq": self.seq, "hora": datetime.now().strftime("%H:%M:%S"),
                             "nivel": nivel, "texto": texto})

    def tocar(self) -> None:
        with self._lock:
            self.rev += 1

    def _esperar(self, segundos: float, canal: str, texto: str = "") -> bool:
        """Espera interrumpible. Devuelve False si se pidió detener."""
        fin = time.time() + segundos
        while True:
            if self._detener.is_set():
                return False
            if not self._reanudar.is_set():
                # En pausa: el conteo se congela
                t0 = time.time()
                self._reanudar.wait(0.5)
                fin += time.time() - t0
                continue
            restante = fin - time.time()
            if restante <= 0:
                break
            self._estado_canal(canal, proximo=int(restante + 0.999), texto=texto or None)
            time.sleep(min(0.5, restante))
        self._estado_canal(canal, proximo=0)
        return not self._detener.is_set()

    def _esperar_pausa(self) -> bool:
        while not self._reanudar.is_set():
            if self._detener.is_set():
                return False
            self._reanudar.wait(0.5)
        return not self._detener.is_set()

    def _estado_canal(self, canal: str, proximo: int | None = None, texto: str | None = None) -> None:
        with self._lock:
            c = self.canales.get(canal)
            if not c:
                return
            if proximo is not None:
                c["proximo"] = proximo
            if texto is not None:
                c["texto"] = texto
            self.rev += 1

    def _marcar(self, dest: dict, canal: str, estado: str, detalle: str = "", **extra) -> None:
        with self._lock:
            pref = "correo" if canal == "correo" else "sms"
            dest[f"{pref}_estado"] = estado
            dest[f"{pref}_detalle"] = detalle
            if estado in ("enviado", "error", "entregado"):
                dest[f"{pref}_fecha"] = _ahora()
            for k, v in extra.items():
                dest[k] = v
            self.rev += 1

    # -- control ------------------------------------------------------------------
    def pausar(self, motivo: str = "Pausado por el usuario") -> None:
        if self.activo:
            self._reanudar.clear()
            self.pausado = True
            self.motivo_pausa = motivo
            self.registrar("aviso", f"Envío en pausa: {motivo}")

    def reanudar(self) -> None:
        if self.activo and self.pausado:
            self.pausado = False
            self.motivo_pausa = ""
            self._reanudar.set()
            self.registrar("info", "Envío reanudado.")

    def detener(self) -> None:
        if self.activo:
            self._detener.set()
            self._reanudar.set()
            self.registrar("aviso", "Deteniendo el envío…")

    def estado(self) -> dict:
        with self._lock:
            return {"activo": self.activo, "pausado": self.pausado, "motivo_pausa": self.motivo_pausa,
                    "canales": {k: dict(v) for k, v in self.canales.items()}, "inicio": self.inicio,
                    "refrescando_sms": self.refrescando_sms}

    # -- inicio -------------------------------------------------------------------
    def iniciar(self, canales: list[str], ids: list[int], mensaje: dict, solo_pendientes: bool,
                solo_errores: bool = False) -> dict:
        with self._lock:
            if self.activo:
                return {"ok": False, "error": "Ya hay un envío en curso."}
            cfg = dict(self.alm.config)
            ids_set = set(ids)
            dests = [d for d in self.alm.destinatarios if d["id"] in ids_set]
            if not dests:
                return {"ok": False, "error": "No hay destinatarios seleccionados."}
            colas: dict[str, list[dict]] = {}
            if "correo" in canales:
                if not (mensaje.get("asunto") or "").strip():
                    return {"ok": False, "error": "Escribe el asunto del correo."}
                if cfg["correo_modo"] == "compartido" and not cfg["correo_buzon"].strip():
                    return {"ok": False, "error": "Configura el buzón compartido desde el que se enviará."}
                colas["correo"] = []
                for d in dests:
                    if solo_errores and d["correo_estado"] != "error":
                        continue
                    if not d["correo_ok"]:
                        self._marcar(d, "correo", "invalido", "Correo vacío o con formato incorrecto")
                    elif solo_pendientes and d["correo_estado"] == "enviado":
                        continue
                    else:
                        self._marcar(d, "correo", "en_cola")
                        colas["correo"].append(d)
            if "sms" in canales:
                if not (mensaje.get("sms") or "").strip():
                    return {"ok": False, "error": "Escribe el texto del SMS."}
                colas["sms"] = []
                for d in dests:
                    if solo_errores and d["sms_estado"] != "error":
                        continue
                    if not d["telefono_ok"]:
                        self._marcar(d, "sms", "invalido", "Teléfono vacío o sin 10 dígitos")
                    elif solo_pendientes and d["sms_estado"] in ("enviado", "entregado"):
                        continue
                    else:
                        self._marcar(d, "sms", "en_cola")
                        colas["sms"].append(d)
            colas = {k: v for k, v in colas.items() if v}
            if not colas:
                return {"ok": False, "error": "No hay nada pendiente por enviar con esos filtros "
                                              "(ya se enviaron o los datos son inválidos)."}
            self.activo = True
            self.pausado = False
            self.motivo_pausa = ""
            self._detener.clear()
            self._reanudar.set()
            self.inicio = _ahora()
            self.canales = {k: {"total": len(v), "hechos": 0, "enviados": 0, "errores": 0,
                                "activo": True, "proximo": 0, "texto": "Preparando…"} for k, v in colas.items()}
            self.hilos = []
            if "correo" in colas:
                self.hilos.append(threading.Thread(target=self._hilo_correo, args=(colas["correo"], mensaje, cfg),
                                                   daemon=True))
            if "sms" in colas:
                self.hilos.append(threading.Thread(target=self._hilo_sms, args=(colas["sms"], mensaje, cfg),
                                                   daemon=True))
            resumen = ", ".join(f"{len(v)} {'correos' if k == 'correo' else 'SMS'}" for k, v in colas.items())
            self.registrar("info", f"Inicia el envío: {resumen}.")
            for h in self.hilos:
                h.start()
            threading.Thread(target=self._vigilar_fin, daemon=True).start()
            self.alm.guardar_sesion()
            return {"ok": True}

    def _vigilar_fin(self) -> None:
        for h in self.hilos:
            h.join()
        with self._lock:
            # Lo que quedó en cola (por detener) vuelve a pendiente
            for d in self.alm.destinatarios:
                for pref in ("correo", "sms"):
                    if d.get(f"{pref}_estado") in ("en_cola", "enviando"):
                        d[f"{pref}_estado"] = "pendiente"
            self.activo = False
            self.pausado = False
            self.motivo_pausa = ""
        self.alm.guardar_sesion()
        partes = []
        for k, c in self.canales.items():
            nombre = "Correos" if k == "correo" else "SMS"
            partes.append(f"{nombre}: {c['enviados']} enviados, {c['errores']} con error")
        detenido = self._detener.is_set()
        self.registrar("ok" if not detenido else "aviso",
                       ("Envío detenido. " if detenido else "Envío terminado. ") + " · ".join(partes))

    def _contar(self, canal: str, ok: bool) -> None:
        with self._lock:
            c = self.canales[canal]
            c["hechos"] += 1
            c["enviados" if ok else "errores"] += 1
            self.rev += 1

    def _fin_canal(self, canal: str, texto: str) -> None:
        with self._lock:
            self.canales[canal]["activo"] = False
            self.canales[canal]["texto"] = texto
            self.canales[canal]["proximo"] = 0
            self.rev += 1

    # -- hilo de correo --------------------------------------------------------------
    def _hilo_correo(self, cola: list[dict], msg: dict, cfg: dict) -> None:
        outlook.com_inicio()
        try:
            try:
                emisor = outlook.EmisorOutlook(cfg["correo_modo"], cfg["correo_buzon"], cfg["correo_cuenta"])
            except Exception as e:
                self.registrar("error", f"Correo: {e}")
                for d in cola:
                    self._marcar(d, "correo", "pendiente")
                self._fin_canal("correo", f"No se pudo iniciar: {e}")
                return
            adjuntos = [a["ruta"] for a in self.alm.adjuntos]
            lote = max(1, int(cfg["correo_lote"] or 50))
            errores_seguidos = 0
            self._estado_canal("correo", texto="Enviando")
            for i, d in enumerate(cola):
                if not self._esperar_pausa():
                    break
                if i > 0 and i % lote == 0:
                    self.registrar("info", f"Correo: tanda de {lote} completada, pausa de {_dur(cfg['correo_pausa_lote'])}.")
                    if not self._esperar(float(cfg["correo_pausa_lote"]), "correo", "Pausa entre tandas"):
                        break
                self._marcar(d, "correo", "enviando")
                asunto, html = render_correo(msg["asunto"], msg["html"], d)
                intento = 0
                while True:
                    try:
                        emisor.enviar(d["correo"], asunto, html, adjuntos)
                        self._marcar(d, "correo", "enviado")
                        self._contar("correo", True)
                        self.alm.bitacora("Correo", d, "Enviado", referencia=asunto)
                        errores_seguidos = 0
                        break
                    except Exception as e:
                        intento += 1
                        if outlook.es_error_conexion(e) and intento < 3:
                            self.registrar("aviso", f"Se perdió la conexión con Outlook; reintento {intento}/2 en 15 s…")
                            if not self._esperar(15, "correo", "Reconectando con Outlook"):
                                break
                            try:
                                emisor.reconectar()
                            except Exception:
                                pass
                            continue
                        detalle = _texto_error(e)
                        self._marcar(d, "correo", "error", detalle)
                        self._contar("correo", False)
                        self.alm.bitacora("Correo", d, "Error", detalle, asunto)
                        self.registrar("error", f"Correo a {d['correo']}: {detalle}")
                        errores_seguidos += 1
                        break
                self.alm.guardar_sesion()
                if self._detener.is_set():
                    break
                if errores_seguidos >= 5:
                    self.pausar("5 correos seguidos fallaron. Revisa Outlook y reanuda.")
                    errores_seguidos = 0
                if i < len(cola) - 1:
                    espera = random.uniform(float(cfg["correo_pausa_min"]), float(cfg["correo_pausa_max"]))
                    if not self._esperar(espera, "correo", "Enviando"):
                        break
            self._fin_canal("correo", "Detenido" if self._detener.is_set() else "Terminado")
        finally:
            outlook.com_fin()

    # -- hilo de SMS -------------------------------------------------------------------
    def _esperar_horario(self, cfg: dict) -> bool:
        if not cfg.get("sms_horario"):
            return True
        hi, mi = _hhmm(cfg.get("sms_hora_inicio"), "09:00")
        hf, mf = _hhmm(cfg.get("sms_hora_fin"), "20:00")
        ahora = datetime.now()
        ini = ahora.replace(hour=hi, minute=mi, second=0, microsecond=0)
        fin = ahora.replace(hour=hf, minute=mf, second=0, microsecond=0)
        if ini <= ahora < fin:
            return True
        siguiente = ini if ahora < ini else ini + timedelta(days=1)
        texto = f"Fuera de horario; continúa {'mañana ' if siguiente.date() > ahora.date() else ''}a las {siguiente:%H:%M}"
        self.registrar("aviso", f"SMS: {texto}.")
        return self._esperar((siguiente - ahora).total_seconds(), "sms", texto)

    def _hilo_sms(self, cola: list[dict], msg: dict, cfg: dict) -> None:
        pas = Pasarela(cfg)
        try:
            pas.estado()
        except ErrorPasarela as e:
            self.registrar("error", f"SMS: {e}")
            for d in cola:
                self._marcar(d, "sms", "pendiente")
            self._fin_canal("sms", "Sin conexión con el celular")
            return
        lote = max(1, int(cfg["sms_lote"] or 100))
        self._estado_canal("sms", texto="Enviando")
        enviados_en_lote = 0
        for i, d in enumerate(cola):
            if not self._esperar_pausa():
                break
            if not self._esperar_horario(cfg):
                break
            if enviados_en_lote >= lote:
                enviados_en_lote = 0
                self.registrar("info", f"SMS: tanda de {lote} completada, pausa de {_dur(cfg['sms_pausa_lote'])}.")
                if not self._esperar(float(cfg["sms_pausa_lote"]), "sms", "Pausa entre tandas"):
                    break
            self._marcar(d, "sms", "enviando")
            texto = render_sms(msg["sms"], d, cfg)
            intento = 0
            while True:
                try:
                    r = pas.enviar(d["telefono"], texto)
                    self._marcar(d, "sms", "enviado", "" if r["estado"] in ("Pending", "Processed", "Sent")
                                 else r["estado"], sms_id=r["id"])
                    self._contar("sms", True)
                    self.alm.bitacora("SMS", d, "Enviado", referencia=r["id"])
                    enviados_en_lote += 1
                    break
                except ErrorPasarela as e:
                    intento += 1
                    sin_conexion = str(e).startswith("No hay conexión")
                    if sin_conexion and intento <= 3:
                        self.registrar("aviso", f"SMS: sin conexión con el celular, reintento {intento}/3 en 20 s…")
                        if not self._esperar(20, "sms", "Reconectando con el celular"):
                            break
                        try:
                            pas.preparar()
                        except ErrorPasarela:
                            pass
                        continue
                    if sin_conexion:
                        self._marcar(d, "sms", "pendiente")
                        self.pausar("Se perdió la conexión con el celular. Revísalo y presiona Reanudar.")
                        if not self._esperar_pausa():
                            break
                        intento = 0
                        try:
                            pas.preparar()
                        except ErrorPasarela:
                            pass
                        self._marcar(d, "sms", "enviando")
                        continue
                    self._marcar(d, "sms", "error", str(e))
                    self._contar("sms", False)
                    self.alm.bitacora("SMS", d, "Error", str(e))
                    self.registrar("error", f"SMS a {d['telefono']}: {e}")
                    break
            self.alm.guardar_sesion()
            if self._detener.is_set():
                break
            if i < len(cola) - 1:
                espera = random.uniform(float(cfg["sms_pausa_min"]), float(cfg["sms_pausa_max"]))
                if not self._esperar(espera, "sms", "Enviando"):
                    break
        self._fin_canal("sms", "Detenido" if self._detener.is_set() else "Terminado")

    # -- consulta de entregas SMS -----------------------------------------------------
    def refrescar_sms(self) -> dict:
        if self.refrescando_sms:
            return {"ok": False, "error": "Ya se están consultando los estados."}
        pendientes = [d for d in self.alm.destinatarios if d.get("sms_id") and d.get("sms_estado") == "enviado"]
        if not pendientes:
            return {"ok": False, "error": "No hay SMS enviados por confirmar."}
        self.refrescando_sms = True
        threading.Thread(target=self._refrescar, args=(pendientes,), daemon=True).start()
        return {"ok": True, "total": len(pendientes)}

    def _refrescar(self, pendientes: list[dict]) -> None:
        entregados = fallidos = 0
        try:
            pas = Pasarela(dict(self.alm.config))
            pas.preparar()
            for d in pendientes:
                r = pas.consultar(d["sms_id"])
                if not r:
                    continue
                if r["estado"] == "Delivered":
                    self._marcar(d, "sms", "entregado", "Entregado al destinatario")
                    entregados += 1
                elif r["estado"] == "Failed":
                    self._marcar(d, "sms", "error", r["detalle"])
                    self.alm.bitacora("SMS", d, "Error (confirmación)", r["detalle"], d["sms_id"])
                    fallidos += 1
            self.alm.guardar_sesion()
            self.registrar("info", f"Estados SMS actualizados: {entregados} entregados, {fallidos} fallidos.")
        except ErrorPasarela as e:
            self.registrar("error", f"No se pudieron consultar los estados SMS: {e}")
        finally:
            self.refrescando_sms = False
            self.tocar()


def _texto_error(e: Exception) -> str:
    """Mensaje legible de una excepción COM."""
    try:
        if getattr(e, "excepinfo", None) and e.excepinfo[2]:
            return str(e.excepinfo[2]).strip()
        if len(e.args) >= 3 and isinstance(e.args[2], tuple) and e.args[2][2]:
            return str(e.args[2][2]).strip()
    except Exception:
        pass
    return str(e)[:300]


def _dur(seg) -> str:
    seg = int(float(seg or 0))
    return f"{seg // 60} min" + (f" {seg % 60} s" if seg % 60 else "") if seg >= 60 else f"{seg} s"
