// Solo participa en una pestaña iniciada por la caja. Nunca envía el formulario.
(async () => {
  const { ruc } = await chrome.runtime.sendMessage({ tipo: "inicio" });
  if (!ruc) return;
  const entrada = [...document.querySelectorAll("input")].find(
    (el) =>
      el.getClientRects().length &&
      !el.disabled &&
      /ruc/i.test([el.id, el.name, el.placeholder].join(" ")),
  );
  if (entrada && !entrada.value) {
    entrada.value = ruc;
    entrada.dispatchEvent(new Event("input", { bubbles: true }));
    entrada.dispatchEvent(new Event("change", { bubbles: true }));
    entrada.focus();
  }
  function ficha() {
    const t = document.body.innerText;
    const a = t.search(/(?:n[úu]mero\s+de\s+)?\bRUC\s*:\s*\d{11}/i);
    if (a < 0) return "";
    const visible = t.slice(a);
    const fin = visible.search(/domicilio\s+fiscal\s*:/i);
    if (fin < 0 || fin > 14000) return "";
    const datos = visible.slice(0, fin).trim();
    return /condici[óo]n\s+(del\s+)?contribuyente/i.test(datos) ? datos : "";
  }
  let btn;
  const timer = setInterval(() => {
    const texto = ficha();
    if (!texto || btn) return;
    btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = "Comparar en Killa POS";
    btn.style.cssText =
      "position:fixed;right:20px;bottom:22px;z-index:2147483000;padding:15px;border:0;border-radius:10px;color:#fff;background:#006c5b;font:600 15px system-ui;box-shadow:0 4px 22px #0003;cursor:pointer";
    btn.addEventListener("click", async (e) => {
      if (!e.isTrusted) return;
      const texto = ficha();
      if (!texto.includes(ruc)) {
        btn.textContent = "RUC distinto · revisa la ficha";
        return;
      }
      const resp = await chrome.runtime.sendMessage({ tipo: "ficha", texto });
      btn.textContent = resp?.ok
        ? "Ficha enviada a la caja"
        : "Sesión vencida · copia la ficha";
      btn.disabled = true;
    });
    document.body.append(btn);
    clearInterval(timer);
  }, 700);
  setTimeout(() => clearInterval(timer), 300000);
})();
