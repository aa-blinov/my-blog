---
title: "В какой момент технический долг становится финансовым?"
date: 2026-12-31T07:47:00Z
draft: false
summary: "Уорд Каннингем придумал метафору технического долга для защиты рефакторинга, а в выборке из 14 открытых Java-проектов сложные проценты видны лишь в 12% случаев после поправки на размер кода. Разбираем, когда долг реально съедает бюджет и сроки."
quality_status: diagnostic
quality_read: 7.67
quality_share: 7.0
quality_checked_at: "2026-12-31T11:10:54+00:00"
---

«Технический долг растёт по сложным процентам и каждый месяц сжирает бюджет». Так часто говорят, когда команда просит время на рефакторинг или руководитель пытается пересчитать качество кода в деньги.

В финансовый долг он превращается в тот момент, когда лишние часы на правки, поток дефектов и растянутые сроки задач регулярно вытесняют работу над новыми функциями и ломают предсказуемость поставок. Пока к запутанному файлу никто не ходит, сам он денег из кассы компании не вынимает.

## Откуда взялись миллиарды в презентациях?

Если пойти по этой фразе назад, сначала натыкаешься на громкие отраслевые отчёты. В сентябре 2018 года Stripe и Harris Poll выпустили опрос разработчиков и руководителей, который до сих пор цитируют как счёт за плохой код.

В нём средний разработчик тратит больше 17 часов в неделю на поддержку вроде отладки и рефакторинга, а ещё примерно четыре часа на «плохой код», что авторы пересчитали почти в 85 миллиардов долларов упущенной выгоды в год по средним зарплатам<span class="ref-run"><a class="ref" href="https://stripe.com/files/reports/the-developer-coefficient.pdf" data-tip="Stripe, The Developer Coefficient (2018)" aria-label="Источник 1: Stripe, The Developer Coefficient (2018)">[1]</a></span>. Отдельно они применили субъективную потерю эффективности в 31,6% к глобальному вкладу разработчиков в 918 миллиардов долларов и получили около 300 миллиардов долларов потерь мирового ВВП в год<span class="ref-run"><a class="ref" href="https://stripe.com/files/reports/the-developer-coefficient.pdf" data-tip="Stripe, The Developer Coefficient (2018)" aria-label="Источник 1: Stripe, The Developer Coefficient (2018)">[1]</a></span>.

Загляни на соседнюю страницу того же отчёта. Там средняя рабочая неделя равна 41,1 часа, из которых 13,5 часа уходит на техдолг и 3,8 часа на «плохой код», что в сумме даёт 17,3 часа<span class="ref-run"><a class="ref" href="https://stripe.com/files/reports/the-developer-coefficient.pdf" data-tip="Stripe, The Developer Coefficient (2018)" aria-label="Источник 1: Stripe, The Developer Coefficient (2018)">[1]</a></span>. Похоже, во вводном абзаце те же часы подали через добавку «кроме того», так что к громким суммам стоит относиться трезво: опрос Stripe опирается на самоотчёты и грубые пересчёты зарплат.

## Зачем долг придумали в 1992 году?

Отмотай ещё дальше, и масштаб истории резко сожмётся. В 1992 году Уорд Каннингем опубликовал короткий отчёт об опыте своей команды, писавшей систему WyCash. Никаких балансовых формул там не было.

Каннингем сравнил первый выпуск кода с небольшим кредитом: такой долг ускоряет разработку, если быстро расплатиться переписыванием<span class="ref-run"><a class="ref" href="https://c2.com/doc/oopsla92.html" data-tip="Cunningham W. The WyCash Portfolio Management System, OOPSLA 92 (1992)" aria-label="Источник 2: Cunningham W. The WyCash Portfolio Management System, OOPSLA 92 (1992)">[2]</a></span>. Опасность приходит, если долг не возвращают: каждая минута возни с не вполне удачным кодом работает как процент, и целые инженерные команды способны остановиться под тяжестью несобранной системы<span class="ref-run"><a class="ref" href="https://c2.com/doc/oopsla92.html" data-tip="Cunningham W. The WyCash Portfolio Management System, OOPSLA 92 (1992)" aria-label="Источник 2: Cunningham W. The WyCash Portfolio Management System, OOPSLA 92 (1992)">[2]</a></span>.

А зачем ему вообще сдался банковский образ? В следующем абзаце он разбирает каскадный цикл, где программу пытаются продумать до первой строчки, и называет такой подход «оплатой вперёд и целиком»<span class="ref-run"><a class="ref" href="https://c2.com/doc/oopsla92.html" data-tip="Cunningham W. The WyCash Portfolio Management System, OOPSLA 92 (1992)" aria-label="Источник 2: Cunningham W. The WyCash Portfolio Management System, OOPSLA 92 (1992)">[2]</a></span>. Каннингем защищал постепенную разработку и регулярный рефакторинг.

## Правда ли, что в коде набегают сложные проценты?

Самая пугающая часть привычной фразы просит поверить в экспоненту: будто плохой модуль разгоняет свой рост сам. В 2024 году Филипп Гнойке, Сандро Шульце и Якоб Крюгер проверили эту версию на реальных репозиториях.

Они прогнали статический анализ по 485 релизам 14 открытых систем на Java<span class="ref-run"><a class="ref" href="https://jacobkrueger.github.io/assets/papers/Gnoyke2024ArchitectureSmellEvolution.pdf" data-tip="Gnoyke, Schulze &amp; Krüger, Journal of Systems and Software 217 (2024)" aria-label="Источник 3: Gnoyke, Schulze &amp; Krüger, Journal of Systems and Software 217 (2024)">[3]</a></span>. В абсолютных числах архитектурные «запахи» (перепутанные зависимости между модулями) росли экспоненциально в половине случаев, но после поправки на размер системы доля упала до 12%<span class="ref-run"><a class="ref" href="https://jacobkrueger.github.io/assets/papers/Gnoyke2024ArchitectureSmellEvolution.pdf" data-tip="Gnoyke, Schulze &amp; Krüger, Journal of Systems and Software 217 (2024)" aria-label="Источник 3: Gnoyke, Schulze &amp; Krüger, Journal of Systems and Software 217 (2024)">[3]</a></span>. Высокие относительные показатели долга сочетались с более быстрым ростом в среднем лишь в 21% наблюдений<span class="ref-run"><a class="ref" href="https://jacobkrueger.github.io/assets/papers/Gnoyke2024ArchitectureSmellEvolution.pdf" data-tip="Gnoyke, Schulze &amp; Krüger, Journal of Systems and Software 217 (2024)" aria-label="Источник 3: Gnoyke, Schulze &amp; Krüger, Journal of Systems and Software 217 (2024)">[3]</a></span>.

Вывод отрезвляет. Большая часть таких экспоненциальных графиков в выборке исчезает после поправки на размер кода<span class="ref-run"><a class="ref" href="https://jacobkrueger.github.io/assets/papers/Gnoyke2024ArchitectureSmellEvolution.pdf" data-tip="Gnoyke, Schulze &amp; Krüger, Journal of Systems and Software 217 (2024)" aria-label="Источник 3: Gnoyke, Schulze &amp; Krüger, Journal of Systems and Software 217 (2024)">[3]</a></span>. Причём эти замеры сделаны на открытых Java-проектах и статических зависимостях, без коммерческих дедлайнов и аварий.

Трудность с переводом кода в деньги подтверждает и обзор Париса Авгериу с коллегами за 2024 год. В нём разобран опыт Google: компания проверила 117 метрик качества и зависимостей, и ни одна отдельная цифра не предсказала техдолг, на который жаловались инженеры<span class="ref-run"><a class="ref" href="https://arxiv.org/html/2403.06484" data-tip="Avgeriou et al., Technical Debt Management: The Road Ahead, arXiv:2403.06484 (2024)" aria-label="Источник 4: Avgeriou et al., Technical Debt Management: The Road Ahead, arXiv:2403.06484 (2024)">[4]</a></span>.

## Когда трение в коде превращается в расход?

В том же обзоре есть рабочее правило: изъян архитектуры становится техническим долгом, когда его изменение приносит дополнительные затраты (например, новая задача тянется дольше)<span class="ref-run"><a class="ref" href="https://arxiv.org/html/2403.06484" data-tip="Avgeriou et al., Technical Debt Management: The Road Ahead, arXiv:2403.06484 (2024)" aria-label="Источник 4: Avgeriou et al., Technical Debt Management: The Road Ahead, arXiv:2403.06484 (2024)">[4]</a></span>. Если сравнить с кухней во время готовки, гора грязной посуды в раковине сама по себе бесплатна. Проблема начинается, когда ты десять минут ищешь чистую сковородку и ужин опаздывает на час.

В репозитории цену такого поиска видно по задачам. В 2022 году Адам Торнхилл и Маркус Борг опубликовали замеры по закрытым продакшен-системам. Они разобрали 39 кодовых баз и активность в 30 737 файлах<span class="ref-run"><a class="ref" href="https://arxiv.org/html/2203.04374" data-tip="Tornhill &amp; Borg, Code Red: The Business Impact of Code Quality, arXiv:2203.04374 (2022)" aria-label="Источник 5: Tornhill &amp; Borg, Code Red: The Business Impact of Code Quality, arXiv:2203.04374 (2022)">[5]</a></span>.

Код с низким качеством содержал в 15 раз больше дефектов, чем здоровый, задачи в нём шли в среднем на 124% дольше, а максимальный срок цикла растягивался в 9 раз<span class="ref-run"><a class="ref" href="https://arxiv.org/html/2203.04374" data-tip="Tornhill &amp; Borg, Code Red: The Business Impact of Code Quality, arXiv:2203.04374 (2022)" aria-label="Источник 5: Tornhill &amp; Borg, Code Red: The Business Impact of Code Quality, arXiv:2203.04374 (2022)">[5]</a></span>. Даже в жёлтой зоне предупреждений задачи в Jira занимали в среднем на 78% больше времени по сравнению со здоровым кодом<span class="ref-run"><a class="ref" href="https://arxiv.org/html/2203.04374" data-tip="Tornhill &amp; Borg, Code Red: The Business Impact of Code Quality, arXiv:2203.04374 (2022)" aria-label="Источник 5: Tornhill &amp; Borg, Code Red: The Business Impact of Code Quality, arXiv:2203.04374 (2022)">[5]</a></span>.

Как такие скрытые узлы ломают графики, дополняют соседние разборы: [почему оценки задач едут после старта спринта](/blog/dev/why-task-estimates-change-right-after-coding-starts/) и откуда берётся [системный провал прогнозов](/blog/dev/why-software-estimates-fail/).

Только не умножай эти кратности на весь проект. В красную зону попали лишь 350 файлов, около 1,1%, в жёлтую 3 035 файлов, то есть 9,9%, а здоровыми остались 27 352 файла, или 89%<span class="ref-run"><a class="ref" href="https://arxiv.org/html/2203.04374" data-tip="Tornhill &amp; Borg, Code Red: The Business Impact of Code Quality, arXiv:2203.04374 (2022)" aria-label="Источник 5: Tornhill &amp; Borg, Code Red: The Business Impact of Code Quality, arXiv:2203.04374 (2022)">[5]</a></span>.

Сами авторы прямо пишут о границе вывода: наблюдение не доказывает причину, ведь частые срочные баги тоже способны ухудшать код файла<span class="ref-run"><a class="ref" href="https://arxiv.org/html/2203.04374" data-tip="Tornhill &amp; Borg, Code Red: The Business Impact of Code Quality, arXiv:2203.04374 (2022)" aria-label="Источник 5: Tornhill &amp; Borg, Code Red: The Business Impact of Code Quality, arXiv:2203.04374 (2022)">[5]</a></span>. Плюс первый автор связан с создателем CodeScene, а сама метрика охватывает время задачи от статуса «В работе» до последнего коммита и одинаково приписывает его всем файлам одного коммита.

## Почему бизнес редко видит этот счёт?

Даже при таких перекосах учёт долга почти не доходит до планирования. В той же статье приведено исследование 2015 года на 1 831 участника: лишь 10% сказали, что их бизнес-менеджер активно управляет техдолгом<span class="ref-run"><a class="ref" href="https://arxiv.org/html/2203.04374" data-tip="Tornhill &amp; Borg, Code Red: The Business Impact of Code Quality, arXiv:2203.04374 (2022)" aria-label="Источник 5: Tornhill &amp; Borg, Code Red: The Business Impact of Code Quality, arXiv:2203.04374 (2022)">[5]</a></span>. А по данным 2018 года, методично отслеживают его только 7,2% организаций<span class="ref-run"><a class="ref" href="https://arxiv.org/html/2203.04374" data-tip="Tornhill &amp; Borg, Code Red: The Business Impact of Code Quality, arXiv:2203.04374 (2022)" aria-label="Источник 5: Tornhill &amp; Borg, Code Red: The Business Impact of Code Quality, arXiv:2203.04374 (2022)">[5]</a></span>.

Итого: технический долг становится финансовым ровно в момент контакта с горячим участком кода, когда повторяющиеся дефекты и разброс сроков начинают съедать регулярную мощность команды. Смотреть имеет смысл на частоту правок и срывы циклов в той малой доле файлов, куда команда ходит каждую неделю, а единая формула перевода кода в деньги так и не нашлась.
