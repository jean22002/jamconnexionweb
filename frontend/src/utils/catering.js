export const cateringLabel = (s) => {
  if (!s?.has_catering) return "";
  const parts = [];
  if (s.catering_respect) parts.push("Repas");
  if (s.catering_drinks_tbd) parts.push("Boissons à définir");
  else if (s.catering_drinks > 0) parts.push(`${s.catering_drinks} boisson${s.catering_drinks > 1 ? "s" : ""} par membre`);
  if (s.catering_tbd) parts.push("À définir avec l'artiste");
  return `🍽️ ${parts.length ? parts.join(" · ") : "Restauration proposée"}`;
};

export const attendanceLabel = (s) => {
  const v = s?.expected_attendance;
  if (v === null || v === undefined || v === "" || v === "0" || v === 0) return "";
  return /^\d+$/.test(String(v)) ? `👥 ${v} personnes` : `👥 ${v}`;
};

export const paymentLabel = (s) => (s?.payment_method === "promotion" ? "🎁 Promotion" : s?.payment || "");
