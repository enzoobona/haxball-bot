import { useEffect, useRef } from 'react';

import classes from './champion_celebration.module.css';

// Los colores del emblema.
const COLORS = ['#db1227', '#ee2b3d', '#e4c084', '#f8ecd5', '#ffffff'];
const COUNT = 220;
const DURATION_MS = 9000;

/** Papelitos cayendo, como en la tribuna. `endless` los repone sin parar (stream). */
export default function Papelitos({ endless }: { endless: boolean }) {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current;
    const context = canvas?.getContext('2d');
    if (!canvas || !context) return undefined;

    const resize = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
    };
    resize();
    window.addEventListener('resize', resize);

    const pieces = Array.from({ length: COUNT }, (_, i) => ({
      x: Math.random() * canvas.width,
      // Arrancan escalonados por encima de la pantalla.
      y: -Math.random() * canvas.height,
      speed: 90 + Math.random() * 170,
      sway: 20 + Math.random() * 60,
      phase: Math.random() * Math.PI * 2,
      spin: 2 + Math.random() * 6,
      width: 6 + Math.random() * 6,
      height: 12 + Math.random() * 12,
      color: COLORS[i % COLORS.length]!,
    }));

    const start = performance.now();
    let last = start;
    let frame = 0;
    const draw = (now: number) => {
      const elapsed = (now - last) / 1000;
      const age = now - start;
      last = now;
      context.clearRect(0, 0, canvas.width, canvas.height);
      let visible = 0;
      for (const piece of pieces) {
        piece.y += piece.speed * Math.min(elapsed, 0.05);
        if (piece.y > canvas.height + 20 && (endless || age < DURATION_MS)) piece.y = -20;
        if (piece.y <= canvas.height + 20) visible += 1;
        const time = age / 1000;
        context.save();
        context.translate(piece.x + Math.sin(time * 2 + piece.phase) * piece.sway, piece.y);
        context.rotate(Math.sin(time + piece.phase) * 1.2);
        // El ancho que se achica y agranda simula que el papel gira en el aire.
        context.scale(Math.cos(time * piece.spin + piece.phase), 1);
        context.fillStyle = piece.color;
        context.fillRect(-piece.width / 2, -piece.height / 2, piece.width, piece.height);
        context.restore();
      }
      if (visible > 0) frame = requestAnimationFrame(draw);
    };
    frame = requestAnimationFrame(draw);

    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener('resize', resize);
    };
  }, [endless]);

  return <canvas ref={ref} className={classes.papelitos} aria-hidden />;
}
