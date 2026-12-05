// Звук синтезируется на лету, файлов нет. Играет в обработчике клика, пока у страницы
// есть касание: так его пускают и Safari, и Firefox. Если не пустили, сцена идёт молча
export function playCanSound(): void {
  const ac = new AudioContext();
  // Компрессор на выходе: сумма щелчка, шипения и струи не должна клиппить
  const out = ac.createDynamicsCompressor();
  out.connect(ac.destination);

  const noise = (sec: number) => {
    const buf = ac.createBuffer(1, ac.sampleRate * sec, ac.sampleRate);
    const data = buf.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    const src = ac.createBufferSource();
    src.buffer = buf;
    return src;
  };

  const chain = (src: AudioBufferSourceNode, filter: BiquadFilterNode, gain: GainNode) => {
    src.connect(filter).connect(gain).connect(out);
    return src;
  };

  // Пузырьки: редкие короткие звонкие щелчки, густые в начале и реже к концу
  const fizz = (sec: number, count: number) => {
    const buf = ac.createBuffer(1, ac.sampleRate * sec, ac.sampleRate);
    const data = buf.getChannelData(0);
    for (let n = 0; n < count; n++) {
      const at = Math.floor(Math.random() * Math.random() * data.length * 0.98);
      const freq = 2500 + Math.random() * 4500;
      const amp = 0.2 + Math.random() * 0.8;
      const len = Math.floor(ac.sampleRate * (0.002 + Math.random() * 0.005));
      for (let i = 0; i < len && at + i < data.length; i++) {
        data[at + i] += amp * Math.sin((2 * Math.PI * freq * i) / ac.sampleRate) * Math.exp((-6 * i) / len);
      }
    }
    const src = ac.createBufferSource();
    src.buffer = buf;
    return src;
  };

  const go = () => {
    const t = ac.currentTime;

    // 0,10 с: язычок поддевают. Сухой щелчок, потом металлический «тинь»
    const snap = ac.createOscillator();
    const snapGain = ac.createGain();
    snap.type = 'triangle';
    snap.frequency.setValueAtTime(2400, t + 0.1);
    snap.frequency.exponentialRampToValueAtTime(700, t + 0.15);
    snapGain.gain.setValueAtTime(0.5, t + 0.1);
    snapGain.gain.exponentialRampToValueAtTime(0.001, t + 0.17);
    snap.connect(snapGain).connect(out);
    snap.start(t + 0.1);
    snap.stop(t + 0.18);
    for (const [freq, level] of [[3150, 0.14], [5200, 0.07], [7300, 0.04]] as const) {
      const ring = ac.createOscillator();
      const ringGain = ac.createGain();
      ring.frequency.value = freq;
      ringGain.gain.setValueAtTime(level, t + 0.16);
      ringGain.gain.exponentialRampToValueAtTime(0.0005, t + 0.5);
      ring.connect(ringGain).connect(out);
      ring.start(t + 0.16);
      ring.stop(t + 0.52);
    }

    // 0,17 с: лопается пломба. Глухой «пшик», за ним долгое шипение газа
    const thump = ac.createBiquadFilter();
    const thumpGain = ac.createGain();
    thump.type = 'lowpass';
    thump.frequency.value = 500;
    thumpGain.gain.setValueAtTime(0.7, t + 0.17);
    thumpGain.gain.exponentialRampToValueAtTime(0.001, t + 0.3);
    chain(noise(0.4), thump, thumpGain).start(t + 0.17);

    const hiss = ac.createBiquadFilter();
    const hissTop = ac.createBiquadFilter();
    const hissGain = ac.createGain();
    hiss.type = 'highpass';
    hiss.frequency.value = 2200;
    hissTop.type = 'lowpass';
    hissTop.frequency.value = 9500;
    hissGain.gain.setValueAtTime(0.0001, t + 0.17);
    hissGain.gain.linearRampToValueAtTime(0.55, t + 0.24);
    hissGain.gain.exponentialRampToValueAtTime(0.18, t + 0.7);
    hissGain.gain.exponentialRampToValueAtTime(0.001, t + 1.5);
    const hissSrc = noise(1.4);
    hissSrc.connect(hiss).connect(hissTop).connect(hissGain).connect(out);
    hissSrc.start(t + 0.17);
    const hissFizz = ac.createGain();
    hissFizz.gain.setValueAtTime(0.5, t + 0.2);
    hissFizz.gain.exponentialRampToValueAtTime(0.001, t + 1.5);
    const bubbles = fizz(1.4, 260);
    bubbles.connect(hissFizz).connect(out);
    bubbles.start(t + 0.2);

    // 1,25-2,7 с: струя. Низкое булькание с тоном, растущим по мере наполнения,
    // плеск и пузырьки на поверхности
    const glug = ac.createBiquadFilter();
    const glugGain = ac.createGain();
    glug.type = 'bandpass';
    glug.Q.value = 5;
    glug.frequency.setValueAtTime(240, t + 1.25);
    glug.frequency.exponentialRampToValueAtTime(950, t + 2.6);
    glugGain.gain.setValueAtTime(0.0001, t + 1.2);
    glugGain.gain.linearRampToValueAtTime(0.9, t + 1.4);
    glugGain.gain.setValueAtTime(0.9, t + 2.4);
    glugGain.gain.exponentialRampToValueAtTime(0.001, t + 2.8);
    const gurgle = ac.createOscillator();
    const gurgleDepth = ac.createGain();
    gurgle.frequency.setValueAtTime(7, t + 1.25);
    gurgle.frequency.linearRampToValueAtTime(12, t + 2.6);
    gurgleDepth.gain.value = 0.45;
    gurgle.connect(gurgleDepth).connect(glugGain.gain);
    gurgle.start(t + 1.2);
    gurgle.stop(t + 2.85);
    chain(noise(1.7), glug, glugGain).start(t + 1.2);

    const splash = ac.createBiquadFilter();
    const splashGain = ac.createGain();
    splash.type = 'bandpass';
    splash.frequency.value = 1700;
    splash.Q.value = 0.7;
    splashGain.gain.setValueAtTime(0.0001, t + 1.2);
    splashGain.gain.linearRampToValueAtTime(0.28, t + 1.4);
    splashGain.gain.setValueAtTime(0.28, t + 2.4);
    splashGain.gain.exponentialRampToValueAtTime(0.001, t + 2.8);
    chain(noise(1.7), splash, splashGain).start(t + 1.2);

    const topFizz = ac.createGain();
    topFizz.gain.setValueAtTime(0.0001, t + 1.3);
    topFizz.gain.linearRampToValueAtTime(0.35, t + 1.8);
    topFizz.gain.setValueAtTime(0.35, t + 2.5);
    topFizz.gain.exponentialRampToValueAtTime(0.001, t + 3.2);
    const topBubbles = fizz(2, 420);
    topBubbles.connect(topFizz).connect(out);
    topBubbles.start(t + 1.3);
  };

  if (ac.state === 'running') go();
  else void ac.resume().then(go);
}
