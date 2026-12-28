// Всплывашка источника над чипом [n]: описание из data-tip и сайт.
// Та же всплывашка показывает английские названия банок над кружками настроек.
// Мышь: по наведению. Клавиатура: по фокусу. Тач: первый тап показывает, второй по тому же чипу открывает источник
(() => {
  // Без раннего выхода: в подборщике чипы появляются после отметок, а слушатели на document почти ничего не стоят
  const tip = document.createElement("div");
  tip.className = "ref-tip";
  tip.id = "ref-tip";
  tip.setAttribute("role", "tooltip");
  tip.hidden = true;
  document.body.append(tip);

  const GAP = 6;
  const EDGE = 16;
  const canHover = window.matchMedia("(hover: hover)").matches;
  let current = null;
  let pointerFocus = false; // фокус от касания не в счёт, иначе первый тап сразу открывал бы ссылку

  const place = () => {
    if (tip.classList.contains("ref-tip--interactive")) {
      tip.style.left = "";
      tip.style.top = "";
      return;
    }
    // Под элементом, а если внизу не влезает, над ним; по горизонтали не вылезает за экран
    const r = current.getBoundingClientRect();
    const w = tip.offsetWidth;
    const h = tip.offsetHeight;
    const left = Math.min(Math.max(EDGE, r.left + r.width / 2 - w / 2), window.innerWidth - EDGE - w);
    const below = r.bottom + GAP + h <= window.innerHeight;
    // В полноэкранном режиме видно только полноэкранный элемент: всплывашка живёт в нём, координаты от его угла
    const host = tip.parentElement;
    const o = host && host !== document.body ? host.getBoundingClientRect() : { left: -window.scrollX, top: -window.scrollY };
    tip.style.left = `${left - o.left}px`;
    tip.style.top = `${(below ? r.bottom + GAP : r.top - GAP - h) - o.top}px`;
  };

  const show = (a) => {
    current = a;
    const holder = document.fullscreenElement ?? document.body;
    if (tip.parentElement !== holder) holder.append(tip);
    tip.textContent = a.dataset.tip;
    tip.classList.remove("ref-tip--interactive");
    // Хост показываем только у ссылки: у банки в подсказке нет ничего, кроме имени
    if (a instanceof HTMLAnchorElement) {
      const hostName = new URL(a.href).hostname.replace(/^www\./, "");
      if (canHover) {
        const host = document.createElement("span");
        host.className = "ref-tip-host";
        host.textContent = hostName;
        tip.append(host);
      } else {
        // На таче саму подсказку делаем нажимаемой: один тап по ней открывает источник
        tip.classList.add("ref-tip--interactive");
        const openLink = document.createElement("a");
        openLink.className = "ref-tip-open";
        openLink.href = a.href;
        openLink.target = "_blank";
        openLink.rel = "noopener noreferrer";
        openLink.textContent = `Открыть ${hostName} →`;
        tip.append(openLink);
      }
    }
    tip.hidden = false;
    place();
  };

  const hide = () => {
    if (!current) return;
    current = null;
    tip.classList.remove("ref-tip--interactive");
    tip.hidden = true;
  };

  const refOf = (e) => e.target.closest?.(".content a.ref[data-tip], .activity-month[data-tip]");
  if (canHover) {
    document.addEventListener("mouseover", (e) => { const a = refOf(e); if (a && a !== current) show(a); });
    document.addEventListener("mouseout", (e) => {
      if (refOf(e) && !e.relatedTarget?.closest?.(".content a.ref, .activity-month") && document.activeElement !== current) hide();
    });
  } else {
    // На таче фокус ставится уже после отпускания пальца, поэтому флаг снимаем на клике, а не по таймеру
    document.addEventListener("pointerdown", () => { pointerFocus = true; }, true);
    document.addEventListener("pointercancel", () => { pointerFocus = false; }, true);
    document.addEventListener("click", (e) => {
      pointerFocus = false;
      if (e.target.closest?.("#ref-tip")) {
        const openLink = tip.querySelector(".ref-tip-open");
        if (openLink) {
          if (!e.target.closest?.(".ref-tip-open")) openLink.click();
          hide();
        }
        return;
      }
      const a = refOf(e);
      if (!a) { hide(); return; }
      // Месяц гистограммы не открывает ничего: тап просто показывает число статей
      if (a.classList.contains("activity-month")) {
        if (a === current) hide(); else show(a);
        return;
      }
      if (a === current) return; // второй тап: обычный переход по ссылке
      e.preventDefault();
      show(a);
    });
  }
  document.addEventListener("focusin", (e) => { const a = refOf(e); if (a && !pointerFocus) show(a); });
  document.addEventListener("focusout", (e) => { if (refOf(e) && canHover) hide(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") hide(); });
  // Tab к чипу ниже экрана прокручивает страницу: чип в фокусе, всплывашка едет за ним, а не гаснет
  window.addEventListener("scroll", () => { if (!current) return; if (document.activeElement === current) place(); else hide(); }, { passive: true });
  window.addEventListener("resize", hide);
})();
