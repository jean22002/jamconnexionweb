import { Input } from '../ui/input';
import { Label } from '../ui/label';

const API = process.env.REACT_APP_BACKEND_URL;
export const gusoApi = (path) => `${API}/api/guso${path}`;
export const authHeaders = () => ({ Authorization: `Bearer ${localStorage.getItem('token')}` });
export const errMsg = (e, d) => e?.response?.data?.detail?.toString() || d;
export const frDay = (d) => (d ? `${String(d).slice(8, 10)}/${String(d).slice(5, 7)}/${String(d).slice(0, 4)}` : '');

export const PRIVACY_TEXT = "Vos informations administratives restent confidentielles. Elles ne sont jamais visibles sur votre profil public et peuvent être transmises à un établissement employeur pour préparer votre déclaration GUSO.";

export const GUSO_STATUS_STYLE = {
  not_sent: 'bg-white/10 text-muted-foreground', pending: 'bg-amber-500/20 text-amber-300',
  transmitted: 'bg-green-500/20 text-green-300', incomplete: 'bg-orange-500/20 text-orange-300',
  external: 'bg-cyan-500/15 text-cyan-300', removed: 'bg-white/10 text-muted-foreground', cancelled: 'bg-white/10 text-muted-foreground',
};

const GROUPS = [
  ['Identité', [['legal_last_name', 'text'], ['birth_last_name', 'text'], ['first_name', 'text'], ['sex', 'sex']]],
  ['GUSO', [['guso_number', 'guso']]],
  ['Naissance', [['dob', 'date'], ['birth_city', 'text'], ['birth_department', 'text'], ['birth_country', 'text'], ['nationality', 'text']]],
  ['Adresse postale', [['address_line', 'text'], ['postal_code', 'text'], ['city', 'text'], ['country', 'text']]],
  ['Emploi', [['function', 'text']]],
];
const HINT = {
  birth_last_name: 'Si différent du nom', birth_department: 'Ex : 11 (si né en France)', guso_number: '12 chiffres, visible dans votre espace guso.fr',
  function: 'Ex : Musicien guitariste',
};

// Formulaire commun (rubrique privée + page de demande)
export const GusoFields = ({ value, onChange, profile }) => {
  const set = (k, v) => onChange({ ...value, [k]: v });
  const req = new Set(profile.required);
  return (
    <div className="space-y-5" data-testid="guso-fields">
      {GROUPS.map(([title, fields]) => (
        <div key={title} className="space-y-3">
          <p className="text-xs uppercase tracking-wide text-muted-foreground">{title}</p>
          <div className="grid sm:grid-cols-2 gap-3">
            {fields.map(([k, type]) => (
              <div key={k} className="space-y-1">
                <Label htmlFor={`guso-${k}`} className="text-sm">{profile.labels[k] || (k === 'dob' ? 'Date de naissance' : k)}{req.has(k) && <span className="text-primary"> *</span>}</Label>
                {type === 'sex' ? (
                  <select id={`guso-${k}`} value={value[k] || ''} onChange={(e) => set(k, e.target.value)}
                    className="w-full h-9 rounded-md bg-black/20 border border-white/10 px-3 text-sm" data-testid={`guso-input-${k}`}>
                    <option value="">Non précisé</option><option value="F">Féminin</option><option value="M">Masculin</option>
                  </select>
                ) : k === 'dob' && profile.birth_date_locked ? (
                  <p className="h-9 flex items-center px-3 rounded-md bg-black/10 border border-white/10 text-sm" data-testid="guso-input-dob">{frDay(value.dob)}</p>
                ) : (
                  <Input id={`guso-${k}`} type={type === 'date' ? 'date' : 'text'} inputMode={type === 'guso' ? 'numeric' : undefined}
                    value={value[k] || ''}
                    onChange={(e) => set(k, type === 'guso' ? e.target.value.replace(/\D/g, '').slice(0, 12) : e.target.value)}
                    className={`bg-black/20 border-white/10 ${profile.missing.includes(k) ? 'border-orange-400/60' : ''}`} data-testid={`guso-input-${k}`} />
                )}
                {k === 'dob' && profile.birth_date_locked ? <p className="text-[11px] text-muted-foreground">Déjà renseignée sur votre compte</p>
                  : HINT[k] && <p className="text-[11px] text-muted-foreground">{HINT[k]}</p>}
              </div>
            ))}
          </div>
        </div>
      ))}
      <p className="text-[11px] text-muted-foreground">Le numéro de Sécurité sociale et vos identifiants GUSO ne sont jamais demandés.</p>
    </div>
  );
};
