import { useEffect, useState } from 'react';
import { Rocket } from 'lucide-react';
import { LAUNCH_DATES } from '../config/launch';
import { JamSocialLinks } from './JamSocialLinks';
import { WaitlistForm } from './WaitlistForm';

const parts = (ms) => {
  const s = Math.max(0, Math.floor(ms / 1000));
  return [['j', Math.floor(s / 86400)], ['h', Math.floor((s % 86400) / 3600)], ['min', Math.floor((s % 3600) / 60)], ['s', s % 60]];
};

const Countdown = ({ item, now }) => (
  <div className="flex-1 min-w-[240px] rounded-2xl border border-white/10 bg-black/30 p-4" data-testid={`launch-countdown-${item.key}`}>
    <p className="text-xs uppercase tracking-wider text-primary font-semibold">{item.label}</p>
    <p className="text-sm text-muted-foreground mb-3">Ouverture le {item.dayLabel}</p>
    <div className="flex gap-2">
      {parts(new Date(item.date) - now).map(([u, v]) => (
        <div key={u} className="flex-1 text-center rounded-xl bg-white/5 py-2">
          <p className="font-heading text-2xl sm:text-3xl font-bold tabular-nums">{String(v).padStart(2, '0')}</p>
          <p className="text-[11px] text-muted-foreground">{u}</p>
        </div>
      ))}
    </div>
  </div>
);

export const LaunchCountdown = () => {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(t);
  }, []);
  const upcoming = LAUNCH_DATES.filter((d) => new Date(d.date) > now);
  if (!upcoming.length) return null;
  return (
    <div className="glassmorphism rounded-2xl p-5 space-y-4 animate-fade-up" data-testid="launch-countdown">
      <p className="flex items-center gap-2 font-heading font-semibold"><Rocket className="w-5 h-5 text-primary" />Ouverture officielle</p>
      <div className="flex flex-wrap gap-3">
        {upcoming.map((d) => <Countdown key={d.key} item={d} now={now} />)}
      </div>
      <WaitlistForm />
      <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-white/10">
        <p className="text-sm text-muted-foreground">Suivez-nous pour ne rien manquer :</p>
        <JamSocialLinks />
      </div>
    </div>
  );
};
