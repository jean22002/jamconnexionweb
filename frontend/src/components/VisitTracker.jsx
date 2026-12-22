import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;

const visitorId = () => {
  let id = localStorage.getItem('jc_visitor');
  if (!id) {
    id = (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(36).slice(2)}`);
    localStorage.setItem('jc_visitor', id);
  }
  return id;
};

// Build 324w — 1 visite comptée par session de navigation (hors admin)
export const VisitTracker = () => {
  const { pathname } = useLocation();
  useEffect(() => {
    if (sessionStorage.getItem('jc_visit_sent') || pathname.startsWith('/admin')) return;
    try {
      const user = JSON.parse(localStorage.getItem('user') || 'null');
      if (user?.role === 'admin') return;
    } catch { /* ignore */ }
    sessionStorage.setItem('jc_visit_sent', '1');
    axios.post(`${API}/api/visits`, { visitor_id: visitorId(), path: pathname }).catch(() => {});
  }, [pathname]);
  return null;
};
