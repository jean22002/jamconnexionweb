import { useState, useEffect, useCallback } from 'react';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;

// Pastille messagerie : messages reçus non lus, rafraîchie toutes les 20 s, au retour sur l'onglet et sur notification
export const useUnreadMessages = (token) => {
  const [count, setCount] = useState(0);

  const refresh = useCallback(async () => {
    if (!token) return;
    try {
      const res = await axios.get(`${API}/api/messages/inbox`, { headers: { Authorization: `Bearer ${token}` } });
      setCount((res.data || []).filter(m => !m.is_read).length);
    } catch (e) {
      // silencieux : la pastille garde sa dernière valeur
    }
  }, [token]);

  useEffect(() => {
    refresh();
    const interval = setInterval(refresh, 20000);
    const onVisible = () => { if (document.visibilityState === 'visible') refresh(); };
    document.addEventListener('visibilitychange', onVisible);
    window.addEventListener('refresh-notifications', refresh);
    window.addEventListener('refresh-messages', refresh);
    return () => {
      clearInterval(interval);
      document.removeEventListener('visibilitychange', onVisible);
      window.removeEventListener('refresh-notifications', refresh);
      window.removeEventListener('refresh-messages', refresh);
    };
  }, [refresh]);

  return count;
};
