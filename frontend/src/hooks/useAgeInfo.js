import { useEffect, useState } from "react";
import axios from "axios";
import { useAuth } from "../context/AuthContext";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const ME = { musician: "musicians/me", venue: "venues/me", melomane: "melomanes/me" };

// Build 302 — is_adult / birth_date_missing du compte connecté (date jamais renvoyée)
export const useAgeInfo = () => {
  const { user, token } = useAuth();
  const [info, setInfo] = useState(null);
  useEffect(() => {
    const path = ME[user?.role];
    if (!path || !token) return setInfo(null);
    const load = () =>
      axios.get(`${API}/${path}`, { headers: { Authorization: `Bearer ${token}` } })
        .then((r) => setInfo({ is_adult: r.data.is_adult, birth_date_missing: r.data.birth_date_missing, path }))
        .catch(() => {});
    load();
    window.addEventListener("jc:age-updated", load);
    return () => window.removeEventListener("jc:age-updated", load);
  }, [user?.role, token]);
  return info;
};

export const askBirthDate = () => window.dispatchEvent(new Event("jc:birthdate-required"));
