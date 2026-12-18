export const apiErrorMessage = (error, fallback = "Une erreur est survenue") => {
  const d = error?.response?.data?.detail;
  if (!d) return fallback;
  if (typeof d === "string") return d;
  if (d.message) return d.message;
  if (Array.isArray(d)) return d.map((x) => x.msg).join(", ");
  return fallback;
};

export const apiErrorCode = (error) => error?.response?.data?.detail?.code;

// Build 302 — erreurs de paiement codées : ouvre la saisie de date de naissance si besoin
export const handleCheckoutError = (error, toastFn, fallback) => {
  const code = apiErrorCode(error);
  if (code === "BIRTH_DATE_REQUIRED") window.dispatchEvent(new Event("jc:birthdate-required"));
  toastFn(apiErrorMessage(error, fallback));
  return Boolean(code);
};
