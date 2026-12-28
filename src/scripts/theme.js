import { chartHtml } from '../utils/chart';


(() => {
  const root = document.documentElement;

  const enhanceCodeBlocks = () => {
    const preBlocks = document.querySelectorAll("pre");

    preBlocks.forEach((pre) => {
      // 1. Avoid duplicate buttons and skip mermaid blocks
      if (pre.dataset.hasCopyButton === "true") return;
      if (pre.getAttribute("data-language") === "mermaid") return;

      // 2. Create a stable container for the button
      // We wrap EVERY pre in a dedicated container to ensure consistent positioning
      const container = document.createElement("div");
      container.className = "code-block-container";

      // Insert container before pre, then move pre into container
      pre.parentNode.insertBefore(container, pre);
      container.appendChild(pre);

      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "code-copy-btn";
      copyBtn.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" d="M15.75 17.25v3.375c0 .621-.504 1.125-1.125 1.125h-9.75a1.125 1.125 0 0 1-1.125-1.125V7.875c0-.621.504-1.125 1.125-1.125H6.75a9.06 9.06 0 0 1 1.5.124m7.5 10.376h3.375c.621 0 1.125-.504 1.125-1.125V11.25c0-4.46-3.243-8.161-7.5-8.876a9.06 9.06 0 0 0-1.5-.124H9.375c-.621 0-1.125.504-1.125 1.125v3.5m7.5 10.375H9.375a1.125 1.125 0 0 1-1.125-1.125v-9.25m12 6.625v-1.875a3.375 3.375 0 0 0-3.375-3.375h-1.5a1.125 1.125 0 0 1-1.125-1.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H9.75" /></svg>`;
      copyBtn.setAttribute("aria-label", "Скопировать код");
      copyBtn.title = "Скопировать код";

      copyBtn.addEventListener("click", async () => {
        const codeText = pre.innerText.trimEnd();
        try {
          await navigator.clipboard.writeText(codeText);
          copyBtn.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" d="m4.5 12.75 6 6 9-13.5" /></svg>`;
          copyBtn.classList.add("copied");

          window.setTimeout(() => {
            copyBtn.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" d="M15.75 17.25v3.375c0 .621-.504 1.125-1.125 1.125h-9.75a1.125 1.125 0 0 1-1.125-1.125V7.875c0-.621.504-1.125 1.125-1.125H6.75a9.06 9.06 0 0 1 1.5.124m7.5 10.376h3.375c.621 0 1.125-.504 1.125-1.125V11.25c0-4.46-3.243-8.161-7.5-8.876a9.06 9.06 0 0 0-1.5-.124H9.375c-.621 0-1.125.504-1.125 1.125v3.5m7.5 10.375H9.375a1.125 1.125 0 0 1-1.125-1.125v-9.25m12 6.625v-1.875a3.375 3.375 0 0 0-3.375-3.375h-1.5a1.125 1.125 0 0 1-1.125-1.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H9.75" /></svg>`;
            copyBtn.classList.remove("copied");
          }, 2000);
        } catch (_) {
          // keep as is or can add an error icon
        }
      });

      container.appendChild(copyBtn);
      pre.dataset.hasCopyButton = "true";
    });
  };

  // === Тема: светлая («Тёплая бумага») и мягкая тёмная («Тёплый вечер») ===
  const themeButtons = Array.from(document.querySelectorAll("[data-set-theme]"));
  const metaTheme = document.getElementById("meta-theme-color");

  const applyThemeUi = (theme) => {
    const normalized = theme === "dark" ? "dark" : "light";
    const isDark = normalized === "dark";
    root.dataset.theme = normalized;
    if (metaTheme) metaTheme.setAttribute("content", isDark ? "#1a1917" : "#fcfbfa");
    themeButtons.forEach((btn) => {
      btn.setAttribute("aria-pressed", String(btn.dataset.setTheme === normalized));
    });
  };

  const savedTheme = localStorage.getItem("theme-v2");
  const mediaDark = window.matchMedia("(prefers-color-scheme: dark)");
  applyThemeUi(savedTheme === "light" || savedTheme === "dark" ? savedTheme : (mediaDark.matches ? "dark" : "light"));

  themeButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const next = btn.dataset.setTheme;
      if (next !== "light" && next !== "dark") return;
      localStorage.setItem("theme-v2", next);
      applyThemeUi(next);
    });
  });

  mediaDark.addEventListener("change", (event) => {
    if (!localStorage.getItem("theme-v2")) applyThemeUi(event.matches ? "dark" : "light");
  });

  // === Font Size Logic ===
  const fontIncreaseBtn = document.getElementById("font-increase");
  const fontDecreaseBtn = document.getElementById("font-decrease");
  const fontSizes = ["xs", "sm", "md", "lg", "xl"];

  // Default to 'md' if nothing is stored
  const storedFont = localStorage.getItem("font-size-v2");
  const initialFont = fontSizes.includes(storedFont) ? storedFont : "md";

  const applyFontUi = (size) => {
    root.dataset.font = size;
    const index = fontSizes.indexOf(size);

    // На границе шкалы кнопка выключена по-настоящему: и видно, и скринридер скажет.
    // Если фокус был на ней, переводим на соседнюю, иначе он падал на body
    const atMin = index === 0;
    const atMax = index === fontSizes.length - 1;
    if (atMin && document.activeElement === fontDecreaseBtn) fontIncreaseBtn?.focus();
    if (atMax && document.activeElement === fontIncreaseBtn) fontDecreaseBtn?.focus();
    if (fontDecreaseBtn) fontDecreaseBtn.disabled = atMin;
    if (fontIncreaseBtn) fontIncreaseBtn.disabled = atMax;
  };

  applyFontUi(initialFont);

  const fontStatus = document.getElementById("font-status");
  const announceFont = (size) => {
    if (fontStatus) fontStatus.textContent = `Размер шрифта ${fontSizes.indexOf(size) + 1} из ${fontSizes.length}`;
  };

  if (fontIncreaseBtn) {
    fontIncreaseBtn.addEventListener("click", () => {
      const currentSize = root.dataset.font || "md";
      const currentIndex = fontSizes.indexOf(currentSize);
      if (currentIndex < fontSizes.length - 1) {
        const nextSize = fontSizes[currentIndex + 1];
        localStorage.setItem("font-size-v2", nextSize);
        applyFontUi(nextSize);
        announceFont(nextSize);
      }
    });
  }

  if (fontDecreaseBtn) {
    fontDecreaseBtn.addEventListener("click", () => {
      const currentSize = root.dataset.font || "md";
      const currentIndex = fontSizes.indexOf(currentSize);
      if (currentIndex > 0) {
        const nextSize = fontSizes[currentIndex - 1];
        localStorage.setItem("font-size-v2", nextSize);
        applyFontUi(nextSize);
        announceFont(nextSize);
      }
    });
  }

  // === Code Blocks Logic ===
  // Графики статей подменяем до кнопок копирования: у картинки кнопки кода быть не должно
  document.querySelectorAll('pre[data-language="plaintext"]').forEach((el) => {
    const html = chartHtml(el.textContent || '');
    if (html) el.replaceWith(document.createRange().createContextualFragment(html));
  });

  enhanceCodeBlocks();

  // === Pre-rendered Mermaid Logic (zero runtime Mermaid bundle) ===
  const getPreRenderedMermaid = () => {
    const el = document.getElementById("mermaid-prerendered");
    if (!el) return null;
    try {
      const parsed = JSON.parse(el.textContent || "[]");
      return Array.isArray(parsed) && parsed.length ? parsed : null;
    } catch (_) {
      return null;
    }
  };

  let preRenderedMermaid = null;
  let renderedMermaidTheme = null;

  const swapMermaidTheme = (theme) => {
    if (!preRenderedMermaid) return;
    const normalized = theme === "dark" ? "dark" : "light";
    if (renderedMermaidTheme === normalized) return;
    const nodes = document.querySelectorAll(".mermaid[data-mermaid-index]");
    if (!nodes.length) return;
    nodes.forEach((node) => {
      const idx = Number(node.dataset.mermaidIndex);
      const svg = preRenderedMermaid[idx]?.[normalized];
      if (svg) node.innerHTML = svg;
    });
    renderedMermaidTheme = normalized;
  };

  themeButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const next = btn.dataset.setTheme;
      if (next === "light" || next === "dark") swapMermaidTheme(next);
    });
  });

  mediaDark.addEventListener("change", (event) => {
    if (!localStorage.getItem("theme-v2")) swapMermaidTheme(event.matches ? "dark" : "light");
  });

  const renderMermaid = () => {
    const mermaidPres = document.querySelectorAll('pre[data-language="mermaid"], .language-mermaid');
    if (mermaidPres.length === 0) return;
    preRenderedMermaid = getPreRenderedMermaid();
    if (!preRenderedMermaid) return;

    const currentTheme = root.dataset.theme === "dark" ? "dark" : "light";
    mermaidPres.forEach((el, index) => {
      const pre = el.tagName === "PRE" ? el : el.closest("pre");
      if (!pre || pre.dataset.mermaidProcessed) return;
      const svg = preRenderedMermaid[index]?.[currentTheme];
      if (!svg) return;
      pre.dataset.mermaidProcessed = "true";

      const existingContainer = pre.closest(".code-block-container");
      const nodeToWrap = existingContainer || pre;

      const toggleWrapper = document.createElement("div");
      toggleWrapper.className = "mermaid-toggle-wrapper";
      nodeToWrap.parentNode.insertBefore(toggleWrapper, nodeToWrap);

      const diagramWrapper = document.createElement("div");
      diagramWrapper.className = "mermaid-wrapper highlight";

      const diagramBar = document.createElement("div");
      diagramBar.className = "mermaid-bar";

      const diagramToggleBtn = document.createElement("button");
      diagramToggleBtn.type = "button";
      diagramToggleBtn.className = "mermaid-bar-btn";
      diagramToggleBtn.textContent = "Код";
      diagramToggleBtn.setAttribute("aria-label", "Показать исходник диаграммы");
      diagramToggleBtn.title = "Показать исходник диаграммы";

      diagramBar.appendChild(diagramToggleBtn);
      diagramWrapper.appendChild(diagramBar);

      const diagramScroll = document.createElement("div");
      diagramScroll.className = "mermaid-scroll";

      const div = document.createElement("div");
      div.className = "mermaid";
      div.dataset.mermaidIndex = String(index);
      div.id = `mermaid-${index}`;
      div.innerHTML = svg;
      diagramScroll.appendChild(div);
      diagramWrapper.appendChild(diagramScroll);

      const codeWrapper = document.createElement("div");
      codeWrapper.className = "mermaid-code-wrapper";
      codeWrapper.style.display = "none";

      const codeBar = document.createElement("div");
      codeBar.className = "mermaid-bar";

      const toggleBtn = document.createElement("button");
      toggleBtn.type = "button";
      toggleBtn.className = "mermaid-bar-btn";
      toggleBtn.textContent = "Диаграмма";
      toggleBtn.setAttribute("aria-label", "Показать диаграмму");
      toggleBtn.title = "Показать диаграмму";

      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "mermaid-bar-btn";
      copyBtn.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" d="M15.75 17.25v3.375c0 .621-.504 1.125-1.125 1.125h-9.75a1.125 1.125 0 0 1-1.125-1.125V7.875c0-.621.504-1.125 1.125-1.125H6.75a9.06 9.06 0 0 1 1.5.124m7.5 10.376h3.375c.621 0 1.125-.504 1.125-1.125V11.25c0-4.46-3.243-8.161-7.5-8.876a9.06 9.06 0 0 0-1.5-.124H9.375c-.621 0-1.125.504-1.125 1.125v3.5m7.5 10.375H9.375a1.125 1.125 0 0 1-1.125-1.125v-9.25m12 6.625v-1.875a3.375 3.375 0 0 0-3.375-3.375h-1.5a1.125 1.125 0 0 1-1.125-1.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H9.75" /></svg>`;
      copyBtn.setAttribute("aria-label", "Скопировать код");
      copyBtn.title = "Скопировать";

      copyBtn.addEventListener("click", async () => {
        const codeText = pre.innerText.trimEnd();
        try {
          await navigator.clipboard.writeText(codeText);
          copyBtn.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" d="m4.5 12.75 6 6 9-13.5" /></svg>`;
          copyBtn.classList.add("copied");
          window.setTimeout(() => {
            copyBtn.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" d="M15.75 17.25v3.375c0 .621-.504 1.125-1.125 1.125h-9.75a1.125 1.125 0 0 1-1.125-1.125V7.875c0-.621.504-1.125 1.125-1.125H6.75a9.06 9.06 0 0 1 1.5.124m7.5 10.376h3.375c.621 0 1.125-.504 1.125-1.125V11.25c0-4.46-3.243-8.161-7.5-8.876a9.06 9.06 0 0 0-1.5-.124H9.375c-.621 0-1.125.504-1.125 1.125v3.5m7.5 10.375H9.375a1.125 1.125 0 0 1-1.125-1.125v-9.25m12 6.625v-1.875a3.375 3.375 0 0 0-3.375-3.375h-1.5a1.125 1.125 0 0 1-1.125-1.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H9.75" /></svg>`;
            copyBtn.classList.remove("copied");
          }, 2000);
        } catch (_) {}
      });

      codeBar.appendChild(toggleBtn);
      codeBar.appendChild(copyBtn);
      codeWrapper.appendChild(codeBar);
      codeWrapper.appendChild(nodeToWrap);

      toggleWrapper.appendChild(diagramWrapper);
      toggleWrapper.appendChild(codeWrapper);

      diagramToggleBtn.addEventListener("click", () => {
        diagramWrapper.style.display = "none";
        codeWrapper.style.display = "block";
      });

      toggleBtn.addEventListener("click", () => {
        codeWrapper.style.display = "none";
        diagramWrapper.style.display = "block";
      });
    });

    renderedMermaidTheme = currentTheme;
  };

  renderMermaid();
})();
