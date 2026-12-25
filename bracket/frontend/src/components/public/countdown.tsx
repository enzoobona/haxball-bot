import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import classes from './countdown.module.css';

export default function Countdown({ until }: { until: string }) {
  const { t } = useTranslation();
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);

  const left = Math.max(0, Math.floor((new Date(until).getTime() - now) / 1000));
  if (left === 0) return <p className={classes.started}>{t('ui_countdown_started')}</p>;

  const parts = [
    { value: Math.floor(left / 86400), label: t('ui_countdown_days') },
    { value: Math.floor(left / 3600) % 24, label: t('ui_countdown_hours') },
    { value: Math.floor(left / 60) % 60, label: t('ui_countdown_minutes') },
    { value: left % 60, label: t('ui_countdown_seconds') },
  ];

  return (
    <div className={classes.countdown} role="timer" aria-label={t('ui_countdown_label')}>
      {parts.map((part) => (
        <div key={part.label} className={classes.part}>
          <span className={classes.value}>{String(part.value).padStart(2, '0')}</span>
          <span className={classes.label}>{part.label}</span>
        </div>
      ))}
    </div>
  );
}
