"use strict";
let candidato = null,
  modo = "local",
  busqueda = 0;
const esPuente = () => document.documentElement.dataset.killaExtension === "2";
const campos = {
  nombre: "Razón social",
  estado: "Estado",
  condicion: "Condición",
};
function fuente(origen) {
  if (!origen) return "Archivo de demostración · Padrón local";
  const label = {
    local: "Padrón local",
    extension: "Comparación por extensión",
    pegado: "Comparación de texto",
  }[origen.canal];
  return label + " · Corte " + fecha(origen.corte);
}
function consulta(inicio = "local", valor = cliente?.ruc || "") {
  candidato = null;
  modo = inicio;
  busqueda++;
  const portal = modo === "portal";
  abrir(
    "Consulta de RUC",
    `<div class="stack consulta">
 <div class="switch"><button class="tab ${portal ? "" : "on"}" onclick="consulta('local',$('ruc').value)">${icon("database")}Padrón local</button>
 <button class="tab ${portal ? "on" : ""}" onclick="consulta('portal',$('ruc').value)">${icon("globe")}Portal SUNAT</button></div>
 <div class="spread"><label for="ruc">RUC de la empresa</label><small>11 dígitos · Prefijo 20</small></div>
 <form id="consultaForm" class="row"><input autocomplete="off" type="text" id="ruc" minlength="11" maxlength="11" inputmode="numeric" pattern="20[0-9]{9}" placeholder="Ej. 20145496170" required value="${esc(valor)}">
 <button id="buscarRuc" class="btn primary">${icon("search")}${portal ? "Preparar" : "Buscar"}</button></form>
 <div class="acciones-ruc"><small>Ejemplos</small>${[
   ["UNA Puno", "20145496170"],
   ["UNAJ", "20448261272"],
   ["BCP", "20100047218"],
   ["SUNAT", "20131312955"],
 ]
   .map(
     ([t, r]) =>
       `<button class="link" onclick="elegirEjemplo('${r}')">${t}</button>`,
   )
   .join("")}</div>
 <div id="resultado" aria-live="polite"></div>
 <small class="row pie-ruc">${icon(portal ? "external-link" : "database")}${portal ? "Consulta asistida en el portal público. No requiere Clave SOL." : (db.padron.muestra ? "Muestra del padrón del " : "Padrón SUNAT del ") + fecha(db.padron.fecha) + " · " + db.padron.registros.toLocaleString("es-PE") + " registros"}</small></div>`,
  );
  $("consultaForm").onsubmit = (e) => {
    e.preventDefault();
    buscarRuc();
  };
  $("ruc").oninput = limpiarFicha;
  $("ruc").focus();
  if (valor.length === 11) buscarRuc();
  else if (portal)
    $("resultado").innerHTML =
      "<p>Prepara el número para consultar la página oficial y cotejar su resultado con el padrón.</p>";
}
function limpiarFicha() {
  busqueda++;
  candidato = null;
  $("resultado").innerHTML = "";
  $("error").textContent = "";
}
function elegirEjemplo(r) {
  $("ruc").value = r;
  buscarRuc();
}
function vigente(n) {
  return n === busqueda && modal.open && $("resultado");
}
function aplicarCliente() {
  if (!candidato || candidato.ruc !== $("ruc").value) return;
  cliente = candidato;
  tipo = 1;
  clave = crypto.randomUUID();
  modal.close();
  vista(0);
}
async function buscarRuc() {
  limpiarFicha();
  const r = $("ruc").value,
    n = busqueda;
  if (!/^20\d{9}$/.test(r)) {
    error(Error("Ingresa un RUC 20 de once dígitos."));
    return;
  }
  let suma = [5, 4, 3, 2, 7, 6, 5, 4, 3, 2].reduce(
    (s, w, i) => s + w * Number(r[i]),
    0,
  );
  if ((11 - (suma % 11)) % 10 !== Number(r[10])) {
    error(Error("El dígito de control es incorrecto. Revisa el RUC."));
    return;
  }
  if (modo === "portal") {
    preparar(r);
    return;
  }
  try {
    const c = await api("ruc/" + r);
    if (!vigente(n)) return;
    const ok = c.estado === "ACTIVO" && c.condicion === "HABIDO";
    if (ok)
      candidato = { ...c, origen: { canal: "local", corte: db.padron.fecha } };
    $("resultado").innerHTML =
      `<div class="stack"><div class="soft stack"><div><small>Razón social</small><h3>${esc(c.nombre)}</h3></div>
   <div class="spread">Estado ${badge(c.estado)}</div><div class="spread">Condición del domicilio ${badge(c.condicion)}</div>
   <div class="spread">Ubigeo <b>${esc(c.ubigeo)}</b></div></div>
   <button class="btn primary wide" onclick="aplicarCliente()" ${ok ? "" : "disabled"}>${ok ? "Usar en factura" : "Se requiere estado activo y habido"} ${icon("arrow-right")}</button>
   <button class="link" onclick="consulta('portal','${r}')">${icon("globe")}Comparar con la ficha de SUNAT</button></div>`;
    icons();
  } catch (e) {
    if (vigente(n)) error(e);
  }
}
function preparar(r) {
  const puente = esPuente();
  $("resultado").innerHTML = `<div class="stack">
 <div class="soft stack"><div class="spread"><h3>Consulta asistida</h3><span class="tag ${puente ? "" : "gray"}">${puente ? "Extensión activa" : "Sin extensión"}</span></div>
 <p>${puente ? "Comprueba el RUC en SUNAT, pulsa Buscar y luego Comparar en Killa POS." : "Abre SUNAT, ingresa el RUC y pulsa Buscar. Copia el resultado desde Número de RUC hasta la condición del contribuyente."}</p>
 <div class="row"><button id="abrirPortal" data-solicitud="${crypto.randomUUID()}" class="btn primary" onclick="abrirPortal()">${icon("external-link")}Abrir SUNAT</button>
 <button class="btn" id="copiarRuc" onclick="copiarRuc()">${icon("copy")}Copiar RUC</button></div></div>
 <details ${puente ? "" : "open"}><summary>Pegar el resultado de la consulta</summary>
 <textarea id="textoFicha" aria-label="Resultado de SUNAT" rows="4" maxlength="14000" placeholder="Número de RUC, razón social, estado y condición…"></textarea>
 <button class="btn wide" onclick="compararFicha($('textoFicha').value,'pegado')">${icon("columns-2")}Comparar datos</button></details>
 <div id="comparacion" aria-live="polite"></div>
 <button class="link" onclick="consulta('local','${r}')">Continuar con el padrón local</button></div>`;
  $("textoFicha").oninput = () => {
    candidato = null;
    busqueda++;
    $("comparacion").innerHTML = "";
    $("error").textContent = "";
  };
  icons();
}
function abrirPortal() {
  if (!esPuente()) window.open(db.portal, "_blank", "noopener,noreferrer");
}
async function copiarRuc() {
  try {
    await navigator.clipboard.writeText($("ruc").value);
    $("copiarRuc").textContent = "Copiado";
  } catch {
    $("ruc").select();
    error(Error("Copia el número seleccionado con Ctrl+C."));
  }
}
window.addEventListener("message", (e) => {
  const m = e.data;
  if (
    e.origin !== location.origin ||
    e.source !== window ||
    !modal.open ||
    !esPuente() ||
    !$("abrirPortal") ||
    !m ||
    m.solicitud !== $("abrirPortal").dataset.solicitud
  )
    return;
  if (m.tipo === "killa-error")
    return window.open(db.portal, "_blank", "noopener,noreferrer");
  if (m.tipo === "killa-ficha" && m.ruc === $("ruc").value)
    compararFicha(m.texto, "extension");
});
async function compararFicha(texto, canal) {
  const n = ++busqueda;
  candidato = null;
  $("comparacion").innerHTML = "";
  $("error").textContent = "";
  try {
    const a = await api("ruc/comparar", { ruc: $("ruc").value, texto, canal });
    if (!vigente(n)) return;
    const ok = Boolean(a.pase);
    const titulo = ok
      ? "Los tres campos coinciden"
      : !a.local
        ? "Sin registro en el corte"
        : a.diferencias.length
          ? "Revisar diferencias"
          : "No cumple la regla de caja";
    if (ok)
      candidato = {
        ...a.local,
        pase: a.pase,
        origen: { canal, fecha: a.fecha, corte: a.corte },
      };
    $("resultado").querySelector("details").open = false;
    $("comparacion").innerHTML = `<div class="stack">
   <div class="spread"><h3>${titulo}</h3><span class="tag ${ok ? "" : "amber"}">${canal === "extension" ? "Extensión" : "Texto pegado"}</span></div>
   <div class="comparar"><b>Padrón · ${fecha(a.corte)}</b><b>Ficha aportada</b>
   ${Object.entries(campos)
     .map(
       ([k, t]) =>
         `<span class="etiqueta">${t}</span><span>${esc(a.local?.[k] || "—")}</span><span class="${a.diferencias.includes(k) ? "distinto" : ""}">${esc(a.ficha[k])}</span>`,
     )
     .join("")}</div>
   ${ok ? btn("Usar en factura", "check", "aplicarCliente()", "primary wide") : "<p>La ficha no se asignó. Comprueba el número y la fecha del padrón antes de continuar.</p>"}
   <small>La comparación revisa los datos visibles y no certifica su procedencia.</small></div>`;
    icons();
    $("comparacion").scrollIntoView({ block: "nearest" });
  } catch (e) {
    if (vigente(n)) {
      error(e);
      $("error").scrollIntoView({ block: "nearest" });
    }
  }
}
