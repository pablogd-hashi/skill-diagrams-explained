// explorable-code kit: small helpers shared by every page. No dependencies.
const X = (function () {
  const ICONS = JSON.parse((document.getElementById("icons") || { textContent: "{}" }).textContent || "{}");
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const $ = (id) => document.getElementById(id);
  function icon(name) {
    const paths = ICONS[name] || [];
    return '<svg viewBox="0 0 24 24" aria-hidden="true">' + paths.map((p) => '<path fill="currentColor" fill-rule="evenodd" d="' + p[0] + '"/>').join("") + "</svg>";
  }
  // tile("vault", "Vault", {tag:"button", cls:"on", badge:2, attrs:'id="x"'})
  function tile(name, label, o = {}) {
    const tag = o.tag || "span";
    return "<" + tag + ' class="tile' + (o.cls ? " " + o.cls : "") + '" ' + (o.attrs || "") + ">" +
      (o.badge ? '<span class="badge">' + o.badge + "</span>" : "") +
      '<span class="sq">' + icon(name) + "</span><span>" + esc(label) + "</span></" + tag + ">";
  }
  const badge = (n) => '<span class="badge">' + n + "</span>";
  // conn("public key", "r")  r = left to right, l = right to left; extra classes: idle, fail, dot
  const conn = (label, dir, cls) => '<span class="conn ' + dir + (cls ? " " + cls : "") + '"><i>' + esc(label || "") + "</i><b></b><s></s></span>";
  // keys({ArrowRight: fn, r: fn}) ; F always toggles full screen
  function keys(map) {
    document.addEventListener("keydown", (e) => {
      if (e.metaKey || e.ctrlKey || e.altKey || e.target.closest("summary,input,textarea,select")) return;
      const k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
      if (k === "f") { document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen && document.documentElement.requestFullscreen(); return; }
      if (map[k]) { map[k](e); e.preventDefault(); }
    });
  }
  return { $, esc, icon, tile, badge, conn, keys };
})();
