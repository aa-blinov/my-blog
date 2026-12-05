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

// Открытие стартует сразу, налив через 1,3 с: так в сцене банка успевает наклониться
export async function playCanSound(openUrl: string, pourUrl: string): Promise<void> {
  const ac = new AudioContext();
  preloadCanSound(openUrl, pourUrl);
  const [open, pour] = await Promise.all(
    [openUrl, pourUrl].map(async (url) => ac.decodeAudioData((await bytes.get(url)!).slice(0))),
  );
  if (ac.state !== 'running') await ac.resume();
  const t = ac.currentTime;
  for (const [buffer, at] of [[open, 0], [pour, 1.3]] as const) {
    const src = ac.createBufferSource();
    src.buffer = buffer;
    src.connect(ac.destination);
    src.start(t + at);
  }
}
