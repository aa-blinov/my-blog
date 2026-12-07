import { SITE } from '../config';

const abs = (path: string) => new URL(path, SITE.url).href;

const author = {
  '@type': 'Person',
  name: SITE.author,
  url: abs('/about-me/'),
  sameAs: [SITE.github, SITE.telegram, SITE.linkedin],
};

const decode = (s: string) =>
  s.replace(/&quot;/g, '"').replace(/&#39;|&#x27;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');

// Источники статьи из чипов [N]: машинам они нужны так же, как читателю, поэтому отдаём их в разметке
function citations(html: string) {
  const seen = new Set<string>();
  const out: { '@type': string; url: string; name?: string }[] = [];
  for (const m of html.matchAll(/<a class="ref" href="([^"]+)"(?: data-tip="([^"]*)")?/g)) {
    const url = decode(m[1]);
    if (seen.has(url) || !/^https?:\/\//.test(url)) continue;
    seen.add(url);
    out.push({ '@type': 'CreativeWork', url, ...(m[2] ? { name: decode(m[2]) } : {}) });
  }
  return out;
}

interface ArticleInput {
  title: string;
  description: string;
  date: Date;
  url: string;
  image: string;
  sections: { title: string; href: string }[];
  html: string;
  words: number;
}

export function articleJsonLd({ title, description, date, url, image, sections, html, words }: ArticleInput) {
  const iso = date.toISOString();
  const refs = citations(html);
  return [
    {
      '@context': 'https://schema.org',
      '@type': 'BlogPosting',
      headline: title,
      description,
      inLanguage: 'ru',
      datePublished: iso,
      dateModified: iso,
      url,
      mainEntityOfPage: { '@type': 'WebPage', '@id': url },
      image: [abs(image)],
      author,
      isAccessibleForFree: true,
      wordCount: words,
      ...(sections.length ? { articleSection: sections.at(-1)?.title } : {}),
      ...(refs.length ? { citation: refs } : {}),
    },
    {
      '@context': 'https://schema.org',
      '@type': 'BreadcrumbList',
      itemListElement: [
        { title: 'Главная', href: '/' },
        { title: 'Блог', href: '/blog/' },
        ...sections,
        { title, href: new URL(url).pathname },
      ].map((item, i) => ({ '@type': 'ListItem', position: i + 1, name: item.title, item: abs(item.href) })),
    },
  ];
}

export function homeJsonLd() {
  return [
    {
      '@context': 'https://schema.org',
      '@type': 'WebSite',
      name: SITE.title,
      url: SITE.url,
      description: SITE.description,
      inLanguage: 'ru',
      author,
    },
    { '@context': 'https://schema.org', ...author },
  ];
}
