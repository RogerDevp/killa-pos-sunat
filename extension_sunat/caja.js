if (
  ["http://127.0.0.1:5078", "http://localhost:5078"].includes(
    location.origin,
  ) &&
  location.pathname === "/"
) {
  document.documentElement.dataset.killaExtension = "2";
  document.addEventListener(
    "click",
    (event) => {
      if (!event.isTrusted || !event.target.closest("#abrirPortal")) return;
      const ruc = document.querySelector("#ruc")?.value;
      const solicitud =
        document.querySelector("#abrirPortal")?.dataset.solicitud;
      if (!/^20[0-9]{9}$/.test(ruc) || !solicitud) return;
      chrome.runtime
        .sendMessage({ tipo: "abrir", ruc, solicitud })
        .then((resp) => {
          if (!resp?.ok)
            window.postMessage(
              { tipo: "killa-error", solicitud },
              location.origin,
            );
        });
    },
    true,
  );
  chrome.runtime.onMessage.addListener((msg, _, reply) => {
    if (
      msg.tipo === "killa-ficha" &&
      document.querySelector("#abrirPortal")?.dataset.solicitud ===
        msg.solicitud
    ) {
      window.postMessage(msg, location.origin);
      reply({ ok: true });
    } else reply({ ok: false });
  });
}
