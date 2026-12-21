import { Facebook, Instagram, Youtube } from 'lucide-react';
import { SOCIAL_LINKS } from '../config/launch';

const TikTok = (props) => (
  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" {...props}>
    <path d="M16.6 5.82A4.28 4.28 0 0 1 15.54 3h-3.09v12.4a2.59 2.59 0 0 1-2.59 2.5c-1.42 0-2.6-1.16-2.6-2.6 0-1.72 1.66-3.01 3.37-2.48V9.66c-3.45-.46-6.47 2.22-6.47 5.64 0 3.33 2.76 5.7 5.69 5.7 3.14 0 5.69-2.55 5.69-5.7V9.01a7.35 7.35 0 0 0 4.3 1.38V7.3s-1.88.09-3.24-1.48z" />
  </svg>
);
const ICONS = { instagram: Instagram, facebook: Facebook, tiktok: TikTok, youtube: Youtube };

const BRAND = { instagram: 'hover:bg-gradient-to-br hover:from-yellow-400 hover:via-pink-500 hover:to-purple-600', facebook: 'hover:bg-[#1877F2]', tiktok: 'hover:bg-black hover:shadow-[2px_2px_0_#25F4EE,-2px_-2px_0_#FE2C55]', youtube: 'hover:bg-[#FF0000]' };

export const JamSocialLinks = ({ className = '', large = false }) => (
  <div className={`flex items-center justify-center gap-3 ${className}`} data-testid={large ? "jam-social-links-large" : "jam-social-links"}>
    {SOCIAL_LINKS.map(({ key, label, url }) => {
      const Icon = ICONS[key];
      return (
        <a key={key} href={url} target="_blank" rel="noopener noreferrer" aria-label={label} title={label}
          data-testid={`social-link-${key}`}
          className={large
            ? `w-16 h-16 rounded-2xl glassmorphism border border-white/15 flex items-center justify-center text-white hover:border-transparent hover:-translate-y-1 transition-[background-color,border-color,transform,box-shadow] ${BRAND[key]}`
            : 'w-11 h-11 rounded-full border border-white/15 flex items-center justify-center text-muted-foreground hover:text-white hover:border-primary hover:bg-primary/15 hover:-translate-y-0.5 transition-[color,background-color,border-color,transform]'}>
          <Icon className={large ? 'w-7 h-7' : 'w-5 h-5'} />
        </a>
      );
    })}
  </div>
);
