import { useLocation } from 'react-router-dom';
import { JamSocialLinks } from './JamSocialLinks';
import { ContactButton } from './contact/ContactButton';

// Build 324b — réseaux sociaux en bas de toutes les pages (l'accueil a son propre pied de page)
export const SiteSocialFooter = () => {
  const { pathname } = useLocation();
  if (pathname === '/') return null;
  return (
    <footer className="border-t border-white/10 py-6 mt-8" data-testid="site-social-footer">
      <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-3">
        <p className="text-sm text-muted-foreground">Suivez Jam Connexion</p>
        <div className="flex items-center gap-4 flex-wrap justify-center">
          <JamSocialLinks />
          <ContactButton />
        </div>
      </div>
    </footer>
  );
};
