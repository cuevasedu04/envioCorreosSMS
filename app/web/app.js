"use strict";
/* ==========================================================================
   Envío de Correos y SMS — interfaz
   ========================================================================== */

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

const ICONOS = {
  sliders: '<line x1="21" x2="14" y1="4" y2="4"/><line x1="10" x2="3" y1="4" y2="4"/><line x1="21" x2="12" y1="12" y2="12"/><line x1="8" x2="3" y1="12" y2="12"/><line x1="21" x2="16" y1="20" y2="20"/><line x1="12" x2="3" y1="20" y2="20"/><line x1="14" x2="14" y1="2" y2="6"/><line x1="8" x2="8" y1="10" y2="14"/><line x1="16" x2="16" y1="18" y2="22"/>',
  clipboard: '<rect width="8" height="4" x="8" y="2" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  trash: '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>',
  save: '<path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/>',
  mail: '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
  message: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  bold: '<path d="M6 12h9a4 4 0 0 1 0 8H7a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h7a4 4 0 0 1 0 8"/>',
  italic: '<line x1="19" x2="10" y1="4" y2="4"/><line x1="14" x2="5" y1="20" y2="20"/><line x1="15" x2="9" y1="4" y2="20"/>',
  underline: '<path d="M6 4v6a6 6 0 0 0 12 0V4"/><line x1="4" x2="20" y1="20" y2="20"/>',
  list: '<line x1="8" x2="21" y1="6" y2="6"/><line x1="8" x2="21" y1="12" y2="12"/><line x1="8" x2="21" y1="18" y2="18"/><line x1="3" x2="3.01" y1="6" y2="6"/><line x1="3" x2="3.01" y1="12" y2="12"/><line x1="3" x2="3.01" y1="18" y2="18"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
  paperclip: '<path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/>',
  eye: '<path d="M2.06 12.35a1 1 0 0 1 0-.7 10.75 10.75 0 0 1 19.88 0 1 1 0 0 1 0 .7 10.75 10.75 0 0 1-19.88 0"/><circle cx="12" cy="12" r="3"/>',
  send: '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
  play: '<polygon points="6 3 20 12 6 21 6 3"/>',
  pause: '<rect x="14" y="4" width="4" height="16" rx="1"/><rect x="6" y="4" width="4" height="16" rx="1"/>',
  square: '<rect width="14" height="14" x="5" y="5" rx="2"/>',
  flask: '<path d="M10 2v7.31"/><path d="M14 9.3V2"/><path d="M8.5 2h7"/><path d="M14 9.3a6.5 6.5 0 1 1-4 0"/><path d="M5.52 16h12.96"/>',
  zap: '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
  refresh: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/>',
  folder: '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
  clock: '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
  phone: '<rect width="14" height="20" x="5" y="2" rx="2"/><path d="M12 18h.01"/>',
  usb: '<circle cx="10" cy="7" r="1"/><circle cx="4" cy="20" r="1"/><path d="M4.7 19.3 19 5"/><path d="m21 3-3 1 2 2Z"/><path d="M9.26 7.68 5 12l2 5"/><path d="m10 14 5 2 3.5-3.5"/><path d="m18 12 1-1 1 1-1 1Z"/>',
  wifi: '<path d="M12 20h.01"/><path d="M2 8.82a15 15 0 0 1 20 0"/><path d="M5 12.86a10 10 0 0 1 14 0"/><path d="M8.5 16.43a5 5 0 0 1 7 0"/>',
  info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
  alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
  pencil: '<path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/>',
  loader: '<path d="M21 12a9 9 0 1 1-6.22-8.56"/>',
};
const icono = (n, cls = "") => `<svg class="i ${cls}" viewBox="0 0 24 24" aria-hidden="true">${ICONOS[n] || ""}</svg>`;
function pintarIconos(raiz = document) {
  $$("[data-i]", raiz).forEach((el) => { el.outerHTML = icono(el.dataset.i).replace("<svg", `<svg style="${el.getAttribute("style") || ""}"`); });
}

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const ETIQ = { pendiente: "Pendiente", en_cola: "En cola", enviando: "Enviando", enviado: "Enviado", entregado: "Entregado", error: "Error", invalido: "Dato inválido", omitido: "Omitido" };

/* ------------------------------ Estado ------------------------------ */
const S = {
  config: {}, plantillas: [], destinatarios: [], adjuntos: [], envio: { activo: false, canales: {} },
  rev: -1, seq: 0, filtro: "todos", busqueda: "", canales: new Set(["correo", "sms"]),
  prevTab: "sms", outlook: null, celular: null, adb: true,
};

/* ------------------------------ API ------------------------------ */
async function api(ruta, datos = {}) {
  try {
    const r = await fetch("/api/" + ruta, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(datos) });
    const j = await r.json();
    return j;
  } catch (e) {
    return { ok: false, error: "No hay comunicación con el programa. Ciérralo y vuelve a abrirlo." };
  }
}

/* ------------------------------ Avisos ------------------------------ */
function toast(texto, tipo = "ok", ms = 4200) {
  const t = document.createElement("div");
  t.className = "toast " + tipo;
  t.innerHTML = icono(tipo === "ok" ? "check" : tipo === "error" ? "alert" : "info") + `<div>${esc(texto)}</div>`;
  $("#toasts").appendChild(t);
  setTimeout(() => { t.style.transition = "opacity .3s"; t.style.opacity = "0"; setTimeout(() => t.remove(), 300); }, ms);
}

function modal(titulo, cuerpoHtml, botones) {
  return new Promise((resolver) => {
    $("#modal-titulo").textContent = titulo;
    $("#modal-cuerpo").innerHTML = cuerpoHtml;
    const acc = $("#modal-acciones");
    acc.innerHTML = "";
    botones.forEach((b) => {
      const el = document.createElement("button");
      el.className = "btn " + (b.clase || "");
      el.textContent = b.texto;
      el.onclick = () => { cerrar(); resolver(b.valor !== undefined ? b.valor : b.texto); };
      acc.appendChild(el);
    });
    const fondo = $("#modal");
    fondo.classList.add("visible");
    const enfocable = $("#modal-cuerpo input");
    setTimeout(() => (enfocable || acc.lastChild)?.focus(), 30);
    function cerrar() { fondo.classList.remove("visible"); document.removeEventListener("keydown", tecla); }
    function tecla(e) {
      if (e.key === "Escape") { cerrar(); resolver(null); }
      if (e.key === "Enter" && e.target.tagName === "INPUT") { e.preventDefault(); acc.lastChild.click(); }
    }
    document.addEventListener("keydown", tecla);
  });
}

/* ------------------------------ Navegación ------------------------------ */
function irA(pagina) {
  $$(".nav").forEach((b) => b.classList.toggle("activo", b.dataset.pagina === pagina));
  $$(".pagina").forEach((p) => p.classList.toggle("activa", p.id === "p-" + pagina));
  if (pagina === "mensaje") { llenarPrevDest(); vistaPrevia(); }
  if (pagina === "envio") pintarEnvio();
}
$$(".nav").forEach((b) => b.addEventListener("click", () => irA(b.dataset.pagina)));
$$("[data-ir]").forEach((b) => b.addEventListener("click", () => irA(b.dataset.ir)));

/* ==========================================================================
   1. DESTINATARIOS
   ========================================================================== */
function duplicados() {
  const c = {}, t = {};
  S.destinatarios.forEach((d) => {
    if (d.correo) c[d.correo] = (c[d.correo] || 0) + 1;
    if (d.telefono) t[d.telefono] = (t[d.telefono] || 0) + 1;
  });
  return { c, t };
}
const tieneProblema = (d, dup) => !d.correo_ok || !d.telefono_ok || (d.correo && dup.c[d.correo] > 1) || (d.telefono && dup.t[d.telefono] > 1);

const FILTROS = [
  ["todos", "Todos", () => true],
  ["sel", "Seleccionados", (d) => d.sel],
  ["problemas", "Con datos a revisar", (d, dup) => tieneProblema(d, dup)],
  ["correo_ok", "Correo enviado", (d) => d.correo_estado === "enviado"],
  ["correo_falta", "Correo sin enviar", (d) => d.correo_estado !== "enviado"],
  ["sms_ok", "SMS enviado", (d) => ["enviado", "entregado"].includes(d.sms_estado)],
  ["sms_falta", "SMS sin enviar", (d) => !["enviado", "entregado"].includes(d.sms_estado)],
  ["errores", "Con error", (d) => d.correo_estado === "error" || d.sms_estado === "error"],
];

function visibles() {
  const dup = duplicados();
  const f = FILTROS.find((x) => x[0] === S.filtro)[2];
  const q = S.busqueda.trim().toLowerCase();
  const qn = q.replace(/\D/g, "");
  return S.destinatarios.filter((d) => f(d, dup) && (!q ||
    d.nombre.toLowerCase().includes(q) || d.correo.includes(q) ||
    (qn.length >= 3 && (d.telefono + (d.telefono_original || "")).replace(/\D/g, "").includes(qn))));
}

function fmtTel(e) { return e && e.length === 13 ? `${e.slice(3, 5)} ${e.slice(5, 9)} ${e.slice(9)}` : e || ""; }

function pintarDestinatarios() {
  const ds = S.destinatarios;
  const dup = duplicados();
  const sel = ds.filter((d) => d.sel).length;
  const prob = ds.filter((d) => tieneProblema(d, dup)).length;
  $("#kpis").innerHTML = [
    ["Personas en la lista", ds.length, ""],
    ["Seleccionadas", sel, ""],
    ["Correos válidos", ds.filter((d) => d.correo_ok).length, ""],
    ["Teléfonos válidos", ds.filter((d) => d.telefono_ok).length, ""],
    ["Datos a revisar", prob, prob ? "alerta" : ""],
  ].map(([l, v, c]) => `<div class="kpi ${c}"><span>${l}</span><b>${v.toLocaleString("es-MX")}</b></div>`).join("");

  $("#filtros").innerHTML = FILTROS.map(([k, l, f]) => {
    const n = ds.filter((d) => f(d, dup)).length;
    if (k !== "todos" && k !== "sel" && n === 0 && S.filtro !== k) return "";
    return `<button class="chip ${S.filtro === k ? "activo" : ""}" data-filtro="${k}">${l}<span class="n">${n}</span></button>`;
  }).join("");

  const v = visibles();
  const filas = v.map((d, i) => {
    const cDup = d.correo && dup.c[d.correo] > 1, tDup = d.telefono && dup.t[d.telefono] > 1;
    const correo = d.correo_ok ? esc(d.correo) + (cDup ? '<span class="dup">Repetido en la lista</span>' : "")
      : `<span class="malo">${esc(d.correo) || "—"}<small>${d.correo ? "Formato incorrecto" : "Sin correo"}</small></span>`;
    const tel = d.telefono_ok ? fmtTel(d.telefono) + (tDup ? '<span class="dup">Repetido en la lista</span>' : "")
      : `<span class="malo">${esc(d.telefono_original) || "—"}<small>${d.telefono_original ? "Debe tener 10 dígitos" : "Sin teléfono"}</small></span>`;
    const pill = (e, det) => `<span class="pill ${e}" title="${esc(det || "")}">${ETIQ[e] || e}</span>`;
    return `<tr data-id="${d.id}" class="${d.sel ? "" : "nosel"}">
      <td><input type="checkbox" class="check fila-check" ${d.sel ? "checked" : ""}></td>
      <td class="num">${ds.indexOf(d) + 1}</td>
      <td class="seleccionable">${esc(d.nombre) || '<span class="texto-muted">Sin nombre</span>'}</td>
      <td class="mono seleccionable">${correo}</td>
      <td class="mono seleccionable">${tel}</td>
      <td>${pill(d.correo_estado, d.correo_detalle || d.correo_fecha)}</td>
      <td>${pill(d.sms_estado, d.sms_detalle || d.sms_fecha)}</td>
      <td><button class="btn chico icono fantasma btn-editar" title="Corregir datos">${icono("pencil")}</button></td>
    </tr>`;
  });
  $("#tbody").innerHTML = filas.join("");
  $("#vacio").classList.toggle("oculto", ds.length > 0);
  const selVis = v.filter((d) => d.sel).length;
  const ct = $("#check-todos");
  ct.checked = v.length > 0 && selVis === v.length;
  ct.indeterminate = selVis > 0 && selVis < v.length;
  $("#pie-tabla").textContent = ds.length ? `Mostrando ${v.length} de ${ds.length} · ${sel} seleccionadas` : "";
  const nt = $("#nav-total");
  nt.textContent = ds.length;
  nt.classList.toggle("oculto", !ds.length);
}

async function agregarPegado() {
  const texto = $("#pegar").value;
  if (!texto.trim()) { toast("Primero pega las filas copiadas de Excel.", "info"); $("#pegar").focus(); return; }
  let modo = "agregar";
  if (S.destinatarios.length) {
    modo = await modal("Ya hay personas en la lista",
      `<p>La lista actual tiene <b>${S.destinatarios.length}</b> personas. ¿Qué quieres hacer con las nuevas filas?</p>
       <p class="ayuda">Al agregar se omiten automáticamente las filas repetidas (mismo correo y teléfono).</p>`,
      [{ texto: "Cancelar", valor: null }, { texto: "Reemplazar la lista", valor: "reemplazar", clase: "peligro" },
       { texto: "Agregar a la lista", valor: "agregar", clase: "oro" }]);
    if (!modo) return;
  }
  const r = await api("pegar", { texto, modo });
  if (!r.ok) return toast(r.error, "error");
  S.destinatarios = r.destinatarios;
  $("#pegar").value = "";
  pintarDestinatarios();
  let msg = `Se agregaron ${r.agregados} personas.`;
  if (r.repetidos) msg += ` ${r.repetidos} repetidas se omitieron.`;
  if (r.encabezado) msg += " Se ignoró la fila de encabezados.";
  toast(msg, r.agregados ? "ok" : "info");
}
$("#btn-agregar").addEventListener("click", agregarPegado);
$("#pegar").addEventListener("paste", () => setTimeout(agregarPegado, 60));

$("#filtros").addEventListener("click", (e) => {
  const b = e.target.closest("[data-filtro]");
  if (b) { S.filtro = b.dataset.filtro; pintarDestinatarios(); }
});
$("#buscar").addEventListener("input", (e) => { S.busqueda = e.target.value; pintarDestinatarios(); });

async function seleccionar(ids, valor) {
  const r = await api("destinatarios", { accion: "seleccionar", ids, valor });
  if (r.ok) { S.destinatarios = r.destinatarios; pintarDestinatarios(); }
}
$("#tbody").addEventListener("change", (e) => {
  if (!e.target.classList.contains("fila-check")) return;
  seleccionar([+e.target.closest("tr").dataset.id], e.target.checked);
});
$("#check-todos").addEventListener("change", (e) => seleccionar(visibles().map((d) => d.id), e.target.checked));
$("#btn-sel-todos").addEventListener("click", () => seleccionar(visibles().map((d) => d.id), true));
$("#btn-sel-ninguno").addEventListener("click", () => seleccionar(S.destinatarios.map((d) => d.id), false));

$("#btn-eliminar").addEventListener("click", async () => {
  const ids = S.destinatarios.filter((d) => d.sel).map((d) => d.id);
  if (!ids.length) return toast("No hay personas seleccionadas.", "info");
  const ok = await modal("Eliminar personas", `<p>¿Quitar de la lista a las <b>${ids.length}</b> personas seleccionadas?</p>`,
    [{ texto: "Cancelar", valor: false }, { texto: "Eliminar", valor: true, clase: "peligro" }]);
  if (!ok) return;
  const r = await api("destinatarios", { accion: "eliminar", ids });
  if (!r.ok) return toast(r.error, "error");
  S.destinatarios = r.destinatarios; pintarDestinatarios();
});
$("#btn-limpiar").addEventListener("click", async () => {
  if (!S.destinatarios.length) return;
  const ok = await modal("Vaciar la lista", "<p>Se quitarán todas las personas y sus estados de envío. Las bitácoras ya guardadas no se borran.</p>",
    [{ texto: "Cancelar", valor: false }, { texto: "Vaciar lista", valor: true, clase: "peligro" }]);
  if (!ok) return;
  const r = await api("destinatarios", { accion: "limpiar" });
  if (!r.ok) return toast(r.error, "error");
  S.destinatarios = r.destinatarios; pintarDestinatarios();
});

$("#tbody").addEventListener("click", async (e) => {
  if (!e.target.closest(".btn-editar")) return;
  const id = +e.target.closest("tr").dataset.id;
  const d = S.destinatarios.find((x) => x.id === id);
  const res = await modal("Corregir datos",
    `<div class="campos">
      <label class="campo ancho">Nombre<input class="input" id="ed-nombre" value="${esc(d.nombre)}"></label>
      <label class="campo ancho">Correo<input class="input" id="ed-correo" value="${esc(d.correo)}"></label>
      <label class="campo ancho">Teléfono (10 dígitos)<input class="input" id="ed-tel" value="${esc(d.telefono ? d.telefono.slice(3) : d.telefono_original)}"></label>
      ${d.correo_estado !== "pendiente" || d.sms_estado !== "pendiente" ? `<label class="interruptor ancho"><input type="checkbox" id="ed-reiniciar"><span class="pista"></span>Marcar como pendiente para volver a enviarle</label>` : ""}
    </div>`,
    [{ texto: "Cancelar", valor: null }, { texto: "Guardar", clase: "oro", valor: "ok" }]);
  if (!res) return;
  const campos = { nombre: $("#ed-nombre").value, correo: $("#ed-correo").value, telefono: $("#ed-tel").value };
  const reiniciar = $("#ed-reiniciar")?.checked;
  let r = await api("destinatarios", { accion: "editar", ids: [id], campos });
  if (r.ok && reiniciar) r = await api("destinatarios", { accion: "reiniciar", ids: [id], canal: "ambos" });
  if (!r.ok) return toast(r.error, "error");
  S.destinatarios = r.destinatarios; pintarDestinatarios();
  toast("Datos actualizados.");
});

/* ==========================================================================
   2. MENSAJE
   ========================================================================== */
const VARS = ["nombre", "primer_nombre", "correo", "telefono"];
const editor = $("#editor");
let rangoEditor = null;

$$(".vars").forEach((cont) => {
  VARS.forEach((v) => {
    const b = document.createElement("button");
    b.className = "var"; b.type = "button"; b.textContent = `{${v}}`;
    b.title = { nombre: "Nombre completo", primer_nombre: "Solo el primer nombre", correo: "Correo de la persona", telefono: "Teléfono de la persona" }[v];
    b.addEventListener("mousedown", (e) => e.preventDefault());
    b.addEventListener("click", () => insertarVariable(cont.dataset.destino, `{${v}}`));
    cont.appendChild(b);
  });
});

function insertarVariable(destino, texto) {
  if (destino === "sms") {
    const t = $("#sms");
    const [a, b] = [t.selectionStart ?? t.value.length, t.selectionEnd ?? t.value.length];
    t.value = t.value.slice(0, a) + texto + t.value.slice(b);
    t.focus(); t.selectionStart = t.selectionEnd = a + texto.length;
    alCambiarMensaje();
  } else {
    editor.focus();
    if (rangoEditor) { const s = getSelection(); s.removeAllRanges(); s.addRange(rangoEditor); }
    document.execCommand("insertText", false, texto);
  }
}
document.addEventListener("selectionchange", () => {
  const s = getSelection();
  if (s.rangeCount && editor.contains(s.anchorNode)) rangoEditor = s.getRangeAt(0).cloneRange();
});

$$(".herramientas [data-cmd]").forEach((b) => {
  b.addEventListener("mousedown", (e) => e.preventDefault());
  b.addEventListener("click", async () => {
    const cmd = b.dataset.cmd;
    if (cmd === "createLink") {
      const guardado = rangoEditor;
      const url = await modal("Insertar enlace", `<label class="campo">Dirección (de preferencia el sitio oficial)<input class="input" id="url-link" placeholder="https://"></label>`,
        [{ texto: "Cancelar", valor: null }, { texto: "Insertar", clase: "oro", valor: "ok" }]) && $("#url-link").value.trim();
      if (!url) return;
      editor.focus();
      if (guardado) { const s = getSelection(); s.removeAllRanges(); s.addRange(guardado); }
      if (getSelection().isCollapsed) document.execCommand("insertHTML", false, `<a href="${esc(url)}">${esc(url)}</a>`);
      else document.execCommand("createLink", false, url);
    } else {
      document.execCommand(cmd, false, null);
    }
    alCambiarMensaje();
  });
});
$("#color-texto").addEventListener("change", (e) => {
  if (!e.target.value) return;
  editor.focus();
  if (rangoEditor) { const s = getSelection(); s.removeAllRanges(); s.addRange(rangoEditor); }
  document.execCommand("foreColor", false, e.target.value);
  e.target.value = "";
  alCambiarMensaje();
});
// Al pegar en el editor se conserva solo formato básico (lo de Word trae estilos que rompen el correo)
editor.addEventListener("paste", (e) => {
  const html = e.clipboardData.getData("text/html");
  const texto = e.clipboardData.getData("text/plain");
  e.preventDefault();
  if (html) document.execCommand("insertHTML", false, limpiarHtml(html));
  else document.execCommand("insertHTML", false, esc(texto).split(/\r?\n\r?\n/).map((p) => `<p>${p.replace(/\r?\n/g, "<br>")}</p>`).join(""));
});
function limpiarHtml(html) {
  const doc = new DOMParser().parseFromString(html, "text/html");
  const PERMITIDAS = new Set(["P", "BR", "B", "STRONG", "I", "EM", "U", "UL", "OL", "LI", "A", "DIV", "SPAN", "TABLE", "TR", "TD", "TH", "TBODY", "THEAD", "H1", "H2", "H3"]);
  const recorrer = (n) => {
    [...n.childNodes].forEach((h) => {
      if (h.nodeType === 8) { h.remove(); return; }
      if (h.nodeType !== 1) return;
      if (["STYLE", "SCRIPT", "META", "LINK", "XML", "TITLE"].includes(h.tagName)) { h.remove(); return; }
      recorrer(h);
      if (!PERMITIDAS.has(h.tagName)) { h.replaceWith(...h.childNodes); return; }
      [...h.attributes].forEach((a) => { if (!(h.tagName === "A" && a.name === "href")) h.removeAttribute(a.name); });
    });
  };
  recorrer(doc.body);
  return doc.body.innerHTML;
}
editor.addEventListener("input", alCambiarMensaje);
$("#asunto").addEventListener("input", alCambiarMensaje);
$("#sms").addEventListener("input", alCambiarMensaje);

function mensajeActual() {
  return { asunto: $("#asunto").value, html: editor.innerHTML, sms: $("#sms").value };
}
let tGuardarMsg = null, tPrev = null;
function alCambiarMensaje() {
  contadorSms();
  clearTimeout(tGuardarMsg);
  tGuardarMsg = setTimeout(() => { const m = mensajeActual(); guardarConfig({ msg_asunto: m.asunto, msg_html: m.html, msg_sms: m.sms }); }, 800);
  clearTimeout(tPrev);
  tPrev = setTimeout(vistaPrevia, 350);
}

/* --- SMS: mismo cálculo que el programa --- */
const GSM7 = new Set("@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà");
const GSM7EXT = new Set("^{}\\[~]|€");
function quitarAcentos(t) {
  return [...t].map((c) => "ñÑ".includes(c) ? c : c.normalize("NFKD").replace(/[̀-ͯ]/g, "")).join("")
    .replace(/[“”]/g, '"').replace(/[‘’]/g, "'").replace(/[–—]/g, "-").replace(/…/g, "...");
}
function segmentos(t) {
  const chars = [...t];
  if (chars.every((c) => GSM7.has(c) || GSM7EXT.has(c))) {
    const n = chars.reduce((a, c) => a + (GSM7EXT.has(c) ? 2 : 1), 0);
    return { n, seg: Math.max(1, Math.ceil(n / (n <= 160 ? 160 : 153))), cod: "GSM", lim: 160 };
  }
  let n = 0; for (const c of chars) n += c.length;
  return { n, seg: Math.max(1, Math.ceil(n / (n <= 70 ? 70 : 67))), cod: "Unicode", lim: 70 };
}
function primerNombre(n) { return (n || "").split(" ")[0] || ""; }
function renderSms(plantilla, d) {
  let t = plantilla.replace(/\{\s*(nombre|primer_nombre|correo|telefono)\s*\}/gi, (_, k) => ({
    nombre: d.nombre, primer_nombre: primerNombre(d.nombre), correo: d.correo, telefono: fmtTel(d.telefono),
  }[k.toLowerCase()] || ""));
  t = t.includes("\n") ? t.trim() : t.split(/\s+/).join(" ").trim();
  return S.config.sms_quitar_acentos ? quitarAcentos(t) : t;
}
function peorCasoSms() {
  const plantilla = $("#sms").value;
  const ds = S.destinatarios.filter((d) => d.sel);
  if (!ds.length) return { texto: renderSms(plantilla, { nombre: "Nombre Ejemplo", correo: "ejemplo@correo.com", telefono: "+525512345678" }), d: null };
  let peor = null, peorN = -1;
  for (const d of ds) { const t = renderSms(plantilla, d); const s = segmentos(t); if (s.n > peorN) { peor = { texto: t, d }; peorN = s.n; } }
  return peor;
}
function contadorSms() {
  const plantilla = $("#sms").value;
  const { texto, d } = peorCasoSms();
  const s = segmentos(texto);
  const clase = s.seg > 1 ? "mal" : s.n > s.lim - 15 ? "medio" : "ok";
  $("#sms-cuenta").innerHTML = `<b class="${clase}">${s.n}</b> / ${s.lim} caracteres${d ? " <span class='ayuda'>(con el nombre más largo)</span>" : ""}`;
  $("#sms-seg").innerHTML = `<b class="${clase}">${s.seg}</b> ${s.seg === 1 ? "mensaje" : "mensajes por persona"}`;
  const avisos = [];
  if (!plantilla.trim()) avisos.push(["info", "info", "Escribe el texto del SMS (o deja vacío si solo enviarás correo)."]);
  if (s.seg > 1) avisos.push(["mal", "alert", `Se dividirá en ${s.seg} mensajes por persona. Acórtalo a ${s.lim} caracteres para que llegue en uno solo.`]);
  if (s.cod === "Unicode") avisos.push(["", "alert", "Tiene caracteres especiales (emojis, acentos o símbolos): el límite baja a 70 caracteres." + (S.config.sms_quitar_acentos ? "" : " Activa \"Quitar acentos\" en Configuración.")]);
  if (/(bit\.ly|tinyurl|goo\.gl|t\.co\/|cutt\.ly|is\.gd|ow\.ly|rebrand\.ly|shorturl|acortar\.link|tiny\.cc)/i.test(plantilla))
    avisos.push(["mal", "alert", "Los links acortados (bit.ly y similares) hacen que bloqueen el número. Usa el link oficial completo o mándalo por correo."]);
  else if (/(https?:\/\/|www\.)/i.test(plantilla)) avisos.push(["", "info", "Los links en SMS aumentan el riesgo de que lo marquen como spam. Considera mandarlo solo por correo."]);
  if (plantilla.trim() && !/\{\s*(nombre|primer_nombre)\s*\}/i.test(plantilla)) avisos.push(["", "info", "Personaliza el SMS con {primer_nombre}: cientos de textos idénticos parecen spam."]);
  $("#sms-avisos").innerHTML = avisos.map(([c, i, t]) => `<div class="aviso ${c}">${icono(i)}<span>${esc(t)}</span></div>`).join("");
}

/* --- Vista previa --- */
function llenarPrevDest() {
  const sel = $("#prev-dest");
  const actual = sel.value;
  const ds = S.destinatarios.filter((d) => d.sel);
  const lista = (ds.length ? ds : S.destinatarios).slice(0, 1000);
  sel.innerHTML = lista.length ? lista.map((d) => `<option value="${d.id}">${esc(d.nombre || d.correo || d.telefono_original)}</option>`).join("")
    : `<option value="">(Ejemplo — aún no hay personas en la lista)</option>`;
  if (actual && lista.some((d) => String(d.id) === actual)) sel.value = actual;
}
$("#prev-dest").addEventListener("change", vistaPrevia);
$$("[data-prev]").forEach((b) => b.addEventListener("click", () => {
  S.prevTab = b.dataset.prev;
  $$("[data-prev]").forEach((x) => x.classList.toggle("activo", x === b));
  $("#prev-sms").classList.toggle("oculto", S.prevTab !== "sms");
  $("#prev-correo").classList.toggle("oculto", S.prevTab !== "correo");
}));
async function vistaPrevia() {
  const id = +$("#prev-dest").value || null;
  const r = await api("vista-previa", { dest_id: id, mensaje: mensajeActual() });
  if (r.error) return;
  const d = S.destinatarios.find((x) => x.id === id);
  $("#prev-burbuja").textContent = r.sms || "…";
  $("#prev-num").textContent = S.config.sms_numero || "Mensaje";
  $("#prev-para").textContent = d ? `${d.nombre} <${d.correo}>` : "ejemplo@correo.com";
  $("#prev-asunto").textContent = r.asunto || "(sin asunto)";
  $("#prev-iframe").srcdoc = r.html;
}

/* --- Adjuntos --- */
function pintarAdjuntos() {
  $("#lista-adjuntos").innerHTML = S.adjuntos.map((a) => `<div class="adjunto">${icono("paperclip")}<span class="nom">${esc(a.nombre)}</span>
    <small>${(a.tamano / 1024 / 1024).toFixed(a.tamano > 1048576 ? 1 : 2)} MB</small>
    <button class="btn chico icono fantasma peligro" data-quitar="${a.id}" title="Quitar">${icono("x")}</button></div>`).join("");
}
$("#lista-adjuntos").addEventListener("click", async (e) => {
  const b = e.target.closest("[data-quitar]");
  if (!b) return;
  const r = await api("quitar-adjunto", { id: b.dataset.quitar });
  if (!r.ok) return toast(r.error, "error");
  S.adjuntos = r.adjuntos; pintarAdjuntos();
});
const soltar = $("#soltar");
soltar.addEventListener("click", () => $("#archivo").click());
$("#archivo").addEventListener("change", (e) => { subirArchivos(e.target.files); e.target.value = ""; });
soltar.addEventListener("dragover", (e) => { e.preventDefault(); soltar.classList.add("encima"); });
soltar.addEventListener("dragleave", () => soltar.classList.remove("encima"));
soltar.addEventListener("drop", (e) => { e.preventDefault(); soltar.classList.remove("encima"); subirArchivos(e.dataTransfer.files); });
async function subirArchivos(files) {
  for (const f of files) {
    const datos = await new Promise((res) => { const fr = new FileReader(); fr.onload = () => res(fr.result.split(",")[1] || ""); fr.readAsDataURL(f); });
    const r = await api("adjunto", { nombre: f.name, datos });
    if (!r.ok) { toast(r.error, "error"); continue; }
    S.adjuntos = r.adjuntos;
    toast(`Adjunto agregado: ${f.name}`);
  }
  pintarAdjuntos();
}

/* --- Plantillas --- */
function pintarPlantillas(seleccion) {
  const sel = $("#sel-plantilla");
  const actual = seleccion || sel.value;
  sel.innerHTML = `<option value="">Elige una plantilla…</option>` + S.plantillas.map((p) => `<option value="${p.id}">${esc(p.nombre)}</option>`).join("");
  if (S.plantillas.some((p) => p.id === actual)) sel.value = actual;
}
function cargarMensaje(m) {
  $("#asunto").value = m.asunto || "";
  editor.innerHTML = m.html || "";
  $("#sms").value = m.sms || "";
  alCambiarMensaje();
}
$("#btn-cargar-pl").addEventListener("click", async () => {
  const p = S.plantillas.find((x) => x.id === $("#sel-plantilla").value);
  if (!p) return toast("Elige una plantilla de la lista.", "info");
  const m = mensajeActual();
  if ((m.asunto || m.sms || editor.textContent.trim())) {
    const ok = await modal("Usar plantilla", `<p>Se reemplazará el mensaje actual por la plantilla <b>${esc(p.nombre)}</b>.</p>`,
      [{ texto: "Cancelar", valor: false }, { texto: "Reemplazar", valor: true, clase: "oro" }]);
    if (!ok) return;
  }
  cargarMensaje(p);
  toast(`Plantilla "${p.nombre}" cargada.`);
});
$("#btn-guardar-pl").addEventListener("click", async () => {
  const p = S.plantillas.find((x) => x.id === $("#sel-plantilla").value);
  const ok = await modal("Guardar como plantilla",
    `<label class="campo">Nombre de la plantilla<input class="input" id="nombre-pl" value="${esc(p ? p.nombre : "")}" placeholder="Ej. Recordatorio de entrevista"></label>
     <p class="ayuda">Si ya existe una con el mismo nombre, se actualiza.</p>`,
    [{ texto: "Cancelar", valor: null }, { texto: "Guardar", clase: "oro", valor: "ok" }]);
  if (!ok) return;
  const nombre = $("#nombre-pl").value;
  const r = await api("plantilla", { accion: "guardar", plantilla: { nombre, ...mensajeActual() } });
  if (!r.ok) return toast(r.error, "error");
  S.plantillas = r.plantillas;
  pintarPlantillas(S.plantillas.find((x) => x.nombre.toLowerCase() === nombre.trim().toLowerCase())?.id);
  toast("Plantilla guardada.");
});
$("#btn-borrar-pl").addEventListener("click", async () => {
  const p = S.plantillas.find((x) => x.id === $("#sel-plantilla").value);
  if (!p) return toast("Elige la plantilla que quieres eliminar.", "info");
  const ok = await modal("Eliminar plantilla", `<p>¿Eliminar la plantilla <b>${esc(p.nombre)}</b>?</p>`,
    [{ texto: "Cancelar", valor: false }, { texto: "Eliminar", valor: true, clase: "peligro" }]);
  if (!ok) return;
  const r = await api("plantilla", { accion: "eliminar", id: p.id });
  S.plantillas = r.plantillas; pintarPlantillas();
});

/* ==========================================================================
   3. ENVÍO
   ========================================================================== */
$$(".canal").forEach((c) => c.addEventListener("click", () => {
  const k = c.dataset.canal;
  if (S.envio.activo) return;
  S.canales.has(k) ? S.canales.delete(k) : S.canales.add(k);
  pintarEnvio();
}));
$$("input[name=alcance]").forEach((r) => r.addEventListener("change", pintarEnvio));
$("#no-repetir").addEventListener("change", pintarEnvio);

function alcance() { return $("input[name=alcance]:checked").value; }

/** Calcula a quién se enviaría por cada canal (igual que el programa). */
function plan() {
  const errores = alcance() === "errores";
  const noRepetir = $("#no-repetir").checked;
  const base = errores ? S.destinatarios.filter((d) => d.correo_estado === "error" || d.sms_estado === "error")
    : S.destinatarios.filter((d) => d.sel);
  const correo = base.filter((d) => d.correo_ok && (!errores || d.correo_estado === "error") && !(noRepetir && d.correo_estado === "enviado"));
  const sms = base.filter((d) => d.telefono_ok && (!errores || d.sms_estado === "error") && !(noRepetir && ["enviado", "entregado"].includes(d.sms_estado)));
  return {
    base, correo, sms,
    correoInv: base.filter((d) => !d.correo_ok).length, smsInv: base.filter((d) => !d.telefono_ok).length,
  };
}
function duracion(seg) {
  seg = Math.round(seg);
  if (seg < 60) return `${seg} s`;
  const h = Math.floor(seg / 3600), m = Math.round((seg % 3600) / 60);
  return h ? `${h} h ${m} min` : `${m} min`;
}
function estimar(n, min, max, lote, pausaLote) {
  if (!n) return 0;
  return (n - 1) * ((+min + +max) / 2) + Math.floor((n - 1) / Math.max(1, +lote)) * +pausaLote;
}
function pintarEnvio() {
  const c = S.config, p = plan();
  $$(".canal").forEach((el) => {
    const on = S.canales.has(el.dataset.canal);
    el.classList.toggle("activo", on);
    $("input", el).checked = on;
  });
  const tc = estimar(p.correo.length, c.correo_pausa_min, c.correo_pausa_max, c.correo_lote, c.correo_pausa_lote);
  const ts = estimar(p.sms.length, c.sms_pausa_min, c.sms_pausa_max, c.sms_lote, c.sms_pausa_lote);
  $("#canal-correo-info").textContent = `${p.correo.length} por enviar · ~${duracion(tc)}`;
  $("#canal-sms-info").textContent = `${p.sms.length} por enviar · ~${duracion(ts)}`;
  $("#n-sel").textContent = S.destinatarios.filter((d) => d.sel).length;
  $("#n-err").textContent = S.destinatarios.filter((d) => d.correo_estado === "error" || d.sms_estado === "error").length;

  const avisos = [];
  if (S.canales.has("correo")) {
    if (c.correo_modo === "compartido" && !c.correo_buzon) avisos.push(["mal", "alert", "Falta configurar el buzón compartido (Configuración)."]);
    if (S.outlook && !S.outlook.ok) avisos.push(["mal", "alert", "No se pudo conectar con Outlook. Ábrelo y vuelve a intentar."]);
    if (!$("#asunto").value.trim()) avisos.push(["mal", "alert", "El correo no tiene asunto (sección Mensaje)."]);
    if (p.correoInv) avisos.push(["", "info", p.correoInv === 1 ? "1 persona no tiene un correo válido y se omitirá." : `${p.correoInv} personas no tienen un correo válido y se omitirán.`]);
  }
  if (S.canales.has("sms")) {
    if (!$("#sms").value.trim()) avisos.push(["mal", "alert", "El SMS no tiene texto (sección Mensaje)."]);
    if (!S.celular?.ok) avisos.push(["", "info", "Aún no se ha probado la conexión con el celular en esta sesión (Configuración › Probar conexión)."]);
    if (p.smsInv) avisos.push(["", "info", p.smsInv === 1 ? "1 persona no tiene un teléfono válido y se omitirá." : `${p.smsInv} personas no tienen un teléfono válido y se omitirán.`]);
    if (c.sms_horario) {
      const ahora = new Date(), hm = ahora.toTimeString().slice(0, 5);
      if (hm < c.sms_hora_inicio || hm >= c.sms_hora_fin) avisos.push(["", "clock", `Fuera del horario de SMS (${c.sms_hora_inicio}–${c.sms_hora_fin}): los SMS esperarán a que inicie el horario.`]);
    }
  }
  $("#avisos-envio").innerHTML = avisos.map(([cl, i, t]) => `<div class="aviso ${cl}">${icono(i)}<span>${esc(t)}</span></div>`).join("");
  const total = (S.canales.has("correo") ? p.correo.length : 0) + (S.canales.has("sms") ? p.sms.length : 0);
  $("#btn-iniciar").disabled = S.envio.activo || !S.canales.size || !total;
  $("#estimado").textContent = S.envio.activo ? "Hay un envío en curso." : !S.canales.size ? "Elige al menos un canal." :
    total ? `Tiempo estimado: ~${duracion(Math.max(S.canales.has("correo") ? tc : 0, S.canales.has("sms") ? ts : 0))}` : "No hay nadie pendiente con esta selección.";
  pintarProgreso();
}

$("#btn-iniciar").addEventListener("click", async () => {
  const p = plan(), c = S.config;
  const canales = [...S.canales];
  const lineas = [];
  if (S.canales.has("correo") && p.correo.length) lineas.push(`<li><b>${p.correo.length}</b> correos desde <b>${esc(c.correo_modo === "compartido" ? c.correo_buzon : (c.correo_cuenta || "tu cuenta de Outlook"))}</b>${S.adjuntos.length ? ` con ${S.adjuntos.length} adjunto(s)` : ""}</li>`);
  if (S.canales.has("sms") && p.sms.length) lineas.push(`<li><b>${p.sms.length}</b> SMS desde el celular${c.sms_numero ? ` (${esc(c.sms_numero)})` : ""}, uno cada ${c.sms_pausa_min}–${c.sms_pausa_max} s</li>`);
  const ok = await modal("Confirmar envío", `<p>Se enviará:</p><ul>${lineas.join("")}</ul>
    <p class="ayuda">Puedes pausar o detener en cualquier momento. No cierres Outlook ni desconectes el celular mientras se envía.</p>`,
    [{ texto: "Cancelar", valor: false }, { texto: "Enviar ahora", valor: true, clase: "oro" }]);
  if (!ok) return;
  const ids = (alcance() === "errores" ? p.base : S.destinatarios.filter((d) => d.sel)).map((d) => d.id);
  const r = await api("iniciar", { canales, ids, mensaje: mensajeActual(), solo_pendientes: $("#no-repetir").checked, filtro: alcance() });
  if (!r.ok) return toast(r.error, "error", 7000);
  S.rev = -1;
  sondear();
});

$("#btn-pausar").addEventListener("click", () => api("control", { accion: S.envio.pausado ? "reanudar" : "pausar" }).then(sondear));
$("#btn-detener").addEventListener("click", async () => {
  const ok = await modal("Detener envío", "<p>Se detendrá el envío. Lo que no se alcanzó a enviar queda como <b>Pendiente</b> y puedes continuarlo después.</p>",
    [{ texto: "Seguir enviando", valor: false }, { texto: "Detener", valor: true, clase: "peligro" }]);
  if (ok) api("control", { accion: "detener" }).then(sondear);
});
$("#btn-refrescar-sms").addEventListener("click", async () => {
  const r = await api("control", { accion: "refrescar_sms" });
  if (!r.ok) return toast(r.error, "info");
  toast(`Consultando ${r.total} SMS en el celular…`, "info");
});
$("#btn-exportar").addEventListener("click", async () => {
  const r = await api("exportar");
  r.ok ? toast("Resultados exportados a la carpeta Documentos › Envio Correos y SMS.") : toast(r.error, "error");
});
$("#btn-bitacoras").addEventListener("click", () => api("abrir", { que: "bitacoras" }));

$("#btn-prueba-correo").addEventListener("click", async (e) => {
  const b = e.currentTarget;
  b.disabled = true;
  const r = await api("probar-correo", { para: $("#prueba-correo").value, mensaje: mensajeActual(), dest_id: +$("#prev-dest").value || null });
  b.disabled = false;
  r.ok ? toast("Correo de prueba enviado. Revisa tu bandeja de entrada.") : toast(r.error, "error", 8000);
});
$("#btn-prueba-sms").addEventListener("click", async (e) => {
  const b = e.currentTarget;
  b.disabled = true;
  b.innerHTML = icono("loader", "girar") + "Enviando…";
  const r = await api("probar-sms", { telefono: $("#prueba-tel").value, texto: $("#sms").value, dest_id: +$("#prev-dest").value || null });
  b.disabled = false;
  b.innerHTML = icono("message") + "Enviar SMS de prueba";
  if (r.ok) { S.celular = { ok: true }; pintarEstados(); toast("SMS de prueba enviado. Debe llegar en unos segundos."); }
  else toast(r.error, "error", 9000);
});

function pintarProgreso() {
  const e = S.envio;
  const canales = Object.entries(e.canales || {});
  $("#btn-pausar").disabled = !e.activo;
  $("#btn-detener").disabled = !e.activo;
  $("#btn-pausar").innerHTML = e.pausado ? icono("play") + "Reanudar" : icono("pause") + "Pausar";
  $("#btn-pausar").classList.toggle("jade", !!e.pausado);
  $("#alerta-pausa").classList.toggle("oculto", !e.pausado);
  $("#alerta-pausa-txt").textContent = e.motivo_pausa || "";
  $("#btn-refrescar-sms").innerHTML = (e.refrescando_sms ? icono("loader", "girar") : icono("refresh")) + "Confirmar entregas SMS";
  if (!canales.length) return;
  $("#progreso").innerHTML = canales.map(([k, c]) => {
    const pct = c.total ? Math.round((c.hechos / c.total) * 100) : 0;
    const nombre = k === "correo" ? "Correos" : "SMS";
    let estado = c.texto || "";
    if (c.activo && c.proximo > 0) estado += ` · siguiente en ${duracion(c.proximo)}`;
    if (e.pausado && c.activo) estado = "En pausa";
    return `<div class="prog-canal">
      <div class="top"><b>${icono(k === "correo" ? "mail" : "message")}${nombre}</b><span>${c.hechos} / ${c.total} · ${pct}%</span></div>
      <div class="barra ${c.activo && !e.pausado ? "" : "quieta"}"><i style="width:${pct}%"></i></div>
      <div class="det"><span>${esc(estado)}</span><span>${c.enviados} enviados${c.errores ? ` · <span class="err">${c.errores} con error</span>` : ""}</span></div>
    </div>`;
  }).join("");
  const nav = $("#nav-envio");
  nav.classList.toggle("oculto", !e.activo);
  nav.className = "badge " + (e.pausado ? "" : "oro") + (e.activo ? "" : " oculto");
  nav.textContent = e.pausado ? "Pausa" : "En curso";
}

function agregarLog(lineas) {
  const cons = $("#consola");
  const abajo = cons.scrollHeight - cons.scrollTop - cons.clientHeight < 40;
  lineas.forEach((l) => {
    const div = document.createElement("div");
    div.innerHTML = `<span class="h">${l.hora}</span><span class="${l.nivel}">${esc(l.texto)}</span>`;
    cons.appendChild(div);
    S.seq = Math.max(S.seq, l.seq);
  });
  while (cons.childElementCount > 600) cons.firstChild.remove();
  if (abajo) cons.scrollTop = cons.scrollHeight;
}

/* ==========================================================================
   CONFIGURACIÓN
   ========================================================================== */
let tGuardarCfg = null, pendienteCfg = {};
function guardarConfig(cambios) {
  Object.assign(S.config, cambios);
  Object.assign(pendienteCfg, cambios);
  clearTimeout(tGuardarCfg);
  tGuardarCfg = setTimeout(async () => {
    const enviar = pendienteCfg; pendienteCfg = {};
    await api("config", { config: enviar });
  }, 400);
  pintarEstados();
}
function leerCampo(el) {
  if (el.type === "checkbox") return el.checked;
  if (el.type === "number" || el.dataset.cfg === "sms_sim") return el.value === "" ? 0 : Number(el.value);
  return el.value;
}
function pintarConfig() {
  const c = S.config;
  $$("[data-cfg]").forEach((el) => {
    const v = c[el.dataset.cfg];
    if (el.type === "checkbox") el.checked = !!v;
    else if (document.activeElement !== el) el.value = v ?? "";
  });
  $$("#seg-correo button").forEach((b) => b.classList.toggle("activo", b.dataset.valor === c.correo_modo));
  $("#campo-buzon").classList.toggle("oculto", c.correo_modo !== "compartido");
  $("#campo-cuenta").classList.toggle("oculto", c.correo_modo !== "propia");
  $$("#seg-sms button").forEach((b) => b.classList.toggle("activo", b.dataset.valor === c.sms_modo));
  $$(".wifi-campo").forEach((el) => el.classList.toggle("oculto", c.sms_modo !== "wifi"));
  $("#ayuda-usb").textContent = c.sms_modo === "usb"
    ? "Funciona aunque la red de la oficina bloquee la comunicación entre equipos. Requiere Depuración USB activada."
    : "La PC y el celular deben estar en la misma red Wi-Fi. Escribe la IP que muestra la app.";
  $("#aviso-adb").innerHTML = c.sms_modo === "usb" && !S.adb
    ? `<div class="aviso mal">${icono("alert")}<span>Esta copia del programa no incluye la herramienta para el cable USB (adb). Usa el modo Wi-Fi o pide la versión completa.</span></div>` : "";
  pintarEstados();
}
$$("[data-cfg]").forEach((el) => {
  const ev = el.tagName === "SELECT" || el.type === "checkbox" || el.type === "time" ? "change" : "input";
  el.addEventListener(ev, () => {
    guardarConfig({ [el.dataset.cfg]: leerCampo(el) });
    if (el.dataset.cfg === "sms_quitar_acentos") { contadorSms(); vistaPrevia(); }
    if (el.dataset.cfg.startsWith("sms_") || el.dataset.cfg.startsWith("correo_")) pintarEnvio();
    if (["sms_ip", "sms_puerto", "sms_usuario", "sms_contrasena"].includes(el.dataset.cfg)) { S.celular = null; pintarEstados(); }
  });
});
$$("#seg-correo button").forEach((b) => b.addEventListener("click", () => { guardarConfig({ correo_modo: b.dataset.valor }); pintarConfig(); }));
$$("#seg-sms button").forEach((b) => b.addEventListener("click", () => { guardarConfig({ sms_modo: b.dataset.valor }); S.celular = null; pintarConfig(); }));

async function detectarCuentas(silencioso) {
  const b = $("#btn-cuentas");
  b.disabled = true;
  $("#txt-cuentas").textContent = "Conectando con Outlook…";
  const r = await api("cuentas");
  b.disabled = false;
  S.outlook = r;
  if (!r.ok) {
    $("#txt-cuentas").textContent = r.error || "No se pudo conectar con Outlook.";
    if (!silencioso) toast(r.error || "No se pudo conectar con Outlook.", "error", 7000);
  } else {
    $("#txt-cuentas").textContent = `${r.cuentas.length} cuenta(s) y ${r.buzones.length} buzón(es) encontrados.`;
    $("#lista-buzones").innerHTML = r.buzones.map((x) => `<option value="${esc(x)}">`).join("");
    const sel = $("#sel-cuenta");
    sel.innerHTML = `<option value="">Cuenta predeterminada de Outlook</option>` +
      r.cuentas.map((a) => `<option value="${esc(a.smtp)}">${esc(a.smtp || a.nombre)}</option>`).join("");
    sel.value = S.config.correo_cuenta || "";
    if (!silencioso) toast("Outlook conectado.");
  }
  pintarEstados();
  pintarEnvio();
}
$("#btn-cuentas").addEventListener("click", () => detectarCuentas(false));

$("#btn-probar-sms").addEventListener("click", async (e) => {
  const b = e.currentTarget;
  b.disabled = true;
  b.innerHTML = icono("loader", "girar") + "Probando…";
  clearTimeout(tGuardarCfg);
  if (Object.keys(pendienteCfg).length) { await api("config", { config: pendienteCfg }); pendienteCfg = {}; }
  const r = await api("probar-conexion-sms");
  b.disabled = false;
  b.innerHTML = icono("zap") + "Probar conexión";
  S.celular = r;
  if (r.ok) {
    const partes = [`<span>${icono("check")} <b>Conectado</b></span>`];
    if (r.bateria != null) partes.push(`<span>Batería: <b>${r.bateria}%</b>${r.cargando ? " (cargando)" : ""}</span>`);
    if (r.version) partes.push(`<span>App: <b>${esc(r.version)}</b></span>`);
    $("#info-celular").innerHTML = partes.join("");
    toast("Conexión con el celular correcta.");
  } else {
    $("#info-celular").innerHTML = `<div class="aviso mal">${icono("alert")}<span>${esc(r.error)}</span></div>`;
  }
  pintarEstados();
  pintarEnvio();
});

function pintarEstados() {
  const c = S.config;
  const remitente = c.correo_modo === "compartido" ? (c.correo_buzon || "Falta el buzón") : (c.correo_cuenta || "Mi cuenta (predeterminada)");
  $("#st-correo").textContent = remitente;
  $("#st-correo-punto").className = "punto " + (!S.outlook ? "" : !S.outlook.ok ? "mal" : (c.correo_modo === "compartido" && !c.correo_buzon) ? "medio" : "ok");
  $("#st-sms").textContent = S.celular?.ok ? `Conectado${c.sms_numero ? " · " + c.sms_numero : ""}` : S.celular ? "Sin conexión" : (c.sms_numero || "Sin probar");
  $("#st-sms-punto").className = "punto " + (S.celular?.ok ? "ok" : S.celular ? "mal" : "");
}

/* ==========================================================================
   SONDEO Y ARRANQUE
   ========================================================================== */
let sondeando = false;
async function sondear() {
  if (sondeando) return;
  sondeando = true;
  try {
    const r = await fetch("/api/sondeo", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ rev: S.rev, seq: S.seq }) }).then((x) => x.json());
    if (!r.sin_cambios) {
      S.rev = r.rev;
      const cambioLista = JSON.stringify(r.destinatarios) !== JSON.stringify(S.destinatarios);
      S.envio = r.envio;
      if (cambioLista) { S.destinatarios = r.destinatarios; pintarDestinatarios(); }
      agregarLog(r.log);
      pintarEnvio();
    }
  } catch (e) { /* el programa se está cerrando */ }
  sondeando = false;
}
setInterval(() => { if (S.envio.activo || S.envio.refrescando_sms) sondear(); }, 1000);
setInterval(() => { if (!S.envio.activo) sondear(); }, 4000);
setInterval(() => api("latido"), 5000);

window.pedirCierre = async () => {
  const r = await modal("Hay un envío en curso",
    "<p>Si cierras el programa se detendrá el envío. Lo que falte quedará como <b>Pendiente</b> y podrás continuarlo al volver a abrirlo.</p>",
    [{ texto: "Seguir enviando", valor: false }, { texto: "Detener y cerrar", valor: true, clase: "peligro" }]);
  if (r) api("salir");
};

async function iniciar() {
  pintarIconos();
  const r = await fetch("/api/estado").then((x) => x.json());
  Object.assign(S, { config: r.config, plantillas: r.plantillas, destinatarios: r.destinatarios, adjuntos: r.adjuntos, envio: r.envio, rev: r.rev, adb: r.adb });
  pintarConfig();
  pintarPlantillas();
  pintarAdjuntos();
  cargarMensaje({ asunto: r.config.msg_asunto, html: r.config.msg_html, sms: r.config.msg_sms });
  if (!r.config.msg_asunto && !r.config.msg_html && !r.config.msg_sms && r.plantillas[0]) cargarMensaje(r.plantillas[0]);
  pintarDestinatarios();
  agregarLog(r.log);
  pintarEnvio();
  llenarPrevDest();
  if (r.destinatarios.length) toast(`Se recuperó la lista anterior (${r.destinatarios.length} personas).`, "info");
  detectarCuentas(true);
}
iniciar();
