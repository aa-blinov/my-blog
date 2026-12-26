---
title: "Как слизевик без единого нейрона строит карту токийского метро?"
date: 2026-12-26T19:23:00Z
draft: false
quality_read: 6.83
quality_share: 6.33
quality_status: diagnostic
quality_checked_at: "2026-12-26T20:29:49Z"
---

На влажном агаре лежат овсяные хлопья (привычная еда для лабораторных культур), а между ними тянутся пульсирующие жёлтые жилки. Это плазмодий (одна гигантская многоядерная клетка) слизевика *Physarum polycephalum*, амёбоидного организма без мозга и единого нейрона.

Сеть он и правда выстраивает похожую, только речь идёт о железнодорожной системе района Токио, которую в пересказах часто сокращают до «метро». Живые трубки выходят сопоставимыми с настоящей дорогой: обходятся почти так же дёшево, ведут короткими путями и держат запас на случай обрыва<span class="ref-run"><a class="ref" href="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&amp;id=20093467&amp;rettype=abstract&amp;retmode=text" data-tip="Tero et al., Science, 2010 (PubMed abstract)" aria-label="Источник 1: Tero et al., Science, 2010 (PubMed abstract)">[1]</a></span>.

## С чего начались опыты с лабиринтом?

В 2000 году Тосиюки Накагаки, Хироясу Ямада и Агота Тот опубликовали в Nature короткую заметку о том, как амёбоидный организм решает лабиринт<span class="ref-run"><a class="ref" href="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&amp;id=11028990&amp;rettype=abstract&amp;retmode=text" data-tip="Nakagaki, Yamada, Tóth, Nature, 2000 (PubMed record)" aria-label="Источник 2: Nakagaki, Yamada, Tóth, Nature, 2000 (PubMed record)">[2]</a></span>. Подробности этого опыта мы берём из обзора биолога Криса Рида 2023 года<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC10770251/" data-tip="Reid, Animal Cognition, 2023 (PMC10770251)" aria-label="Источник 3: Reid, Animal Cognition, 2023 (PMC10770251)">[3]</a></span>.

Клетку пустили в коридоры лабиринта между двумя кусками еды, и она заполнила их целиком. Потом плазмодий втянулся из тупиков и длинных веток, оставив одну трубку на кратчайшем маршруте из 4 возможных решений<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC10770251/" data-tip="Reid, Animal Cognition, 2023 (PMC10770251)" aria-label="Источник 3: Reid, Animal Cognition, 2023 (PMC10770251)">[3]</a></span>.

## Как клетка собрала токийскую сеть?

В 2010 году команда Ацуси Тэро и Тосиюки Накагаки описала в Science опыт с картой района Токио. Без общего центра слизевик собрал сеть, сравнимую с токийской железной дорогой: пути вышли короткими, дешёвыми и стойкими к сбоям<span class="ref-run"><a class="ref" href="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&amp;id=20093467&amp;rettype=abstract&amp;retmode=text" data-tip="Tero et al., Science, 2010 (PubMed abstract)" aria-label="Источник 1: Tero et al., Science, 2010 (PubMed abstract)">[1]</a></span>.

Как поставили опыт, видно по обзорам других групп. На карте региона разложили 36 источников еды, которые изображали города<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC3261700/" data-tip="Navlakha, Bar-Joseph, Molecular Systems Biology, 2011 (PMC3261700)" aria-label="Источник 4: Navlakha, Bar-Joseph, Molecular Systems Biology, 2011 (PMC3261700)">[4]</a></span>. Ширина карты на агаре с овсяными хлопьями составляла 17 см, а лишние связи плазмодий разобрал примерно за 26 часов<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC10770251/" data-tip="Reid, Animal Cognition, 2023 (PMC10770251)" aria-label="Источник 3: Reid, Animal Cognition, 2023 (PMC10770251)">[3]</a></span>.

Выросла графовая сеть (схема из узлов и рёбер-трубок) с обходами на случай разрыва. По её мотивам построили модель, которая помогает распределять потоки в транспортных сетях и прокладывать маршруты в беспроводных сенсорных сетях<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC3261700/" data-tip="Navlakha, Bar-Joseph, Molecular Systems Biology, 2011 (PMC3261700)" aria-label="Источник 4: Navlakha, Bar-Joseph, Molecular Systems Biology, 2011 (PMC3261700)">[4]</a></span>.

## Что заменяет слизевику нейроны?

Всё решают потоки внутри живых трубок. В 2021 году Мирна Крамар и Карен Алим клали рядом с сетью еду и снимали клетку под микроскопом: рядом с пищей выделялось вещество, которое размягчает стенки трубок, и внутренний поток разносил его по каналам<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC7958412/" data-tip="Kramar, Alim, PNAS, 2021 (PMC7958412)" aria-label="Источник 5: Kramar, Alim, PNAS, 2021 (PMC7958412)">[5]</a></span>.

Ближние каналы, куда сигнал доходил густо, расширялись менее чем за 15 минут. Одна толстая трубка вдалеке почти его не получала и потеряла около 50% диаметра<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC7958412/" data-tip="Kramar, Alim, PNAS, 2021 (PMC7958412)" aria-label="Источник 5: Kramar, Alim, PNAS, 2021 (PMC7958412)">[5]</a></span>.

Так же дождевой ручей на склоне роет глубокое русло и оставляет боковые промоины сухими. Точную природу этого вещества авторы ещё не установили, а главным кандидатом считают энергетическую молекулу АТФ<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC7958412/" data-tip="Kramar, Alim, PNAS, 2021 (PMC7958412)" aria-label="Источник 5: Kramar, Alim, PNAS, 2021 (PMC7958412)">[5]</a></span>.

## Где метод даёт сбой?

Правда, на сложных картах клеточный «проектировщик» ошибается. В 2013 году Крис Рид и Мадлен Бикман проверили его на «Ханойской башне», где 32 678 уникальных путей против 4 у Накагаки: слизевик порой находил оптимум, но часто строил более длинные сети<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC10770251/" data-tip="Reid, Animal Cognition, 2023 (PMC10770251)" aria-label="Источник 3: Reid, Animal Cognition, 2023 (PMC10770251)">[3]</a></span>.

Когда форму «Ханойской башни» меняли, клетка часто втягивалась и заходила заново, уже каждый раз находя кратчайший путь. Возможно, помогал отказ ползти по старому следу<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC10770251/" data-tip="Reid, Animal Cognition, 2023 (PMC10770251)" aria-label="Источник 3: Reid, Animal Cognition, 2023 (PMC10770251)">[3]</a></span>.

Работу этого отказа показал более ранний опыт. В 2012 году Крис Рид, Таня Лэтти, Одри Дюссютур и Мадлен Бикман дали клеткам развилку в Y-образном лабиринте: чистый агар выбрали 39 из 40, обойдя ветку со слизью<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC3491460/" data-tip="Reid, Latty, Dussutour, Beekman, PNAS, 2012 (PMC3491460)" aria-label="Источник 6: Reid, Latty, Dussutour, Beekman, PNAS, 2012 (PMC3491460)">[6]</a></span>.

В U-образной ловушке эта «внешняя память» решала исход дела. За 120 часов до глюкозы дошли 96% из 24 клеток на чистом агаре и лишь 33% из 24 там, где слой слизи скрыл собственный след<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC3491460/" data-tip="Reid, Latty, Dussutour, Beekman, PNAS, 2012 (PMC3491460)" aria-label="Источник 6: Reid, Latty, Dussutour, Beekman, PNAS, 2012 (PMC3491460)">[6]</a></span>.

Карту пройденных поворотов слизевик пишет прямо на дороге под собой. Остаётся вопрос: какую долю задач, которые мы привычно отдаём мозгу, природа давно решила потоками жидкости и оставленным следом.
