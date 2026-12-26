import { Link } from "react-router-dom";
import { ArrowLeft, Mail } from "lucide-react";
import { ContactForm } from "../components/contact/ContactForm";

const CONTACT_EMAIL = "contactjamconnexion@gmail.com";

export default function Contact() {
  return (
    <div className="min-h-screen bg-background" data-testid="contact-page">
      <div className="max-w-2xl mx-auto px-6 py-8">
        <Link to="/" className="inline-flex items-center gap-2 text-muted-foreground hover:text-white transition-colors" data-testid="contact-back-link">
          <ArrowLeft className="w-4 h-4" /> Retour
        </Link>
        <div className="mt-10 mb-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
          <h1 className="font-heading font-bold text-4xl sm:text-5xl mb-3">Contactez-nous</h1>
          <p className="text-muted-foreground">
            Un problème technique, une question sur votre compte ou une suggestion ? Écrivez-nous, nous répondons par email.
          </p>
          <p className="mt-3 text-sm text-muted-foreground inline-flex items-center gap-2">
            <Mail className="w-4 h-4 text-primary" />
            <a href={`mailto:${CONTACT_EMAIL}`} className="text-primary hover:underline" data-testid="contact-email-link">{CONTACT_EMAIL}</a>
          </p>
        </div>
        <ContactForm />
      </div>
    </div>
  );
}

