import { useState } from 'react';

import { getBaseApiUrl } from '@services/adapter';

import classes from './team_crest.module.css';

interface TeamCrestProps {
  name: string;
  logoPath?: string | null;
  emoji?: string | null;
  size?: number;
  folder?: string;
}

export function teamLogoUrl(logoPath?: string | null, folder = 'team-logos') {
  return logoPath ? `${getBaseApiUrl()}/static/${folder}/${logoPath}` : null;
}

// Escudo del equipo. Sin imagen (o si no carga) muestra el emoji o las iniciales.
// Es decorativo: el nombre del equipo va siempre al lado.
export function TeamCrest({ name, logoPath, emoji, size = 32, folder }: TeamCrestProps) {
  const [failed, setFailed] = useState<string | null>(null);
  const url = teamLogoUrl(logoPath, folder);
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
