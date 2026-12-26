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
  const themeToggle = document.getElementById("theme-toggle");
  const metaTheme = document.getElementById("meta-theme-color");

  const applyThemeUi = (theme) => {
    const isDark = theme === "dark";
    root.dataset.theme = isDark ? "dark" : "light";
    if (metaTheme) metaTheme.setAttribute("content", isDark ? "#1a1917" : "#fcfbfa");
    if (themeToggle) {
      const label = isDark ? "Включить светлую тему" : "Включить тёмную тему";
      themeToggle.setAttribute("aria-pressed", String(isDark));
      themeToggle.setAttribute("aria-label", label);
      themeToggle.title = label;
    }
  };

  const savedTheme = localStorage.getItem("theme-v2");
  const mediaDark = window.matchMedia("(prefers-color-scheme: dark)");
  applyThemeUi(savedTheme === "light" || savedTheme === "dark" ? savedTheme : (mediaDark.matches ? "dark" : "light"));

  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      const next = root.dataset.theme === "dark" ? "light" : "dark";
      localStorage.setItem("theme-v2", next);
      applyThemeUi(next);
    });
  }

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

  // === Mermaid Logic ===
  const renderMermaid = async () => {
    const mermaidPres = document.querySelectorAll('pre[data-language="mermaid"], .language-mermaid');
    if (mermaidPres.length === 0) return;

    try {
      const { default: mermaid } = await import("mermaid");

      // Цвета окна редактора всегда тёмные: берём акцент текущей темы с тёплым резервом
      const accent = getComputedStyle(document.documentElement).getPropertyValue("--app-primary").trim() || "#e09f5a";
      const ink = "#e1e4e8", muted = "#7b8495", box = "#2f363d", bg = "#24292e";
      const axis = { LabelColor: ink, TitleColor: ink, TickColor: muted, LineColor: muted };
      mermaid.initialize({
        startOnLoad: false,
        theme: "base",
        themeVariables: {
          darkMode: true,
          background: bg,
          primaryColor: box,
          primaryTextColor: ink,
          primaryBorderColor: accent,
          secondaryColor: box,
          tertiaryColor: box,
          lineColor: muted,
          textColor: ink,
          titleColor: "#f0f1f3",
          edgeLabelBackground: bg,
          clusterBkg: bg,
          clusterBorder: muted,
          actorBkg: box,
          actorBorder: accent,
          actorTextColor: ink,
          actorLineColor: muted,
          signalColor: ink,
          signalTextColor: ink,
          xyChart: {
            backgroundColor: bg,
            titleColor: "#f0f1f3",
            plotColorPalette: accent,
            ...Object.fromEntries(Object.entries(axis).flatMap(([k, v]) => [["xAxis" + k, v], ["yAxis" + k, v]])),
          },
        },
        fontFamily: "var(--font-family)",
        flowchart: {
          useMaxWidth: true,
          htmlLabels: true,
          // Mermaid 12 раскладывает флоучарты через elk — 1,4 МБ отдельным чанком.
          // Dagre легче на порядок и именно им диаграммы рисовались, когда их писали
          layout: "dagre",
        }
      });

      mermaidPres.forEach((el, index) => {
        const pre = el.tagName === "PRE" ? el : el.closest("pre");
        if (!pre) return;

        if (pre.dataset.mermaidProcessed) return;
        pre.dataset.mermaidProcessed = "true";

        const existingContainer = pre.closest(".code-block-container");
        const nodeToWrap = existingContainer || pre;

        const toggleWrapper = document.createElement("div");
        toggleWrapper.className = "mermaid-toggle-wrapper";

        nodeToWrap.parentNode.insertBefore(toggleWrapper, nodeToWrap);

        const diagramWrapper = document.createElement("div");
        diagramWrapper.className = "mermaid-wrapper highlight";
        diagramWrapper.style.display = "flex";
        diagramWrapper.style.justifyContent = "center";
        diagramWrapper.style.alignItems = "center";
        diagramWrapper.style.margin = "2rem 0";
        diagramWrapper.style.overflowX = "auto";
        diagramWrapper.style.cursor = "pointer";
        // Force dark background to match Astro Shiki dark theme
        diagramWrapper.style.backgroundColor = "var(--app-editor-bg)";
        diagramWrapper.style.padding = "1rem";
        diagramWrapper.style.borderRadius = "var(--app-radius-sm)";
        diagramWrapper.title = "Нажмите, чтобы увидеть код исходника";

        // Add code button on Mermaid wrapper
        const diagramToggleBtn = document.createElement("button");
        diagramToggleBtn.type = "button";
        diagramToggleBtn.className = "code-copy-btn";
        diagramToggleBtn.textContent = "Код";
        diagramToggleBtn.setAttribute("aria-label", "Показать исходник диаграммы");
        diagramToggleBtn.title = "Показать исходник диаграммы";
        diagramToggleBtn.style.right = "0.5rem"; // Use same offset as usual since there is no copy button here

        diagramWrapper.appendChild(diagramToggleBtn);

        const div = document.createElement("div");
        div.className = "mermaid";
        div.textContent = el.textContent;
        div.id = `mermaid-${index}`;
        diagramWrapper.appendChild(div);

        const codeWrapper = document.createElement("div");
        codeWrapper.className = "code-block-container mermaid-code-wrapper"; // reuse styles
        codeWrapper.style.display = "none";

        codeWrapper.appendChild(nodeToWrap);

        // Add the toggle back button
        const toggleBtn = document.createElement("button");
        toggleBtn.type = "button";
        toggleBtn.className = "code-copy-btn";
        toggleBtn.textContent = "Диаграмма";
        toggleBtn.setAttribute("aria-label", "Показать диаграмму");
        toggleBtn.title = "Показать диаграмму";
        toggleBtn.style.right = "3.5rem"; // Offset from copy button

        // Add a copy button since we skipped it in enhanceCodeBlocks
        const copyBtn = document.createElement("button");
        copyBtn.type = "button";
        copyBtn.className = "code-copy-btn";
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

        codeWrapper.appendChild(toggleBtn);
        codeWrapper.appendChild(copyBtn);

        toggleWrapper.appendChild(diagramWrapper);
        toggleWrapper.appendChild(codeWrapper);

        diagramWrapper.addEventListener("click", () => {
          diagramWrapper.style.display = "none";
          codeWrapper.style.display = "block";
        });

        toggleBtn.addEventListener("click", () => {
          codeWrapper.style.display = "none";
          diagramWrapper.style.display = "flex";
        });
      });

      await mermaid.run({ querySelector: ".mermaid" });
    } catch (err) {
      console.error("Failed to render Mermaid diagrams", err);
    }
  };

  renderMermaid();
})();
