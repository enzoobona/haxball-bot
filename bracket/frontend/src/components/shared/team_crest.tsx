import { useState } from 'react';

import { getBaseApiUrl } from '@services/adapter';

import classes from './team_crest.module.css';

interface TeamCrestProps {
  name: string;
  logoPath?: string | null;
  emoji?: string | null;
  size?: number;
}

export function teamLogoUrl(logoPath?: string | null) {
  return logoPath ? `${getBaseApiUrl()}/static/team-logos/${logoPath}` : null;
}

// Escudo del equipo. Sin imagen (o si no carga) muestra el emoji o las iniciales.
// Es decorativo: el nombre del equipo va siempre al lado.
export function TeamCrest({ name, logoPath, emoji, size = 32 }: TeamCrestProps) {
  const [failed, setFailed] = useState<string | null>(null);
  const url = teamLogoUrl(logoPath);
  const style = { width: size, height: size, fontSize: size * 0.5 };

  if (url != null && failed !== url) {
    return (
      <img
        className={classes.image}
        style={style}
        src={url}
        alt=""
        loading="lazy"
        onError={() => setFailed(url)}
      />
    );
  }

  return (
    <span className={classes.fallback} style={style} aria-hidden>
      {emoji || name.slice(0, 2).toUpperCase()}
    </span>
  );
}
