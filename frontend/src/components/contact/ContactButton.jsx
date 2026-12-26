import { useState } from "react";
import { Mail } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "../ui/dialog";
import { ContactForm } from "./ContactForm";

// Bouton « Contact » du pied de page : ouvre le formulaire dans une fenêtre
export const ContactButton = ({ testId = "footer-contact-btn" }) => {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" onClick={() => setOpen(true)} data-testid={testId}
        className="inline-flex items-center gap-2 h-10 px-4 rounded-full border border-primary/40 text-sm font-medium text-white hover:bg-primary/15 hover:border-primary transition-colors">
        <Mail className="w-4 h-4 text-primary" /> Contact
      </button>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto" data-testid="contact-dialog">
          <DialogHeader>
            <DialogTitle className="font-heading">Contactez-nous</DialogTitle>
            <DialogDescription>Nous vous répondons par email.</DialogDescription>
          </DialogHeader>
          {open && <ContactForm compact />}
        </DialogContent>
      </Dialog>
    </>
  );
};
