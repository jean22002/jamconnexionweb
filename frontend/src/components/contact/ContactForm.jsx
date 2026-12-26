import { useEffect, useState } from "react";
import axios from "axios";
import { CheckCircle, Loader2, Send } from "lucide-react";
import { Button } from "../ui/button";
import { Input } from "../ui/input";
import { Label } from "../ui/label";
import { Textarea } from "../ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../ui/select";
import { useAuth } from "../../context/AuthContext";
import { formatApiErrorDetail } from "../AuthShell";
import { ProfileNameInput } from "./ProfileNameInput";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const ROLE_LABELS = { musician: "Musicien", venue: "Établissement", melomane: "Mélomane", admin: "Admin" };

export const ContactForm = ({ compact = false }) => {
  const { user } = useAuth();
  const [subjects, setSubjects] = useState([]);
  const [form, setForm] = useState({ name: "", email: "", profile_name: "", profile_id: null, profile_type: null, subject: "", message: "" });
  const [loading, setLoading] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    axios.get(`${API}/contact/subjects`).then((r) => setSubjects(r.data)).catch(() => {});
  }, []);

  useEffect(() => {
    if (!user) return;
    setForm((f) => ({ ...f, name: f.name || user.name || "", email: f.email || user.email || "" }));
    const token = localStorage.getItem("token");
    if (!token) return;
    axios.get(`${API}/contact/my-profile`, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => r.data?.id && setForm((f) => (f.profile_id || f.profile_name ? f : { ...f, profile_name: r.data.name || "", profile_id: r.data.id, profile_type: r.data.type })))
      .catch(() => {});
  }, [user]);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (!form.subject) return setError("Choisissez l'objet de votre message");
    if (form.message.trim().length < 10) return setError("La raison de votre message doit contenir au moins 10 caractères");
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

  if (sent) return <ContactSent email={form.email} />;
  const h = compact ? "h-11" : "h-12";
  return (
    <form onSubmit={submit} className={compact ? "space-y-4" : "space-y-5 rounded-2xl border border-white/10 bg-black/20 p-6 backdrop-blur-md"} data-testid="contact-form">
      <Field id="contact-profile" label="Nom de votre profil (si vous êtes inscrit)">
        <ProfileNameInput value={form.profile_name} profileId={form.profile_id} onChange={(profile_name, profile_id, profile_type) => setForm({ ...form, profile_name, profile_id, profile_type })} />
      </Field>
      <div className="grid sm:grid-cols-2 gap-4">
        <Field id="contact-name" label="Votre nom">
          <Input id="contact-name" required maxLength={100} value={form.name} onChange={set("name")} className={`${h} bg-black/20 border-white/10`} data-testid="contact-name-input" />
        </Field>
        <Field id="contact-email" label="Email (pour vous répondre)">
          <Input id="contact-email" type="email" required value={form.email} onChange={set("email")} className={`${h} bg-black/20 border-white/10`} data-testid="contact-email-input" />
        </Field>
      </div>
      <Field id="contact-subject" label="Objet">
        <Select value={form.subject} onValueChange={(v) => setForm({ ...form, subject: v })}>
          <SelectTrigger id="contact-subject" className={`${h} bg-black/20 border-white/10`} data-testid="contact-subject-select">
            <SelectValue placeholder="Choisissez l'objet" />
          </SelectTrigger>
          <SelectContent className="z-[200]">
            {subjects.map((s) => (
              <SelectItem key={s.value} value={s.value} data-testid={`contact-subject-${s.value}`}>{s.label}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>
      <Field id="contact-message" label="Raison de votre message">
        <Textarea id="contact-message" required rows={compact ? 5 : 7} maxLength={5000} value={form.message} onChange={set("message")}
          placeholder="Expliquez-nous la raison de votre message (pour un bug : la page, ce que vous avez fait, le message d'erreur…)"
          className="bg-black/20 border-white/10" data-testid="contact-message-input" />
      </Field>
      {error && <p className="text-sm text-red-500" data-testid="contact-error">{error}</p>}
      <Button type="submit" disabled={loading} className={`w-full ${h} rounded-full font-heading font-semibold`} data-testid="contact-submit-btn">
        {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><Send className="w-4 h-4 mr-2" />Envoyer le message</>}
      </Button>
    </form>
  );
};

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
