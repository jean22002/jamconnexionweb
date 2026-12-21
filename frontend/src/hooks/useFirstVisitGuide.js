import { useEffect } from 'react';

// Build 324l — ouvre le guide une seule fois pour un compte récent (moins de 14 jours)
export const useFirstVisitGuide = (user, open) => {
  useEffect(() => {
    if (!user?.id) return;
    const key = `jc_guide_seen_${user.id}`;
    if (localStorage.getItem(key)) return;
    const created = user.created_at ? new Date(user.created_at) : null;
    if (!created || Date.now() - created.getTime() > 14 * 86400000) { localStorage.setItem(key, '1'); return; }
    const t = setTimeout(() => { localStorage.setItem(key, '1'); open(); }, 1500);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.id]);
};
