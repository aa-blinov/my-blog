import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const blog = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/blog' }),
  schema: z.object({
    title: z.string(),
    date: z.coerce.date(),
    draft: z.boolean().optional().default(false),
    summary: z.string().optional(),
    section: z.string().optional(),
    part: z.number().int().positive().optional(), // номер части внутри серии (папка с about-*.md)
    partGroup: z.string().trim().min(1).optional(), // заголовок группы соседних частей в оглавлении
    seriesKind: z.literal('course').optional(), // у вводного файла курса
    map: z.string().optional(), // интерактивная карта из src/data/maps/<имя>.ts под текстом статьи
    picker: z.string().optional(), // подборщик из src/data/pickers/<имя>.ts под текстом статьи
    tools: z.string().optional(), // набор инструментов из src/components/Tools.astro под текстом статьи
    questionnaire: z.string().optional(), // опросник из src/data/questionnaires/<имя>.ts
    questionnairePosition: z.enum(['start', 'end']).default('end'),
    group: z.string().trim().min(1).optional(), // заголовок группы на странице обычного раздела; адрес статьи от него не зависит
    myth: z.boolean().optional(), // разбор популярного мифа: статья остаётся в своей теме и попадает ещё на страницу «Мифы»
    courseQuiz: z.enum(['llm-business-beginner', 'llm-business-advanced', 'llm-business-expert']).optional(),
    quality_score: z.number().min(0).max(10).optional(),
    quality_read: z.number().min(0).max(10).optional(),
    quality_share: z.number().min(0).max(10).optional(),
    quality_status: z.enum(['pending', 'pass', 'fail', 'exception', 'diagnostic']).optional(),
    quality_checked_at: z.string().optional(),
  }),
});

const pages = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/pages' }),
  schema: z.object({
    title: z.string(),
    date: z.coerce.date(),
    draft: z.boolean().optional().default(false),
    summary: z.string().optional(),
  }),
});

const notes = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/notes' }),
  schema: z.object({
    date: z.coerce.date(),
    draft: z.boolean().optional().default(false),
  }),
});

export const collections = { blog, pages, notes };
