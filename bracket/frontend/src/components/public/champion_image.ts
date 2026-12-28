// Imagen cuadrada del campeón para compartir en Discord y redes. Se dibuja en el navegador.
export interface ChampionImage {
  tournament: string;
  title: string;
  champion: string;
  crestUrl: string | null;
  emoji?: string | null;
  lines: string[];
  site: string;
  fontFamily: string;
}

const SIZE = 1080;

function loadImage(url: string): Promise<HTMLImageElement | null> {
  return new Promise((resolve) => {
    const image = new Image();
    // Sin esto el canvas queda "contaminado" y no se puede exportar.
    image.crossOrigin = 'anonymous';
    image.onload = () => resolve(image);
    image.onerror = () => resolve(null);
    // Evita reusar una copia en caché pedida sin CORS por un <img> de la página.
    image.src = `${url}${url.includes('?') ? '&' : '?'}share=1`;
  });
}

export async function downloadChampionImage(data: ChampionImage) {
  const canvas = document.createElement('canvas');
  canvas.width = SIZE;
  canvas.height = SIZE;
  const context = canvas.getContext('2d');
  if (context == null) return;

  await document.fonts.load(`700 80px ${data.fontFamily}`);

  const background = context.createLinearGradient(0, 0, 0, SIZE);
  background.addColorStop(0, '#8f0e1a');
  background.addColorStop(1, '#1c0508');
  context.fillStyle = background;
  context.fillRect(0, 0, SIZE, SIZE);
  context.strokeStyle = '#f5c542';
  context.lineWidth = 12;
  context.strokeRect(36, 36, SIZE - 72, SIZE - 72);

  context.textAlign = 'center';
  context.textBaseline = 'middle';

  // Achica la letra hasta que el texto entre en una línea.
  const write = (text: string, y: number, size: number, color: string) => {
    let current = size;
    do {
      context.font = `700 ${current}px ${data.fontFamily}, sans-serif`;
      current -= 2;
    } while (context.measureText(text).width > SIZE - 160 && current > 24);
    context.fillStyle = color;
    context.fillText(text, SIZE / 2, y);
  };

  write(data.tournament, 130, 52, '#ffffff');

  const crest = data.crestUrl == null ? null : await loadImage(data.crestUrl);
  if (crest != null) {
    const box = 400;
    const scale = Math.min(box / crest.width, box / crest.height);
    const width = crest.width * scale;
    const height = crest.height * scale;
    context.drawImage(crest, (SIZE - width) / 2, 410 - height / 2, width, height);
  } else {
    write(data.emoji || '🏆', 410, 260, '#ffffff');
  }

  write(data.title, 690, 64, '#f5c542');
  write(data.champion, 790, 110, '#ffffff');
  data.lines.forEach((line, index) => write(line, 888 + index * 52, 36, '#f3d9dc'));
  write(data.site, 1008, 28, '#d9a6ac');

  const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, 'image/png'));
  if (blob == null) return;

  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = 'campeon.png';
  link.click();
  URL.revokeObjectURL(link.href);
}
