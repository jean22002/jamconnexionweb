import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import axios from "axios";
import { ArrowLeft, CheckCircle, Loader2, Mail, Send } from "lucide-react";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Textarea } from "../components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../components/ui/select";
import { useAuth } from "../context/AuthContext";
import { formatApiErrorDetail } from "../components/AuthShell";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const CONTACT_EMAIL = "contactjamconnexion@gmail.com";
const ROLE_LABELS = { musician: "Musicien", venue: "Établissement", melomane: "Mélomane", admin: "Admin" };

export default function Contact() {
  const { user } = useAuth();
  const [subjects, setSubjects] = useState([]);
  const [form, setForm] = useState({ name: "", email: "", subject: "", message: "" });
  const [loading, setLoading] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    axios.get(`${API}/contact/subjects`).then((r) => setSubjects(r.data)).catch(() => {});
  }, []);

  useEffect(() => {
    if (user) setForm((f) => ({ ...f, name: f.name || user.name || "", email: f.email || user.email || "" }));
  }, [user]);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (!form.subject) return setError("Choisissez un sujet");
    if (form.message.trim().length < 10) return setError("Votre message doit contenir au moins 10 caractères");
    setLoading(true);
    try {
      await axios.post(`${API}/contact`, { ...form, role: user ? ROLE_LABELS[user.role] : null });
      setSent(true);
    } catch (err) {
      setError(err.response?.status === 429
        ? "Trop de messages envoyés. Réessayez dans une heure."
        : formatApiErrorDetail(err.response?.data?.detail) || err.message);
    } finally {
      setLoading(false);
    }
  };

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
        {sent ? <ContactSent email={form.email} /> : (
          <form onSubmit={submit} className="space-y-5 rounded-2xl border border-white/10 bg-black/20 p-6 backdrop-blur-md">
            <div className="grid sm:grid-cols-2 gap-4">
              <Field id="contact-name" label="Nom">
                <Input id="contact-name" required maxLength={100} value={form.name} onChange={set("name")} className="h-12 bg-black/20 border-white/10" data-testid="contact-name-input" />
              </Field>
              <Field id="contact-email" label="Email">
                <Input id="contact-email" type="email" required value={form.email} onChange={set("email")} className="h-12 bg-black/20 border-white/10" data-testid="contact-email-input" />
              </Field>
            </div>
            <Field id="contact-subject" label="Sujet">
              <Select value={form.subject} onValueChange={(v) => setForm({ ...form, subject: v })}>
                <SelectTrigger id="contact-subject" className="h-12 bg-black/20 border-white/10" data-testid="contact-subject-select">
                  <SelectValue placeholder="Choisissez un sujet" />
                </SelectTrigger>
                <SelectContent>
                  {subjects.map((s) => (
                    <SelectItem key={s.value} value={s.value} data-testid={`contact-subject-${s.value}`}>{s.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </Field>
            <Field id="contact-message" label="Message">
              <Textarea id="contact-message" required rows={7} maxLength={5000} value={form.message} onChange={set("message")}
                placeholder="Décrivez votre demande (pour un bug : la page, ce que vous avez fait, le message d'erreur…)"
                className="bg-black/20 border-white/10" data-testid="contact-message-input" />
            </Field>
            {error && <p className="text-sm text-red-500" data-testid="contact-error">{error}</p>}
            <Button type="submit" disabled={loading} className="w-full h-12 rounded-full font-heading font-semibold" data-testid="contact-submit-btn">
              {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><Send className="w-4 h-4 mr-2" />Envoyer le message</>}
            </Button>
          </form>
        )}
      </div>
    </div>
  );
}

const Field = ({ id, label, children }) => (
  <div className="space-y-2">
    <Label htmlFor={id}>{label}</Label>
    {children}
  </div>
);

const ContactSent = ({ email }) => (
  <div className="rounded-2xl border border-green-500/30 bg-green-500/10 p-6 space-y-3" data-testid="contact-success">
    <CheckCircle className="w-10 h-10 text-green-500" />
    <h2 className="font-heading font-bold text-lg">Message envoyé !</h2>
    <p className="text-muted-foreground">Merci, nous vous répondrons dès que possible à <strong className="text-white">{email}</strong>.</p>
  </div>
);
