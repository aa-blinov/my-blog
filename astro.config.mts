import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import { SITE } from './src/config';

// Клиника и лечение выехали из «Психики» в «Психическое здоровье»: старые адреса остаются в закладках
const MOVED_TO_MENTAL_HEALTH = [
  'afraid-of-being-called-crazy',
  'antidepressants',
  'antidepressants/about-antidepressants',
  'antidepressants/cis-practice',
  'antidepressants/combinations',
  'antidepressants/how-long-and-stopping',
  'antidepressants/how-they-work',
  'antidepressants/if-it-helps-little',
  'antidepressants/map',
  'antidepressants/picker',
  'antidepressants/special-groups',
  'antidepressants/strength-and-price',
  'antidepressants/tools',
  'antidepressants/when-to-see-doctor',
  'antidepressants/why-this-one',
  'antidepressants/you-were-prescribed',
  'depression-questionnaire',
  'gad7-questionnaire',
  'grounding',
  'journaling-as-therapy',
  'kinds-of-depression',
  'looking-for-a-scary-diagnosis',
  'questionnaire-library',
  'self-diagnosis',
  'self-diagnosis/about-self-diagnosis',
  'self-diagnosis/adhd',
  'self-diagnosis/autism',
  'self-diagnosis/burnout',
  'self-diagnosis/dopamine',
  'self-diagnosis/gaslighting',
  'self-diagnosis/impostor',
  'self-diagnosis/introvert',
  'self-diagnosis/narcissist',
  'self-diagnosis/ocd',
  'self-diagnosis/panic-attack',
  'self-diagnosis/seasonal-depression',
  'self-diagnosis/trauma',
  'self-diagnosis/vsd',
  'serotonin-theory-and-ssri',
  'shelves-of-psychiatry',
  'stress-that-looks-like-illness',
  'therapy-plus-pills',
  'what-tells-them-apart',
  'when-small-signs-grow',
  'why-people-fear-therapy',
];

// Статьи о том, что среда делает с телом, ушли из «Тела человека» в свой подраздел
const MOVED_TO_ENVIRONMENT = [
  'airplane-human-body',
  'ocean-waves-human-body',
  'seawater-human-body',
  'banya-sauna-science',
  'seasons-human-body',
  'winter-to-summer-body',
  'static-shock-in-winter',
];

export default defineConfig({
  site: SITE.url,
  base: '/',
  output: 'static',
  // Предзагружаем только ссылки с data-astro-prefetch="viewport" («Читать дальше» внизу статьи),
  // чтобы не нагружать начальную загрузку страницы лишними запросами.
  prefetch: true,
  integrations: [
    sitemap({
      // Случайная статья ведёт редиректом, поиск закрыт от индексации: в карте сайтов им не место
      filter: (page) => !page.endsWith('/random/') && !page.endsWith('/search/'),
    }),
  ],
  vite: {
    build: {
      // Mermaid (и его elk с cytoscape) — ленивые чанки: браузер тянет их только на страницах
      // с диаграммами. Порог по умолчанию ругается на них, хотя в первом экране их нет.
      chunkSizeWarningLimit: 1500,
    },
  },
  // Серия про агента переехала в dev/agent/; старые адреса живут в чужих закладках
  redirects: {
    ...Object.fromEntries(
      ['loop', 'tools', 'context', 'personas', 'plan-mode', 'subagents', 'memory', 'daemon', 'evals'].map((n) => [
        `/blog/dev/agent-${n}/`,
        `/blog/dev/agent/${n}/`,
      ]),
    ),
    // Старый адрес карты антидепрессантов: теперь это интерактивная карта внутри серии
    '/blog/science/mind/antidepressants-map/': '/blog/science/mental-health/antidepressants/map/',
    // Старую ссылку на статью сохраняем после переноса в личные тексты
    '/blog/ideas/why-a-personal-project-stays-an-idea/': '/blog/life/why-a-personal-project-stays-an-idea/',
    // Lazy to Text давно работает на трёх системах и не только с Whisper: старый адрес ведёт на новый
    '/blog/projects/whisper-local-windows/': '/blog/projects/lazy-to-text/',
    // Две статьи о хроническом стрессе слились в одну: старый адрес ведёт на общую
    '/blog/science/human-body/stress-you-stop-noticing/': '/blog/science/human-body/why-you-cant-adapt-to-chronic-stress/',
    // Статья про мурлыканье переехала к другим текстам о животных
    '/blog/science/mind/why-cats-purr/': '/blog/science/animals/why-cats-purr/',
    // Научпоп про технику переехал из dev в науку
    '/blog/dev/why-qwerty/': '/blog/science/tech/why-qwerty/',
    '/blog/dev/where-the-at-sign-came-from/': '/blog/science/tech/where-the-at-sign-came-from/',
    ...Object.fromEntries(
      MOVED_TO_MENTAL_HEALTH.map((p) => [`/blog/science/mind/${p}/`, `/blog/science/mental-health/${p}/`]),
    ),
    ...Object.fromEntries(
      MOVED_TO_ENVIRONMENT.map((p) => [`/blog/science/human-body/${p}/`, `/blog/science/environment/${p}/`]),
    ),
    // Коты ушли к животным, дьюти-фри к психике: раздел «Путешествия» держался на одной статье
    '/blog/science/mind/why-we-love-cats/': '/blog/science/animals/why-we-love-cats/',
    '/blog/science/travel/duty-free-paradox/': '/blog/science/mind/duty-free-paradox/',
    // Статьи скрыты после массового аудита: старые ссылки ведут в свой раздел
    '/blog/ai/everyone-wants-a-kill-switch/': '/blog/ai/',
    '/blog/dev/view-counter/': '/blog/dev/',
    '/blog/science/human-body/joint-hypermobility/beyond-joints/': '/blog/science/human-body/joint-hypermobility/',
    '/blog/science/human-body/joint-hypermobility/children/': '/blog/science/human-body/joint-hypermobility/',
    '/blog/science/human-body/joint-hypermobility/digestion/': '/blog/science/human-body/joint-hypermobility/',
    '/blog/science/human-body/joint-hypermobility/health/': '/blog/science/human-body/joint-hypermobility/',
    '/blog/science/mental-health/looking-for-a-scary-diagnosis/': '/blog/science/mental-health/',
  },
});
