import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';

// Build 324i — chaque nouvelle page s'ouvre en haut (sinon /tarifs s'ouvrait au milieu, cartes vides)
export const ScrollToTop = () => {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  return null;
};
