// Звуки записаны вживую (Wikimedia Commons, см. подпись на /random/), файлы лежат в
// public/sounds. Играет всё в обработчике клика, пока у страницы есть касание: так
// звук пускают и Safari, и Firefox. Если не пустили, сцена идёт молча
const bytes = new Map<string, Promise<ArrayBuffer>>();

// Байты тянем заранее, при наведении на ссылку: к клику они уже в памяти
export function preloadCanSound(...urls: string[]): void {
  for (const url of urls) {
    if (!bytes.has(url)) bytes.set(url, fetch(url).then((r) => r.arrayBuffer()));
  }
}

export interface CanSound {
  url: string;
  at: number; // секунд от клика
  gain: number;
}

// Открытие стартует сразу, шипение после пломбы, налив через 1,3 с: так банка успевает наклониться
export async function playCanSound(sounds: CanSound[]): Promise<void> {
  const ac = new AudioContext();
  sounds.forEach(({ url }) => preloadCanSound(url));
  const buffers = await Promise.all(sounds.map(async ({ url }) => ac.decodeAudioData((await bytes.get(url)!).slice(0))));
  if (ac.state !== 'running') await ac.resume();
  const t = ac.currentTime;
  sounds.forEach(({ at, gain }, i) => {
    const src = ac.createBufferSource();
    const level = ac.createGain();
    src.buffer = buffers[i];
    level.gain.value = gain;
    src.connect(level).connect(ac.destination);
    src.start(t + at);
  });
}
