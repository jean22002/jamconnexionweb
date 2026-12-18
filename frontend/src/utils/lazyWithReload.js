import { lazy as reactLazy } from "react";

// Build 307 — onglet resté ouvert pendant un déploiement : les anciens fichiers JS n'existent plus.
// On recharge la page une seule fois pour récupérer la nouvelle version au lieu d'un écran noir.
const KEY = "jc_chunk_reload_at";

const isChunkError = (e) => /ChunkLoadError|Loading chunk|Loading CSS chunk|dynamically imported module/i.test(`${e?.name} ${e?.message}`);

export const reloadOnceForChunkError = (e) => {
  if (!isChunkError(e)) return false;
  const last = Number(sessionStorage.getItem(KEY) || 0);
  if (Date.now() - last < 30000) return false;
  sessionStorage.setItem(KEY, String(Date.now()));
  window.location.reload();
  return true;
};

export const lazy = (factory) =>
  reactLazy(() => factory().catch((e) => {
    if (reloadOnceForChunkError(e)) return new Promise(() => {});
    throw e;
  }));

export const installChunkErrorRecovery = () => {
  window.addEventListener("unhandledrejection", (ev) => reloadOnceForChunkError(ev.reason));
  window.addEventListener("error", (ev) => reloadOnceForChunkError(ev.error || ev));
};
