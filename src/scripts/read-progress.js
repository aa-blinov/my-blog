// Прогресс чтения: линия у верха экрана заполняется по мере скролла статьи.
// Без статьи элемента нет, и скрипт выходит сразу
const bar = document.querySelector('.read-progress');
if (bar) {
  const fill = bar.querySelector('.read-progress-fill');
  let frame = 0;
  let reached = 0;

  const update = () => {
    frame = 0;
    const doc = document.documentElement;
    const total = doc.scrollHeight - window.innerHeight;
    const ratio = total > 0 ? Math.min(1, Math.max(0, window.scrollY / total)) : 0;
    fill.style.transform = `scaleX(${ratio})`;
    // Счётчик глубины слушает это событие; корзина уходит один раз за загрузку
    if (total > 0) {
      for (const bucket of [25, 50, 75, 100]) {
        if (bucket > reached && ratio * 100 >= (bucket === 100 ? 98 : bucket)) {
          reached = bucket;
          window.dispatchEvent(new CustomEvent('read-depth', { detail: bucket }));
        }
      }
    }
  };

  const schedule = () => {
    if (!frame) frame = requestAnimationFrame(update);
  };

  window.addEventListener('scroll', schedule, { passive: true });
  window.addEventListener('resize', schedule, { passive: true });
  update();
}
