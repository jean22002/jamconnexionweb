import React from "react";
import ReactDOM from "react-dom/client";
import axios from "axios";
import "@/index.css";
import App from "@/App";
import { installChunkErrorRecovery } from "@/utils/lazyWithReload";

installChunkErrorRecovery();

// Configure axios to send cookies with every request (httpOnly cookies)
axios.defaults.withCredentials = true;

// Add interceptor to include Bearer token in all requests (for cross-domain compatibility)
axios.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Build 260 — image cassée (lien mort, ancien serveur) : remplacée par un visuel neutre aux couleurs du site
const IMG_FALLBACK = "data:image/svg+xml;utf8," + encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2a1035"/><stop offset="1" stop-color="#0e2a33"/></linearGradient></defs><rect width="100" height="100" fill="url(#g)"/><path d="M50 28a9 9 0 0 1 9 9v13a9 9 0 0 1-18 0V37a9 9 0 0 1 9-9zm-15 22a15 15 0 0 0 30 0M50 65v8" fill="none" stroke="#c026d3" stroke-width="4" stroke-linecap="round"/></svg>'
);
document.addEventListener("error", (e) => {
  const img = e.target;
  if (img?.tagName === "IMG" && !img.dataset.fallbackApplied) {
    img.dataset.fallbackApplied = "1";
    img.src = IMG_FALLBACK;
  }
}, true);


const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
