import { useEffect, useState } from 'react';
import axios from 'axios';
import { Link } from 'react-router-dom';
import { Rocket } from 'lucide-react';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from './ui/dialog';
import { Button } from './ui/button';
import { JamSocialLinks } from './JamSocialLinks';
import { WaitlistForm } from './WaitlistForm';
import { LAUNCH_DATES } from '../config/launch';

const API = process.env.REACT_APP_BACKEND_URL;
export const SIGNUP_CLOSED_MESSAGE = "Jam Connexion ouvre ses portes dans quelques semaines ! Soyez patient, suivez-nous sur les réseaux sociaux pour être au courant de la sortie officielle.";

export const useSignupStatus = () => {
  const [open, setOpen] = useState(null);
  useEffect(() => {
    axios.get(`${API}/api/signup-status`).then((r) => setOpen(r.data.open)).catch(() => setOpen({}));
  }, []);
  return { isOpen: (role) => !open || open[role] !== false, loaded: open !== null };
};

export const isSignupClosedError = (err) => err?.response?.status === 403 && err?.response?.data?.detail?.code === 'signup_closed';

const Body = () => (
  <>
    <div className="w-14 h-14 rounded-full bg-primary/20 flex items-center justify-center mx-auto mb-4">
      <Rocket className="w-7 h-7 text-primary" />
    </div>
    <p className="text-center text-muted-foreground" data-testid="signup-closed-message">{SIGNUP_CLOSED_MESSAGE}</p>
    <ul className="text-center text-sm mt-3 space-y-0.5" data-testid="signup-closed-dates">
      {LAUNCH_DATES.map((d) => <li key={d.key}><span className="text-primary font-semibold">{d.label}</span> : ouverture le {d.dayLabel}</li>)}
    </ul>
    <div className="mt-4 text-left"><WaitlistForm /></div>
    <JamSocialLinks className="mt-4" />
  </>
);

export const SignupClosedDialog = ({ open, onClose }) => (
  <Dialog open={open} onOpenChange={(v) => !v && onClose()}>
    <DialogContent data-testid="signup-closed-dialog">
      <DialogHeader>
        <DialogTitle className="text-center">Bientôt l'ouverture !</DialogTitle>
        <DialogDescription className="sr-only">Inscriptions fermées</DialogDescription>
      </DialogHeader>
      <Body />
      <Button onClick={onClose} className="rounded-full mt-2" data-testid="signup-closed-ok">J'ai compris</Button>
    </DialogContent>
  </Dialog>
);

export const SignupClosedPage = () => (
  <div className="min-h-screen flex items-center justify-center p-6" data-testid="signup-closed-page">
    <div className="glassmorphism rounded-2xl p-8 max-w-md w-full">
      <h1 className="font-heading text-2xl font-bold text-center mb-4">Bientôt l'ouverture !</h1>
      <Body />
      <div className="flex justify-center gap-3 mt-6">
        <Link to="/"><Button variant="outline" className="rounded-full" data-testid="signup-closed-home">Accueil</Button></Link>
        <Link to="/auth"><Button className="rounded-full" data-testid="signup-closed-login">J'ai déjà un compte</Button></Link>
      </div>
    </div>
  </div>
);
