"use strict";
const $ = (id) => document.getElementById(id),
  icon = (n) => `<i data-lucide="${n}"></i>`;
const icons = () => lucide.createIcons();
const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
const norm = (s) =>
  s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
const money = (n) =>
  "S/ " +
  (n / 100).toLocaleString("es-PE", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
const fecha = (s) => s.slice(0, 10).split("-").reverse().join("/");
const pagos = ["Efectivo", "Tarjeta", "Yape"],
  tipos = ["Ticket", "Factura"];
const cats = ["Todos", "Audio", "Periféricos", "Accesorios", "Memoria"];
const tabs = ["Caja", "Ventas", "Inventario", "Reportes", "Facturación"];
const modal = $("modal"),
  main = $("main");
let db,
  page = 0,
  cart = {},
  cliente = null,
  tipo = 1,
  pago = 0,
  filtro = 0,
  periodo = 7,
  busy = false,
  clave = crypto.randomUUID();
async function api(url, data) {
  const res = await fetch(
    "/api/" + url,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  const json = await res.json().catch(() => ({
    error: "Error del servidor. Actualice e inténtelo nuevamente.",
  }));
  if (!res.ok) throw Error(json.error);
  return json;
}
function error(e) {
  if (modal.open && $("error")) $("error").textContent = e.message;
  else {
    $("toast").textContent = e.message;
    $("toast").style.display = "block";
    setTimeout(() => ($("toast").style.display = "none"), 5000);
  }
}
async function cargar() {
  let primera = !db;
  db = await api("caja");
  if (primera && db.demo) {
    periodo = -7;
    page = 0;
  }
  document.querySelector(".mode").innerHTML =
    icon("cloud") + "API SUNAT · Beta";
  vista(page);
}
function abrir(titulo, html) {
  modal.innerHTML = `<div class="spread" style="margin-bottom:18px"><h2 id="mtitle">${titulo}</h2>
 <button class="icon noprint" onclick="modal.close()" aria-label="Cerrar">${icon("x")}</button></div>${html}<div id="error" role="alert"></div>`;
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
  icons();
}
function head(titulo, info, accion = "") {
  return `<div class="spread head"><div><h1>${titulo}</h1><p>${info}</p></div><div class="actions">${accion}</div></div>`;
}
const buscador = (ph, fn) =>
  `<div class="search">${icon("search")}<input type="search" id="q" placeholder="${ph}" aria-label="${ph}" oninput="${fn}()"><kbd>/</kbd></div>`;
const vacio = (t, p = "", ic = "search") =>
  `<div class="empty">${icon(ic)}<h3>${t}</h3><p>${p}</p></div>`;
const btn = (text, i, fn, cl = "") =>
  `<button class="btn ${cl}" onclick="${fn}">${icon(i)}${text}</button>`;
const badge = (e) =>
  `<span class="tag ${["Aceptada", "ACTIVO", "HABIDO"].includes(e) ? "" : e === "Local" ? "gray" : e === "Rechazada" ? "red" : "amber"}">${esc(e)}</span>`;
function vista(n) {
  page = n;
  $("nav").innerHTML = tabs
    .map(
      (name, i) =>
        `<button class="${i === page ? "on" : ""}" onclick="vista(${i})">${icon(["store", "receipt-text", "package", "chart-column", "file-check-2"][i])}${name}</button>`,
    )
    .join("");
  [caja, ventas, inventario, reportes, servicio][page]();
  icons();
}
function caja() {
  main.innerHTML = `<div class="layout"><section>${head("Punto de venta", "Catálogo de tecnología · Precios con IGV", btn("Consultar RUC", "search-check", "consulta()"))}
 ${buscador("Buscar producto o código…", "productos")}
 <div class="chips">${cats.map((c, i) => `<button class="chip ${i === filtro ? "on" : ""}" onclick="filtro=${i};caja()">${icon(["layout-grid", "headphones", "mouse", "cable", "hard-drive"][i])}${c}</button>`).join("")}</div>
 <div class="products" id="products"></div></section><aside class="panel cart" id="cart"></aside></div>`;
  productos();
  pedido();
}
function productos() {
  const query = norm($("q").value);
  $("products").innerHTML =
    db.productos
      .filter(
        (p) =>
          (!filtro || cats[filtro] === p.categoria) &&
          norm(p.nombre + " " + p.sku).includes(query),
      )
      .map((p) => {
        const n = cart[p.sku] || 0;
        return `<button class="tile ${n ? "picked" : ""}" title="Agregar ${esc(p.nombre)}" onclick="cambiar('${p.sku}',1)" ${p.stock <= n ? "disabled" : ""}>
 <span class="art ${p.imagen}"><img src="/static/art/${p.imagen}.svg" alt=""></span>${n ? `<span class="count">× ${n}</span>` : ""}
 <span class="info"><span class="spread"><small>${p.sku}</small><small>${p.stock - n} disp.</small></span><span class="name">${esc(p.nombre)}</span>
 <span class="spread"><b>${money(p.precio)}</b><span class="plus">${icon("plus")}</span></span></span></button>`;
      })
      .join("") ||
    vacio("Sin coincidencias", "Prueba con otra categoría o código.");
  icons();
}
const producto = (sku) => db.productos.find((p) => p.sku === sku);
function cambiar(sku, d) {
  let n = (cart[sku] || 0) + d;
  if (n > producto(sku).stock)
    return error(Error("No hay más unidades disponibles."));
  if (n > 0) cart[sku] = n;
  else delete cart[sku];
  clave = crypto.randomUUID();
  productos();
  pedido();
}
function totales() {
  let base = 0,
    total = 0,
    unidades = 0;
  for (let [sku, n] of Object.entries(cart)) {
    let t = producto(sku).precio * n;
    total += t;
    base += Math.round((t * 100) / 118);
    unidades += n;
  }
  return { base, total, igv: total - base, unidades };
}
const resumen = (v) =>
  `<div class="summary"><div class="spread">Valor de venta<span>${money(v.base)}</span></div><div class="spread">IGV (18 %)<span>${money(v.igv)}</span></div><div class="spread total">Total<b>${money(v.total)}</b></div></div>`;
function pedido() {
  const v = totales(),
    scroll = $("lines")?.scrollTop || 0;
  $("cart").innerHTML =
    `<div class="spread"><div class="row"><h2>Venta actual</h2><span class="tag">${v.unidades} ud.</span></div>
 <button class="link" onclick="cart={};clave=crypto.randomUUID();productos();pedido()" ${!v.total ? "disabled" : ""}>${icon("trash-2")}Vaciar</button></div>
 <div class="switch">${tipos.map((t, i) => `<button class="tab ${i === tipo ? "on" : ""}" onclick="tipo=${i};pedido()">${icon(i ? "file-text" : "receipt")}${t}${i ? " SUNAT" : " local"}</button>`).join("")}</div>
 ${tipo ? (cliente ? `<div class="notice"><div class="spread"><b>${esc(cliente.nombre)}</b><button class="link" onclick="consulta()" aria-label="Cambiar cliente">${icon("pencil")}</button></div><small>RUC ${cliente.ruc} · Activo y habido</small><p class="fuente">${esc(fuente(cliente.origen))}</p></div>` : `<div>${btn("Asignar cliente por RUC", "user-round-plus", "consulta()", "wide")}</div>`) : ""}
 ${tipo ? `<div class="pasosventa" aria-label="Etapas de facturación"><span class="listo">${icon(cliente ? "circle-check" : "user-round")}Cliente</span>${icon("chevron-right")}<span class="${cliente ? "listo" : ""}">${icon("file-text")}Factura</span>${icon("chevron-right")}<span>${icon("cloud-upload")}SUNAT</span></div>` : ""}
 <div id="lines" class="lines">${
   Object.entries(cart)
     .map(([sku, n]) => {
       let p = producto(sku);
       return `<div class="line row"><img class="art ${p.imagen}" src="/static/art/${p.imagen}.svg" alt="">
 <div class="fill"><b>${esc(p.nombre)}</b><div class="spread" style="margin-top:5px"><div class="qty">
 <button onclick="cambiar('${sku}',-1)" aria-label="Quitar unidad">${icon(n === 1 ? "trash-2" : "minus")}</button>${n}<button onclick="cambiar('${sku}',1)" aria-label="Añadir unidad">${icon("plus")}</button></div>
 <b>${money(n * p.precio)}</b></div></div></div>`;
     })
     .join("") ||
   vacio(
     "Tu venta está vacía",
     "Elige productos del catálogo.",
     "shopping-basket",
   )
 }</div>
 ${resumen(v)}
 <div class="row">${pagos.map((p, i) => `<button class="pay ${i === pago ? "on" : ""}" onclick="pago=${i};pedido()">${icon(["banknote", "credit-card", "smartphone"][i])}${p}</button>`).join("")}</div>
 <div><button class="btn wide primary" onclick="confirmar()" ${!v.total ? "disabled" : ""}>${tipo && !cliente ? "Asignar cliente" : "Registrar venta"} ${icon("arrow-right")}</button>
 <p class="fine center">${tipo ? "Envío a SUNAT Beta tras registrar la venta" : "Recibo de caja disponible en PDF"}</p></div>`;
  $("lines").scrollTop = scroll;
  icons();
}
function confirmar() {
  if (tipo && !cliente) return consulta();
  abrir(
    "Confirmar venta",
    `<div class="stack"><div class="soft"><b>${tipos[tipo]} · ${pagos[pago]}</b><p>${tipo ? esc(cliente.nombre) : "Consumidor final"}</p></div>
 ${resumen(totales())}<p>Se descontarán ${totales().unidades} unidades del inventario. ${tipo ? "Podrás enviar la factura a SUNAT Beta en el siguiente paso." : "El ticket se guardará únicamente en esta caja."}</p>
 ${btn("Confirmar registro", "check", "guardar(this)", "primary wide")}</div>`,
  );
}
async function guardar(b) {
  if (busy) return;
  busy = true;
  b.disabled = true;
  try {
    const v = await api("ventas", {
      clave,
      tipo: tipos[tipo],
      items: cart,
      pago: pagos[pago],
      ruc: cliente?.ruc,
      pase: tipo ? cliente?.pase : undefined,
    });
    cart = {};
    clave = crypto.randomUUID();
    cliente = null;
    pago = 0;
    await cargar();
    detalle(v);
  } catch (e) {
    error(e);
  } finally {
    b.disabled = false;
    busy = false;
  }
}
function detalle(v) {
  const link = (fmt, t) =>
    `<a class="btn" href="/api/ventas/${v.id}/${fmt}">${icon("download")}${t}</a>`;
  abrir(
    `${v.tipo} ${v.numero}`,
    `<div class="stack">
 <div class="spread"><small>${fecha(v.fecha)} · ${v.fecha.slice(11, 16)} · ${v.pago}</small>${badge(v.estado)}</div>
 <div><b>${esc(v.cliente?.nombre || "Consumidor final")}</b><p>${v.cliente ? "RUC " + v.cliente.ruc : "Ticket interno"}</p>${v.cliente ? `<small>${esc(fuente(v.origen))}</small>` : ""}</div>
 <div>${v.lineas.map((l) => `<div class="spread line"><span>${l.cantidad} × ${esc(l.nombre)}</span><b>${money(l.total)}</b></div>`).join("")}</div>
 ${resumen(v)}
 ${
   v.cliente
     ? `<div class="${v.estado === "Aceptada" ? "notice" : "soft"}"><h3>SUNAT Beta · ${v.cdr ? "Constancia de recepción" : "Factura UBL 2.1"}</h3>
 <p>${esc(v.mensaje || "XML firmado y listo para enviar. Se utilizarán el RUC, la razón social y el detalle de la venta de prueba.")}</p><div id="traza"></div></div>`
     : ""
 }
 <div class="printbox noprint"><h3>Imprimir o guardar en PDF</h3><div class="printrow">
 ${(v.cliente ? ["a4", "80mm"] : ["80mm", "a4"]).map((f) => `<a class="btn" target="_blank" rel="noopener" href="/api/ventas/${v.id}/pdf/${f}">${icon(f === "a4" ? "file-text" : "receipt")}${f === "a4" ? (v.cliente ? "Factura A4" : "Hoja A4") : "Ticket 80 mm"}</a>`).join("")}
 </div></div>
 <div class="actions noprint">${v.cliente ? link("xml", "XML") + link("zip", "ZIP") : ""}${v.cdr ? link("cdr", "CDR") : ""}${v.cliente ? btn("Ver intercambio XML", "file-code", `intercambio(${v.id},this)`, "abrirxml") : ""}</div>
 ${["Pendiente", "Sin confirmar"].includes(v.estado) ? btn(v.estado === "Pendiente" ? "Enviar a SUNAT Beta" : "Reintentar en Beta", "send", `enviar(${v.id},this)`, "primary wide noprint") : ""}
 <small class="center">Killa POS · Práctica académica sin valor tributario</small></div>`,
  );
  if (v.cliente)
    api(`ventas/${v.id}/intentos`)
      .then((arr) => {
        if ($("traza") && arr.length)
          $("traza").innerHTML =
            `<small>${arr.length} ${arr.length === 1 ? "intento" : "intentos"} · Última respuesta en ${arr[0].ms} ms</small>`;
      })
      .catch(error);
}
async function enviar(id, b) {
  if (busy) return;
  busy = true;
  b.disabled = true;
  b.textContent = "Esperando respuesta de SUNAT…";
  try {
    let v = await api(`ventas/${id}/enviar`, {});
    await cargar();
    if (modal.open) detalle(v);
  } catch (e) {
    b.disabled = false;
    b.textContent = "Reintentar";
    error(e);
  } finally {
    busy = false;
  }
}
function tabla(cols, rows) {
  return rows.length
    ? `<div class="panel table"><table><thead><tr>${cols.map((c) => `<th>${c}</th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody></table></div>`
    : vacio("Sin resultados", "No hay registros para mostrar.");
}
function ventas() {
  main.innerHTML =
    head(
      "Historial de ventas",
      "Tickets internos y seguimiento de facturas de prueba",
      `<a class="btn" href="/api/ventas.csv">${icon("download")}Exportar todo · CSV</a>` +
        btn("Actualizar", "refresh-cw", "cargar().catch(error)"),
    ) +
    `<div class="spread tools">${buscador("Buscar por número, RUC o razón social…", "filasVentas")}<select aria-label="Estado" id="estado" onchange="filasVentas()"><option value="">Todos los estados</option>${["Aceptada", "Pendiente", "Enviando", "Sin confirmar", "Rechazada", "Local"].map((s) => `<option>${s}</option>`).join("")}</select></div><div id="filas"></div>`;
  filasVentas();
}
function filasVentas() {
  let estado = $("estado").value,
    q = norm($("q").value);
  $("filas").innerHTML = tabla(
    ["Documento", "Fecha y hora", "Cliente", "Pago", "Total", "Estado", ""],
    db.ventas
      .filter(
        (v) =>
          (!estado || v.estado === estado) &&
          norm(
            v.numero +
              " " +
              (v.cliente
                ? v.cliente.ruc + " " + v.cliente.nombre
                : "Consumidor final"),
          ).includes(q),
      )
      .map(
        (v) =>
          `<tr><td><b>${v.numero}</b></td><td>${fecha(v.fecha)} · ${v.fecha.slice(11, 16)}</td><td class="clip">${esc(v.cliente?.nombre || "Consumidor final")}</td><td>${v.pago}</td><td><b>${money(v.total)}</b></td><td>${badge(v.estado)}</td>
 <td><button class="link" onclick="detalle(db.ventas.find(x=>x.id===${v.id}))">Ver detalle ${icon("chevron-right")}</button></td></tr>`,
      ),
  );
  icons();
}
function inventario() {
  main.innerHTML =
    head(
      "Inventario",
      `${db.productos.length} productos · ${db.productos.reduce((s, p) => s + p.stock, 0)} unidades disponibles`,
      btn("Nuevo producto", "plus", "editar()", "primary"),
    ) +
    `<div class="tools">${buscador("Buscar por código, nombre o categoría…", "filasStock")}</div><div id="filas"></div>`;
  filasStock();
}
function filasStock() {
  const q = norm($("q").value);
  $("filas").innerHTML = tabla(
    ["Código", "Producto", "Categoría", "Precio con IGV", "Stock", ""],
    db.productos
      .filter((p) => norm([p.nombre, p.sku, p.categoria].join(" ")).includes(q))
      .map(
        (p) =>
          `<tr><td>${p.sku}</td><td><div class="row"><img class="mini art ${p.imagen}" src="/static/art/${p.imagen}.svg" alt=""><b>${esc(p.nombre)}</b></div></td><td>${p.categoria}</td><td>${money(p.precio)}</td><td><span class="tag ${p.stock < 6 ? "amber" : ""}">${p.stock} ud.</span></td><td><button class="link" onclick="editar('${p.sku}')">${icon("package-plus")}Reponer</button></td></tr>`,
      ),
  );
  icons();
}
function editar(sku) {
  let p = producto(sku);
  abrir(
    p ? "Reponer inventario" : "Nuevo producto",
    `<form class="stack" id="editor">
 ${
   p
     ? `<h3>${esc(p.nombre)} · ${p.stock} ud.</h3><input type="hidden" name="sku" value="${sku}">`
     : `<label>Código<input name="sku" required pattern="[a-zA-Z0-9\\-]{2,14}" placeholder="Ej. AC04"></label>
 <label>Nombre<input name="nombre" required minlength="2" maxlength="48"></label>
 <label>Categoría<select name="categoria">${cats
   .slice(1)
   .map((c) => `<option>${c}</option>`)
   .join("")}</select></label>
 <label>Precio con IGV (S/)<input type="number" step="0.01" min="0.01" max="99999.99" name="precio" required></label>`
 }
 <label>Unidades a ingresar<input type="number" name="${p ? "ingreso" : "stock"}" required min="1" max="9999"></label>
 <button class="btn primary">Guardar cambios</button></form>`,
  );
  $("editor").onsubmit = async (e) => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(e.target));
    if (p) d.ingreso = +d.ingreso;
    else {
      d.precio = Math.round(d.precio * 100);
      d.stock = +d.stock;
    }
    const b = e.target.querySelector("button");
    b.disabled = true;
    try {
      await api("productos", d);
      modal.close();
      await cargar();
    } catch (e) {
      error(e);
    } finally {
      b.disabled = false;
    }
  };
}
function reportes() {
  const fin = periodo === -7 ? "2026-12-23" : db.hoy,
    ventana = Math.abs(periodo);
  const dias = Array.from({ length: ventana }, (_, i) =>
    new Date(Date.parse(fin) - (ventana - 1 - i) * 86400000)
      .toISOString()
      .slice(0, 10),
  );
  const ventas = db.ventas.filter((v) => dias.includes(v.fecha.slice(0, 10)));
  const suma = (a, k = "total") => a.reduce((s, v) => s + v[k], 0);
  const total = suma(ventas),
    items = ventas.flatMap((v) => v.lineas);
  const colores = ["#118b79", "#344e83", "#edab46"];
  let grados = 0;
  const leyenda = pagos.map((p, i) => {
    let importe = suma(ventas.filter((v) => v.pago === p)),
      inicio = grados;
    grados += (importe * 100) / (total || 1);
    return {
      p,
      importe,
      color: colores[i],
      css: `${colores[i]} ${inicio}% ${grados}%`,
    };
  });
  const barras = Array.from({ length: 7 }, (_, i) => {
    const grupo = dias.slice((i * ventana) / 7, ((i + 1) * ventana) / 7);
    const n = suma(ventas.filter((v) => grupo.includes(v.fecha.slice(0, 10))));
    return { n, d: grupo[0].slice(-2) + "/" + grupo[0].slice(5, 7) };
  });
  let max = Math.max(...barras.map((b) => b.n), 1);
  const top = db.productos
    .map((p) => {
      let a = items.filter((x) => x.sku === p.sku);
      return { ...p, n: suma(a, "cantidad"), monto: suma(a) };
    })
    .filter((p) => p.n)
    .sort((a, b) => b.monto - a.monto)
    .slice(0, 5);
  main.innerHTML =
    head(
      "Reporte de ventas",
      `${fecha(dias[0])} – ${fecha(fin)} · ${db.demo ? "Ventas ficticias de demostración" : "Incluye todos los registros locales"}`,
      `<select aria-label="Periodo" onchange="periodo=+this.value;reportes()">${db.demo ? `<option value="-7" ${periodo === -7 ? "selected" : ""}>Semana de ejemplo</option>` : ""}${[7, 28].map((d) => `<option value="${d}" ${d === periodo ? "selected" : ""}>Últimos ${d} días</option>`).join("")}</select>`,
    ) +
    `<div class="metrics">${[
      ["Ventas totales", money(total), "wallet"],
      ["Operaciones", ventas.length, "receipt"],
      [
        "Venta promedio",
        money(Math.round(total / (ventas.length || 1))),
        "trending-up",
      ],
      ["IGV acumulado", money(suma(ventas, "igv")), "percent"],
    ]
      .map(
        ([t, n, i]) =>
          `<div class="panel"><div class="spread"><p>${t}</p>${icon(i)}</div><h1>${n}</h1></div>`,
      )
      .join("")}</div>
 <div class="duo"><div class="panel"><h2>Ingresos por ${ventana === 7 ? "día" : "intervalo"}</h2><p class="sub">Soles · ${ventana === 7 ? "Total diario" : "Grupos de cuatro días desde la fecha indicada"}</p>
 <div class="bars">${barras.map((b) => `<div class="bar" title="${money(b.n)}"><b>${(b.n / 100).toLocaleString("es-PE", { maximumFractionDigits: 2 })}</b><i style="height:${(b.n * 76) / max}%"></i><small>${b.d}</small></div>`).join("")}</div></div>
 <div class="panel"><h2>Medios de pago</h2><div class="ring" style="background:${total ? "conic-gradient(" + leyenda.map((l) => l.css).join(",") + ")" : "#eee"}"><div><h2>${ventas.length}</h2><small>ventas</small></div></div>
 ${leyenda.map((l) => `<div class="spread legend"><span><i class="dot" style="background:${l.color}"></i>${l.p}</span><b>${money(l.importe)} · ${((l.importe * 100) / (total || 1)).toFixed(1)} %</b></div>`).join("")}</div></div>
 <h2 style="margin-bottom:13px">Productos con mayores ingresos</h2>${tabla(
   ["Producto", "Categoría", "Unidades", "Ingresos", "Participación"],
   top.map(
     (p) =>
       `<tr><td><b>${esc(p.nombre)}</b></td><td>${p.categoria}</td><td>${p.n}</td><td>${money(p.monto)}</td><td>${((p.monto * 100) / total).toFixed(1)} %</td></tr>`,
   ),
 )}`;
  icons();
}
function ayuda() {
  abrir(
    "Killa POS · Ventas y facturación",
    `<div class="stack"><p>En Facturación puedes enviar facturas a SUNAT Beta y descargar sus constancias.<br>Proyecto de Computación Paralela y Distribuida · Grupo A<br>Universidad Nacional del Altiplano de Puno</p>
 <div class="soft"><h3>1. Prepara la venta</h3><p>Agrega productos y elige un medio de pago simulado. Un ticket es interno. Para una factura, consulta un RUC 20 activo y habido.</p></div>
 <div class="soft"><h3>Comprobar el RUC en SUNAT</h3><p>En Portal SUNAT, prepara el número y abre la web oficial. Copia la ficha o utiliza la extensión opcional. La caja compara los datos con el corte local antes de asignarlos.</p></div>
 <div class="soft"><h3>2. Registra y revisa</h3><p>Confirma el registro para descontar stock. En Ventas puedes imprimir el detalle y obtener el XML firmado.</p></div>
 <div class="soft"><h3>3. Envía una prueba</h3><p>Usa exclusivamente operaciones ficticias. SUNAT Beta comprueba la estructura. La constancia se descarga desde Ventas. Evita envíos masivos.</p></div>
 <small>Padrón del ${fecha(db.padron.fecha)} · Hora de Lima · Moneda PEN</small></div>`,
  );
}
document.addEventListener("keydown", (e) => {
  if (
    !modal.open &&
    e.key === "/" &&
    $("q") &&
    document.activeElement !== $("q")
  ) {
    e.preventDefault();
    $("q").focus();
  }
});
cargar().catch(error);

let grupo = 0,
  conexionAPI = null,
  verificando = false;
function servicio() {
  const facturas = db.ventas.filter((v) => v.tipo === "Factura");
  const ultima = conexionAPI;
  const estado = verificando
    ? "Consultando a SUNAT…"
    : ultima?.error
      ? "Sin verificar"
      : ultima
        ? "WSDL verificado"
        : "Sin comprobar";
  const categorias = [
    ["Todas", "files", facturas],
    [
      "Pendientes",
      "clock",
      facturas.filter((v) =>
        ["Pendiente", "Sin confirmar", "Enviando"].includes(v.estado),
      ),
    ],
    [
      "Aceptadas",
      "circle-check",
      facturas.filter((v) => v.estado === "Aceptada"),
    ],
    [
      "Rechazadas",
      "circle-alert",
      facturas.filter((v) => v.estado === "Rechazada"),
    ],
  ];
  const listado = categorias[grupo][2];
  main.innerHTML =
    head(
      "Facturación electrónica",
      "Emisión y seguimiento de facturas en SUNAT Beta",
      btn("Actualizar", "refresh-cw", "cargar().catch(error)") +
        btn("Nueva venta", "plus", "vista(0)", "primary"),
    ) +
    `<div class="metrics facturas">${categorias.map(([n, ic, arr], i) => `<button class="panel ${i === grupo ? "elegida" : ""}" aria-pressed="${i === grupo}" onclick="grupo=${i};servicio()"><div class="spread">${n}${icon(ic)}</div><b>${arr.length}</b></button>`).join("")}</div>
  <div class="spread head"><div><h2>Facturas</h2><p>Abre un documento para enviarlo, imprimirlo o revisar su constancia.</p></div></div>
  <div id="envios">${
    listado.length
      ? tabla(
          [
            "Factura",
            "Cliente",
            "Fecha",
            "Importe",
            "Estado",
            "Constancia",
            "",
          ],
          listado.map(
            (v) =>
              `<tr><td><b>${esc(v.numero)}</b></td><td class="clip">${esc(v.cliente.nombre)}</td><td>${fecha(v.fecha)}</td><td>${money(v.total)}</td><td>${badge(v.estado)}</td><td>${v.cdr ? `<a class="link" href="/api/ventas/${v.id}/cdr">${icon("download")} CDR</a>` : "—"}</td><td><button class="link" onclick="detalle(db.ventas.find(x=>x.id===${v.id}))">Ver factura ${icon("chevron-right")}</button></td></tr>`,
          ),
        )
      : vacio(
          grupo ? "Sin facturas en este grupo" : "Todavía no hay facturas",
          grupo
            ? "Selecciona Todas para ver el historial."
            : "Registra una factura en Caja para iniciar el envío.",
          "file-text",
        )
  }</div>
  <section class="panel conector">
  <div class="spread"><div><h3>Conexión con la API de SUNAT</h3><p role="status">${verificando ? "Consultando el servicio…" : ultima?.error ? esc(ultima.error) : ultima ? `WSDL verificado · HTTP ${ultima.http} · ${ultima.ms} ms · ${fecha(ultima.fecha)} a las ${ultima.fecha.slice(11, 19)}` : "Puedes comprobar el servicio sin enviar una factura."}</p></div>${btn("Comprobar conexión", "activity", "probarAPI()")}</div>
  <details><summary>Información técnica</summary><p>La aplicación consulta el <a href="${esc(db.wsdl)}" target="_blank" rel="noopener">contrato WSDL de billService</a>. Para enviar una factura utiliza la operación SOAP sendBill.</p>
  ${ultima?.operaciones ? `<p>Operaciones publicadas · ${ultima.operaciones.map(esc).join(", ")}</p>` : ""}</details></section>
  <p class="apipie">SUNAT Beta · Comprobantes de práctica sin valor tributario.</p>`;
  icons();
}
async function probarAPI() {
  if (verificando) return;
  verificando = true;
  servicio();
  try {
    conexionAPI = await api("sunat/comprobar", {});
  } catch (e) {
    conexionAPI = { error: e.message };
  } finally {
    verificando = false;
    if (page === 4) servicio();
  }
}

// Vista de los documentos que pertenecen a la misma venta. No realiza envíos.
async function intercambio(id, boton) {
  const v = db.ventas.find((x) => x.id === id);
  const raiz = "/api/ventas/" + id + "/";
  async function leer(sufijo) {
    const res = await fetch(raiz + sufijo, { cache: "no-store" });
    if (!res.ok) throw Error("No se pudo abrir el XML de la operación.");
    const xml = new DOMParser().parseFromString(
      await res.text(),
      "application/xml",
    );
    if (xml.querySelector("parsererror"))
      throw Error("El archivo XML no es legible.");
    return xml.documentElement;
  }
  const hijo = (padre, nombre) =>
    Array.from(padre.children).find((x) => x.localName === nombre);
  const fragmento = (nodos) =>
    nodos
      .filter(Boolean)
      .map((n) => {
        const at = n.hasAttribute("currencyID")
          ? ' currencyID="' + n.getAttribute("currencyID") + '"'
          : "";
        return `<span>&lt;${esc(n.nodeName + at)}&gt;</span><b>${esc(n.textContent)}</b><span>&lt;/${esc(n.nodeName)}&gt;</span>`;
      })
      .join("\n");
  boton.disabled = true;
  try {
    const factura = await leer("xml");
    const cdr = v.cdr ? await leer("cdr-xml") : null;
    if (!boton.isConnected || !modal.open) return;
    const campos = [
      hijo(factura, "ID"),
      hijo(factura, "IssueDate"),
      hijo(hijo(factura, "LegalMonetaryTotal"), "PayableAmount"),
    ];
    const respuesta = cdr?.getElementsByTagNameNS("*", "Response")[0];
    const detalle = respuesta
      ? [
          hijo(respuesta, "ReferenceID"),
          hijo(respuesta, "ResponseCode"),
          hijo(respuesta, "Description"),
        ]
      : [];
    abrir(
      "Intercambio XML · " + esc(v.numero),
      `<div class="stack documentosxml">
      <div class="spread"><p>Facturación electrónica · SUNAT Beta</p>${badge(v.estado)}</div>
      <section><div class="spread"><h3>1. Factura de la caja</h3><a class="link" href="${raiz}xml">${icon("download")} Factura XML</a></div>
      <p>Número, fecha de emisión y total en soles.</p><pre>${fragmento(campos)}</pre></section>
      <section><div class="spread"><h3>2. Respuesta de SUNAT</h3>${cdr ? `<a class="link" href="${raiz}cdr-xml">${icon("download")} CDR en XML</a>` : ""}</div>
      ${respuesta ? `<p>Referencia, código y mensaje de la constancia.</p><pre>${fragmento(detalle)}</pre>` : `<p class="soft">Aún no hay constancia. Estado de la factura · ${esc(v.estado)}</p>`}</section>
      <small>Se muestran campos seleccionados. Los enlaces descargan los XML completos.</small>
      ${btn("Volver a la factura", "arrow-left", `detalle(db.ventas.find(x=>x.id===${id}))`, "wide")}</div>`,
    );
  } catch (e) {
    error(e);
  } finally {
    boton.disabled = false;
  }
}
