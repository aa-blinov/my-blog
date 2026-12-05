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

  const go = () => {
    const t = ac.currentTime;

    // Язычок: щелчок и шипение газа
    const click = ac.createOscillator();
    const clickGain = ac.createGain();
    click.type = 'triangle';
    click.frequency.setValueAtTime(1900, t);
    click.frequency.exponentialRampToValueAtTime(380, t + 0.05);
    clickGain.gain.setValueAtTime(0.7, t);
    clickGain.gain.exponentialRampToValueAtTime(0.001, t + 0.07);
    click.connect(clickGain).connect(out);
    click.start(t);
    click.stop(t + 0.08);

    const hiss = ac.createBiquadFilter();
    const hissGain = ac.createGain();
    hiss.type = 'highpass';
    hiss.frequency.value = 5000;
    hissGain.gain.setValueAtTime(0.0001, t + 0.03);
    hissGain.gain.linearRampToValueAtTime(0.5, t + 0.07);
    hissGain.gain.exponentialRampToValueAtTime(0.001, t + 0.6);
    chain(noise(0.7), hiss, hissGain).start(t + 0.03);

    // Струя: шум, тон которого растёт по мере наполнения стакана
    const pour = ac.createBiquadFilter();
    const pourGain = ac.createGain();
    pour.type = 'bandpass';
    pour.Q.value = 1;
    pour.frequency.setValueAtTime(500, t + 0.3);
    pour.frequency.exponentialRampToValueAtTime(1900, t + 0.88);
    pourGain.gain.setValueAtTime(0.0001, t + 0.28);
    pourGain.gain.linearRampToValueAtTime(0.8, t + 0.36);
    pourGain.gain.setValueAtTime(0.8, t + 0.78);
    pourGain.gain.exponentialRampToValueAtTime(0.001, t + 0.92);
    const wobble = ac.createOscillator();
    const wobbleDepth = ac.createGain();
    wobble.frequency.value = 13;
    wobbleDepth.gain.value = 0.2;
    wobble.connect(wobbleDepth).connect(pourGain.gain);
    wobble.start(t + 0.28);
    wobble.stop(t + 0.95);
    chain(noise(0.7), pour, pourGain).start(t + 0.28);
  };

  if (ac.state === 'running') go();
  else void ac.resume().then(go);
}
