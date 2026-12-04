"""
Envío de correo mediante Outlook clásico (COM), basado en el agente de
recibos de nómina. Permite enviar desde un buzón compartido
(SentOnBehalfOfName) o desde una cuenta propia configurada en Outlook.

Cada hilo que use COM debe llamar a `com_inicio()` / `com_fin()`.
"""
from __future__ import annotations

import os

import pythoncom
import win32com.client

OL_MAIL_ITEM = 0
OL_FOLDER_SENT = 5
PR_SMTP = "http://schemas.microsoft.com/mapi/proptag/0x39FE001E"


def com_inicio() -> None:
    pythoncom.CoInitialize()


def com_fin() -> None:
    try:
        pythoncom.CoUninitialize()
    except Exception:
        pass


def conectar():
    try:
        return win32com.client.Dispatch("Outlook.Application")
    except Exception as e:
        raise RuntimeError(
            "No se pudo conectar con Outlook. Verifica que Outlook clásico esté instalado "
            "y que hayas iniciado sesión al menos una vez."
        ) from e


def listar_cuentas() -> dict:
    """Cuentas configuradas y buzones (stores) visibles en Outlook."""
    com_inicio()
    try:
        ol = conectar()
        ses = ol.Session
        cuentas = []
        for acc in ses.Accounts:
            try:
                cuentas.append({"smtp": acc.SmtpAddress or "", "nombre": acc.DisplayName or ""})
            except Exception:
                pass
        buzones = []
        for st in ses.Stores:
            try:
                nombre = st.DisplayName or ""
                if nombre and not nombre.lower().endswith((".pst", ".ost")):
                    buzones.append(nombre)
            except Exception:
                pass
        return {"ok": True, "cuentas": cuentas, "buzones": buzones}
    except Exception as e:
        return {"ok": False, "error": str(e), "cuentas": [], "buzones": []}
    finally:
        com_fin()


class EmisorOutlook:
    """Se crea dentro del hilo que envía (después de com_inicio)."""

    def __init__(self, modo: str, buzon: str, cuenta: str) -> None:
        self.modo = modo
        self.buzon = (buzon or "").strip()
        self.cuenta_smtp = (cuenta or "").strip()
        self.reconectar()

    def reconectar(self) -> None:
        self.ol = conectar()
        self.cuenta = None
        self.carpeta_enviados = None
        if self.modo == "propia" and self.cuenta_smtp:
            for acc in self.ol.Session.Accounts:
                try:
                    if (acc.SmtpAddress or "").lower() == self.cuenta_smtp.lower():
                        self.cuenta = acc
                        break
                except Exception:
                    pass
            if self.cuenta is None:
                raise RuntimeError(f"La cuenta '{self.cuenta_smtp}' no está configurada en este Outlook.")
        if self.modo == "compartido":
            if not self.buzon:
                raise RuntimeError("Escribe el buzón compartido en Configuración.")
            self.carpeta_enviados = self._carpeta_enviados_compartida()

    def _carpeta_enviados_compartida(self):
        """Si el buzón compartido está agregado en Outlook, guarda los enviados ahí."""
        termino = self.buzon.lower()
        for st in self.ol.Session.Stores:
            try:
                nombre = (st.DisplayName or "").strip().lower()
                if termino == nombre or termino in nombre or (
                        "@" in termino and termino.split("@")[0] in nombre):
                    return st.GetDefaultFolder(OL_FOLDER_SENT)
            except Exception:
                continue
        return None

    def enviar(self, para: str, asunto: str, html: str, adjuntos: list[str]) -> None:
        mail = self.ol.CreateItem(OL_MAIL_ITEM)
        mail.To = para
        mail.Subject = asunto
        mail.HTMLBody = html
        if self.modo == "compartido":
            mail.SentOnBehalfOfName = self.buzon
            if self.carpeta_enviados is not None:
                try:
                    mail.SaveSentMessageFolder = self.carpeta_enviados
                except Exception:
                    pass
        elif self.cuenta is not None:
            try:
                mail.SendUsingAccount = self.cuenta
            except Exception:
                # Algunas versiones de pywin32 no permiten asignarla directamente
                mail._oleobj_.Invoke(*(64209, 0, 8, 0, self.cuenta))
        for ruta in adjuntos:
            if not os.path.isfile(ruta):
                raise RuntimeError(f"No se encontró el adjunto: {os.path.basename(ruta)}")
            mail.Attachments.Add(Source=ruta)
        mail.Send()


def html_correo(cuerpo: str) -> str:
    """Envuelve el cuerpo con estilos compatibles con Outlook."""
    return (
        "<html><head><meta charset='utf-8'></head>"
        "<body style=\"font-family:'Segoe UI',Calibri,Arial,sans-serif;font-size:11pt;color:#1f2a27;line-height:1.5\">"
        f"{cuerpo}</body></html>"
    )


def es_error_conexion(e: Exception) -> bool:
    """Errores típicos cuando Outlook se cierra o el RPC se cae."""
    codigo = getattr(e, "hresult", None) or (e.args[0] if e.args and isinstance(e.args[0], int) else None)
    return codigo in (-2147023174, -2147023170, -2147417848, -2147221021, -2147023179)
