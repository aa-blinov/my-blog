---
title: "Три числа и никого"
summary: "Как устроен счётчик просмотров этого блога: что он хранит, что сознательно не знает, что он считает и как помещается в 64 строки на Cloudflare."
date: 2026-12-02T20:00:00Z
draft: false
---

В документе с правилами этого блога долго стояла строка: никакой аналитики, комментариев, форм и аккаунтов, у сайта нет серверной части, и он не обращается к третьим сторонам. 26 ноября она поменялась. Теперь там написано «никакой поведенческой аналитики», рядом появился счётчик просмотров, и одна третья сторона у сайта всё-таки есть: Cloudflare, на котором счётчик работает<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/commit/d304f5bf219f9b59977cd0b65f2d97c8a0ce418c" data-tip="Коммит «Add blog and article view counters», 26 ноября 2026, правка PRODUCT.md" aria-label="Источник 1: Коммит «Add blog and article view counters», 26 ноября 2026, правка PRODUCT.md">[1]</a></span>.

Задача у счётчика узкая: показать, читают ли блог, и при этом ничего не узнать о читателях. Отсюда и вся конструкция: он помнит числа и ничего, кроме чисел.

## Что лежит в базе

Блог живёт на GitHub Pages, это статические файлы, своего сервера у них нет. Поэтому счётчик стоит отдельно: маленький Cloudflare Worker, то есть функция, которая отвечает на запросы<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/workers/views/README.md" data-tip="Описание счётчика просмотров, workers/views/README.md" aria-label="Источник 2: Описание счётчика просмотров, workers/views/README.md">[2]</a></span>. Весь его код занимает 64 строки<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/workers/views/index.mjs" data-tip="Код счётчика просмотров, workers/views/index.mjs" aria-label="Источник 3: Код счётчика просмотров, workers/views/index.mjs">[3]</a></span>. Хранит он всё в одной таблице с тремя колонками: ключ, число просмотров и день, когда ключ появился<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/workers/views/index.mjs" data-tip="Код счётчика просмотров, workers/views/index.mjs" aria-label="Источник 3: Код счётчика просмотров, workers/views/index.mjs">[3]</a></span>.

```sql
CREATE TABLE IF NOT EXISTS counts (
  key TEXT PRIMARY KEY, views INTEGER NOT NULL, first_day TEXT NOT NULL
)
```

Ключей три вида. Так таблица выглядит изнутри:

| Ключ | Что считает |
| --- | --- |
| `site` | все просмотры блога |
| `day:2026-12-02` | просмотры за этот день |
| `/blog/dev/search-word-forms/` | просмотры одной статьи |

День считается по времени Алматы<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/workers/views/index.mjs" data-tip="Код счётчика просмотров, workers/views/index.mjs" aria-label="Источник 3: Код счётчика просмотров, workers/views/index.mjs">[3]</a></span>. Больше в таблице ничего нет: ни IP-адресов, ни браузеров, ни того, откуда пришёл человек. Самое надёжное обещание приватности, по-моему, это колонка, которой нет.

## Что уходит с запросом

Когда страница открылась, скрипт отправляет на счётчик один запрос. Без cookies и без заголовка Referer, то есть сервер не узнаёт, с какой страницы человек пришёл<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/scripts/views.ts" data-tip="Клиентский скрипт счётчика, src/scripts/views.ts" aria-label="Источник 4: Клиентский скрипт счётчика, src/scripts/views.ts">[4]</a></span>. В адресе запроса только путь статьи, если это статья, а обычные заголовки вроде версии браузера идут как всегда, и счётчик их не хранит. В ответ приходят числа: сколько всего просмотров у блога, сколько сегодня и, если это статья, сколько у неё<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/workers/views/index.mjs" data-tip="Код счётчика просмотров, workers/views/index.mjs" aria-label="Источник 3: Код счётчика просмотров, workers/views/index.mjs">[3]</a></span>. Общие числа скрипт показывает в подвале каждой страницы, число статьи в строке под её заголовком<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/scripts/views.ts" data-tip="Клиентский скрипт счётчика, src/scripts/views.ts" aria-label="Источник 4: Клиентский скрипт счётчика, src/scripts/views.ts">[4]</a></span><span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/components/Footer.astro" data-tip="Подвал сайта, src/components/Footer.astro" aria-label="Источник 5: Подвал сайта, src/components/Footer.astro">[5]</a></span>.

IP-адрес приходит с запросом сам, так устроен интернет. Код счётчика его не читает и никуда не пишет<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/workers/views/index.mjs" data-tip="Код счётчика просмотров, workers/views/index.mjs" aria-label="Источник 3: Код счётчика просмотров, workers/views/index.mjs">[3]</a></span>. Сам Cloudflare запрос видит целиком, как любой хостинг видит запросы к сайту.

Если счётчик не ответил, ничего не ломается: числа просто не появляются, их блоки на странице спрятаны, пока ответа нет<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/scripts/views.ts" data-tip="Клиентский скрипт счётчика, src/scripts/views.ts" aria-label="Источник 4: Клиентский скрипт счётчика, src/scripts/views.ts">[4]</a></span>.

## Считаются загрузки

Счётчик считает загрузки страниц. Перезагрузил страницу, и это ещё один просмотр. Отличить человека от бота он не может, и это написано прямо в описании сервиса<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/workers/views/README.md" data-tip="Описание счётчика просмотров, workers/views/README.md" aria-label="Источник 2: Описание счётчика просмотров, workers/views/README.md">[2]</a></span>. Правда, просмотр отправляет скрипт, так что боты, которые не выполняют JavaScript, не считаются вовсе<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/scripts/views.ts" data-tip="Клиентский скрипт счётчика, src/scripts/views.ts" aria-label="Источник 4: Клиентский скрипт счётчика, src/scripts/views.ts">[4]</a></span>. Чтобы считать людей, нужно их как-то узнавать: cookie, отпечаток браузера, адрес. Ровно этого конструкция и избегает.

| Счётчик знает | Счётчик не знает |
| --- | --- |
| сколько раз открыли блог | сколько это людей |
| сколько раз за день | кто и откуда пришёл |
| сколько раз открыли статью | дочитал ли кто-то до конца |

Одну тонкость пришлось учесть. Chrome умеет загружать страницу заранее, ещё до того, как ты её открыл, например пока набираешь адрес, чтобы она появилась мгновенно. Если считать такую загрузку, просмотр засчитается странице, которую никто не видел. Поэтому скрипт ждёт события prerenderingchange: браузер посылает его, когда заранее загруженную страницу действительно показали<span class="ref-run"><a class="ref" href="https://developer.mozilla.org/en-US/docs/Web/API/Document/prerenderingchange_event" data-tip="MDN, событие prerenderingchange" aria-label="Источник 6: MDN, событие prerenderingchange">[6]</a></span>. Только тогда идёт запрос<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/scripts/views.ts" data-tip="Клиентский скрипт счётчика, src/scripts/views.ts" aria-label="Источник 4: Клиентский скрипт счётчика, src/scripts/views.ts">[4]</a></span>.

## Защита от мусора

Origin это пометка браузера, с какого сайта ушёл запрос, и страница подменить её не может<span class="ref-run"><a class="ref" href="https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Origin" data-tip="MDN, заголовок Origin, запрещённый для изменения скриптами" aria-label="Источник 7: MDN, заголовок Origin, запрещённый для изменения скриптами">[7]</a></span>. Счётчик принимает запросы только с пометкой блога, остальным отвечает 403<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/workers/views/index.mjs" data-tip="Код счётчика просмотров, workers/views/index.mjs" aria-label="Источник 3: Код счётчика просмотров, workers/views/index.mjs">[3]</a></span>. Это отсекает чужие сайты, которые попробуют накручивать числа через браузеры своих посетителей. Скрипт вне браузера пометку подделает легко, и от него счётчик не защищён.

Путь статьи проверяется по шаблону и по длине: не длиннее 240 символов, только строчные латинские буквы, цифры и дефисы, вида `/blog/раздел/статья/`<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/workers/views/index.mjs" data-tip="Код счётчика просмотров, workers/views/index.mjs" aria-label="Источник 3: Код счётчика просмотров, workers/views/index.mjs">[3]</a></span>. Это не даёт положить в ключ произвольную строку. Но путь со списком статей счётчик не сверяет, и ключей правильной формы можно наплодить много. Поэтому их число ограничено двумя тысячами: сверх этого новые пути не записываются, а общие числа растут дальше<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/workers/views/index.mjs" data-tip="Код счётчика просмотров, workers/views/index.mjs" aria-label="Источник 3: Код счётчика просмотров, workers/views/index.mjs">[3]</a></span>. Статей в блоге пока меньше двухсот.

## Почему числа сходятся

Два человека открыли статью в одну и ту же секунду. Каждый должен увидеть числа своего просмотра, и «сегодня» не может оказаться больше, чем «всего». Для этого весь блог считается одним объектом Cloudflare с именем `blog`<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/workers/views/index.mjs" data-tip="Код счётчика просмотров, workers/views/index.mjs" aria-label="Источник 3: Код счётчика просмотров, workers/views/index.mjs">[3]</a></span>. Такой объект, Durable Object, единственный в мире под своим именем, и хранилище у него лежит рядом, поэтому данные в нём согласованы<span class="ref-run"><a class="ref" href="https://developers.cloudflare.com/durable-objects/" data-tip="Cloudflare, документация Durable Objects" aria-label="Источник 8: Cloudflare, документация Durable Objects">[8]</a></span>. Счётчики одного просмотра, два или три, если это статья, увеличиваются разом, одной операцией, и в комментарии к коду так и записано: все числа в ответе относятся к одному просмотру, даже если запросы пришли одновременно<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/workers/views/index.mjs" data-tip="Код счётчика просмотров, workers/views/index.mjs" aria-label="Источник 3: Код счётчика просмотров, workers/views/index.mjs">[3]</a></span>.

Счётчик знает про блог три числа и ничего не знает про людей. Мне кажется, для личного блога это правильная пропорция.
