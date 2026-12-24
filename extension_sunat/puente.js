const origen = "https://e-consultaruc.sunat.gob.pe";
const base = origen + "/cl-ti-itmrconsruc/";
const store = chrome.storage.session;
async function gestionar(m, s) {
  const url = new URL(s.url);
  if (!s.tab || s.frameId !== 0) return {};
  if (
    m.tipo === "abrir" &&
    ["http://127.0.0.1:5078", "http://localhost:5078"].includes(url.origin) &&
    url.pathname === "/" &&
    /^20[0-9]{9}$/.test(m.ruc) &&
    /^[a-f0-9-]{36}$/.test(m.solicitud)
  ) {
    const tab = await chrome.tabs.create({ url: "about:blank" });
    await store.set({
      [tab.id]: {
        destino: s.tab.id,
        ruc: m.ruc,
        solicitud: m.solicitud,
        vence: Date.now() + 300000,
      },
    });
    await chrome.tabs.update(tab.id, {
      url: base + "FrameCriterioBusquedaWeb.jsp",
    });
    return { ok: true };
  }
  if (!url.href.startsWith(base)) return {};
  const id = String(s.tab.id),
    ref = (await store.get(id))[id];
  if (!ref || ref.vence < Date.now()) {
    await store.remove(id);
    return {};
  }
  if (m.tipo === "inicio") return { ruc: ref.ruc };
  if (
    m.tipo === "ficha" &&
    typeof m.texto === "string" &&
    m.texto.length <= 14000
  ) {
    const resp = await chrome.tabs.sendMessage(ref.destino, {
      tipo: "killa-ficha",
      ruc: ref.ruc,
      solicitud: ref.solicitud,
      texto: m.texto,
    });
    if (resp?.ok) {
      await store.remove(id);
      await chrome.tabs.update(ref.destino, { active: true });
    }
    return resp;
  }
  return {};
}
chrome.runtime.onMessage.addListener((m, s, reply) => {
  gestionar(m, s)
    .then(reply)
    .catch(() => reply({ ok: false }));
  return true;
});
chrome.tabs.onRemoved.addListener((id) => store.remove(String(id)));
