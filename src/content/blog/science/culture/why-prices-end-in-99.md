---
title: "Почему ценники в магазинах так часто заканчиваются на 99 и неужели это до сих пор работает?"
date: 2026-12-29T02:44:50Z
draft: false
summary: "Почему ценники массово заканчиваются на 99, как глаз цепляется за первую цифру и почему этот сдвиг отчётливо виден на миллионах поездок, но теряется в небольшом онлайн-опыте."
quality_status: diagnostic
quality_read: 7.33
quality_share: 6.83
quality_checked_at: "2026-12-29T03:11:30+00:00"
---

В углу экрана смартфона рядом с кнопкой вызова машины горит цена: 10.99 доллара. У другого пассажира в ту же минуту там стоит 11.00 доллара. Разница всего один цент.

Да, девятки на ценниках до сих пор работают, хотя и с оговорками. Люди читают число слева направо и сначала цепляются за первую цифру, а на новых товарах приём срабатывает ещё сильнее. На миллионах реальных покупок сдвиг виден отчётливо, а в небольшом онлайн-опыте 2022 года на 266 участниках он затерялся в шуме.

## Опыт на миллионах поездок

Масштаб этого приёма всплыл на данных 2019 года сервиса поездок Lyft. Экономисты Джон Лист, Иэн Мьюир, Девин Поуп и Грегори Сан разобрали семь месяцев наблюдений: больше 600 млн предложенных цен<span class="ref-run"><a class="ref" href="https://s3.amazonaws.com/fieldexperiments-papers2/papers/00771.pdf" data-tip="List et al., Left-Digit Bias at Lyft (2023)" aria-label="Источник 1: List et al., Left-Digit Bias at Lyft (2023)">[1]</a></span>.

На каждом круглом долларе спрос резко обрывался. Из 1.7 млн пассажиров, увидевших цену от 10.96 до 11.03 доллара, при 10.99 поездку заказывали 50.1%, а при 11.00 уже 48.7%<span class="ref-run"><a class="ref" href="https://s3.amazonaws.com/fieldexperiments-papers2/papers/00771.pdf" data-tip="List et al., Left-Digit Bias at Lyft (2023)" aria-label="Источник 1: List et al., Left-Digit Bias at Lyft (2023)">[1]</a></span>.

Затем учёные провели полевой эксперимент с 18 ноября 2019 по 22 января 2020 года (около десяти недель) на 21 млн пользователей. В разных группах цены обычных поездок от .00 до .09 доллара опускали к 99 центам, а совместных от .90 до .99 поднимали к целому доллару<span class="ref-run"><a class="ref" href="https://s3.amazonaws.com/fieldexperiments-papers2/papers/00771.pdf" data-tip="List et al., Left-Digit Bias at Lyft (2023)" aria-label="Источник 1: List et al., Left-Digit Bias at Lyft (2023)">[1]</a></span>. Для наглядности: 11.05 превращалось в 10.99, а 10.95 в 11.00.

Почему поднятие цен к круглому доллару не обвалило прибыль? По таблице результатов, само округление совместных поездок вверх действительно роняло конверсию на 1.20% и давало -0.05% к прибыли (в пределах погрешности)<span class="ref-run"><a class="ref" href="https://s3.amazonaws.com/fieldexperiments-papers2/papers/00771.pdf" data-tip="List et al., Left-Digit Bias at Lyft (2023)" aria-label="Источник 1: List et al., Left-Digit Bias at Lyft (2023)">[1]</a></span>.

Снижение только обычных поездок уже прибавляло 0.33% прибыли с пользователя (их конверсия выросла на 0.20%). Пара «обычные вниз, совместные вверх» дала максимум, 0.39% прибыли: помимо снижения обычных цен, часть людей ушла с совместных поездок (-1.00%) на более маржинальные обычные (+0.29%)<span class="ref-run"><a class="ref" href="https://s3.amazonaws.com/fieldexperiments-papers2/papers/00771.pdf" data-tip="List et al., Left-Digit Bias at Lyft (2023)" aria-label="Источник 1: List et al., Left-Digit Bias at Lyft (2023)">[1]</a></span>.

Отдельно авторы прикинули более смелую стратегию: двигать к 99 центам все цены, ниже выбранного порога вниз и выше порога вверх, чтобы средняя воспринимаемая цена сохранялась при более высокой реальной. Выходило около 25 центов прибыли на поездку, или примерно 160 млн долларов в год при 650 млн поездок 2019 года<span class="ref-run"><a class="ref" href="https://s3.amazonaws.com/fieldexperiments-papers2/papers/00771.pdf" data-tip="List et al., Left-Digit Bias at Lyft (2023)" aria-label="Источник 1: List et al., Left-Digit Bias at Lyft (2023)">[1]</a></span>.

При этом авторы оговорились: расчёт держится на допущении, что краткосрочный сдвиг сохранится, а десяти недель может не хватить для долгосрочных выводов<span class="ref-run"><a class="ref" href="https://s3.amazonaws.com/fieldexperiments-papers2/papers/00771.pdf" data-tip="List et al., Left-Digit Bias at Lyft (2023)" aria-label="Источник 1: List et al., Left-Digit Bias at Lyft (2023)">[1]</a></span>.

Любопытно, что алгоритм Lyft вообще не целился в девятки: суммы на .99 выпадали так же часто, как на .00 или .01. Модель изначально исходила из плавной кривой спроса ради стабильности итоговой цены, и это мешало заметить ступеньку на круглых долларах<span class="ref-run"><a class="ref" href="https://s3.amazonaws.com/fieldexperiments-papers2/papers/00771.pdf" data-tip="List et al., Left-Digit Bias at Lyft (2023)" aria-label="Источник 1: List et al., Left-Digit Bias at Lyft (2023)">[1]</a></span>.

## Как глаз цепляется за первую цифру

В экономике эту привычку называют эффектом левой цифры. Авторы сравнили размер ступеньки на круглом долларе с наклоном спроса на более крупных шагах цены. Параметр невнимательности вышел около 0.5 по наблюдениям и 0.45 в эксперименте (0.49 для обычных поездок, 0.42 для совместных)<span class="ref-run"><a class="ref" href="https://s3.amazonaws.com/fieldexperiments-papers2/papers/00771.pdf" data-tip="List et al., Left-Digit Bias at Lyft (2023)" aria-label="Источник 1: List et al., Left-Digit Bias at Lyft (2023)">[1]</a></span>.

Иначе говоря, примерно половина падения спроса приходилась на границу целого доллара. Пассажиры Lyft вели себя так, будто шаг на один цент под круглую сумму скидывал сразу 50 центов<span class="ref-run"><a class="ref" href="https://s3.amazonaws.com/fieldexperiments-papers2/papers/00771.pdf" data-tip="List et al., Left-Digit Bias at Lyft (2023)" aria-label="Источник 1: List et al., Left-Digit Bias at Lyft (2023)">[1]</a></span>.

При чтении слева направо внимание экономит усилие: первая цифра задаёт масштаб суммы, а правые знаки дочитываются с опозданием. Разница между 10.99 и 11.00 составляет цент, но целая часть цены уже сменилась с 10 на 11.

Эффект зависит и от того, насколько товар знаком покупателю. В 2003 году Эрик Андерсон и Данкан Симестер провели три полевых эксперимента и зафиксировали рост спроса на цены с окончанием на 9 долларов во всех трёх<span class="ref-run"><a class="ref" href="https://ideas.repec.org/a/kap/qmktec/v1y2003i1p93-110.html" data-tip="Anderson, Simester, Effects of $9 Price Endings (2003)" aria-label="Источник 2: Anderson, Simester, Effects of $9 Price Endings (2003)">[2]</a></span>. Открытая аннотация работы не раскрывает ни размеры выборок, ни категории товаров, ни величину прироста в процентах.

По той же аннотации, приём срабатывал сильнее на новых товарах, чем на тех, что магазин продавал в прошлые годы. Рядом с пометкой о распродаже нашлись признаки ослабления эффекта; авторы связали это с тем, что при нехватке информации о товаре окончания на 9 могут действовать сильнее<span class="ref-run"><a class="ref" href="https://ideas.repec.org/a/kap/qmktec/v1y2003i1p93-110.html" data-tip="Anderson, Simester, Effects of $9 Price Endings (2003)" aria-label="Источник 2: Anderson, Simester, Effects of $9 Price Endings (2003)">[2]</a></span>.

## Пороги за пределами ценников: пробег и сигареты

В 2011 году Никола Ласетера, Девин Поуп и Джастин Сиднор изучили больше 22 млн оптовых сделок с подержанными машинами<span class="ref-run"><a class="ref" href="https://www.nber.org/papers/w17030" data-tip="Lacetera, Pope, Sydnor, NBER WP 17030 (2011)" aria-label="Источник 3: Lacetera, Pope, Sydnor, NBER WP 17030 (2011)">[3]</a></span>. Цены резко обрывались на каждых десяти тысячах миль пробега и слабее на каждой тысяче. Авторы связали это прежде всего с частичной невнимательностью конечных покупателей, ради которых дилеры берут машины на оптовом рынке<span class="ref-run"><a class="ref" href="https://www.nber.org/papers/w17030" data-tip="Lacetera, Pope, Sydnor, NBER WP 17030 (2011)" aria-label="Источник 3: Lacetera, Pope, Sydnor, NBER WP 17030 (2011)">[3]</a></span>.

В обзоре журнальной версии этой работы (2012 год) Лист и коллеги приводят масштаб: машина чуть ниже порога в десять тысяч миль (например, под семьдесят тысяч) уходила на 150-200 долларов дороже машины сразу за ним, что соответствует параметру невнимательности 0.30<span class="ref-run"><a class="ref" href="https://s3.amazonaws.com/fieldexperiments-papers2/papers/00771.pdf" data-tip="List et al., Left-Digit Bias at Lyft (2023)" aria-label="Источник 1: List et al., Left-Digit Bias at Lyft (2023)">[1]</a></span>. Одометр никто не подгоняет под рекламу, при этом рынок всё равно делит пробег по круглой черте.

Похожий скачок на круглой границе вылез и в опросе о курении, хотя там проверяли переход через целый доллар без девяток. В 2014 году Джеймс Маккиллоп с коллегами опросил 1074 взрослых ежедневных курильщика: шаг цены пачки на 20 центов, с 4.60 до 4.80 доллара, поднимал оценку вероятности попытки бросить на 0.78 процентного пункта, а с 4.80 до 5.00 уже на 5.22<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC9848773/" data-tip="MacKillop et al., Tobacco Control (2014)" aria-label="Источник 4: MacKillop et al., Tobacco Control (2014)">[4]</a></span>.

Для цен до 10 долларов за пачку переход через целый доллар прибавлял в среднем 3.25 процентного пункта против 0.88 на прочих шагах. Правда, люди оценивали гипотетическую попытку, так что реальные отказы опрос не проверял<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC9848773/" data-tip="MacKillop et al., Tobacco Control (2014)" aria-label="Источник 4: MacKillop et al., Tobacco Control (2014)">[4]</a></span>.

## Почему в онлайн-опыте сдвиг не поймали

В 2022 году Ахил Феннеман с коллегами проверил эффект в онлайн-эксперименте. После отсева 124 невнимательных осталось 266 участников и 4788 решений о покупке лотерейных билетов. Один жетон стоил 10 центов<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC9387778/" data-tip="Fenneman et al., PLOS ONE (2022)" aria-label="Источник 5: Fenneman et al., PLOS ONE (2022)">[5]</a></span>.

Билеты предлагали по ценам чуть ниже круглых (1.99 и 8.99 жетона), по круглым (2.00 и 9.00) и по контрольным на 0.01-0.14 жетона выше круглых, исключив окончания .05 и .09. Чуть ниже круглой суммы их брали в 47.1% случаев, круглые в 45.9%, а контрольные в 45.3%<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC9387778/" data-tip="Fenneman et al., PLOS ONE (2022)" aria-label="Источник 5: Fenneman et al., PLOS ONE (2022)">[5]</a></span>.

Такую разницу легко объясняет случайность, но важно учесть чувствительность теста. При базовой доле 45.3% в контроле эксперимент с вероятностью 80% надёжно ловил лишь сдвиг до 50.25% и выше, то есть почти на 5 процентных пунктов<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC9387778/" data-tip="Fenneman et al., PLOS ONE (2022)" aria-label="Источник 5: Fenneman et al., PLOS ONE (2022)">[5]</a></span>.

Перевес между ценой чуть ниже круглой и круглой составил 1.2 пункта (47.1% минус 45.9%), что почти совпадает с разрывом в 1.4 пункта у Lyft (50.1% минус 48.7%). С такой мощностью выборка в 266 человек не позволяла надёжно подтвердить или опровергнуть такой сдвиг. Авторы также допустили, что без сравнения товаров рядом эффект слаб, либо часть людей сама округляет 1.99 вверх<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC9387778/" data-tip="Fenneman et al., PLOS ONE (2022)" aria-label="Источник 5: Fenneman et al., PLOS ONE (2022)">[5]</a></span>.

## Насколько это часто и откуда взялось

На практике такие цены и правда встречаются часто. В отчёте Франка Хорста 2015 года для Немецкого федерального банка (на него ссылаются Феннеман с коллегами) 62.9% цен в крупной выборке розницы Германии заканчивались на 99, а из 20 самых частых цен 18 несли девятку в конце<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC9387778/" data-tip="Fenneman et al., PLOS ONE (2022)" aria-label="Источник 5: Fenneman et al., PLOS ONE (2022)">[5]</a></span>.

Почти тридцать лет назад, в 1997 году, заметка Холдершоу, Гендалла и Гарленда в Marketing Bulletin насчитала в рекламных ценах 60.7% окончаний на 9, 28.6% на 5 и 7.5% на 0; пересказ в Википедии не указывает страну и объём выборки<span class="ref-run"><a class="ref" href="https://en.wikipedia.org/wiki/Psychological_pricing" data-tip="Wikipedia: Psychological pricing" aria-label="Источник 6: Wikipedia: Psychological pricing">[6]</a></span>. Обувщик Томаш Батя начал широко применять такой формат в 1920 году, и в Чехословакии ценники звали его именем<span class="ref-run"><a class="ref" href="https://en.wikipedia.org/wiki/Psychological_pricing" data-tip="Wikipedia: Psychological pricing" aria-label="Источник 6: Wikipedia: Psychological pricing">[6]</a></span>.

Точное происхождение традиции неясно, хотя известно, что она возникла в конце XIX века. В 1979 году Скот Моррис связал её с газетой Chicago Daily News, которую в 1875 году запустили по центу за выпуск. Но колумнист Сесил Адамс проверил архивы газеты: цены на 9 оставались редкими и в 1880-х, а массово разошлись только в 1920-е, нередко на .95<span class="ref-run"><a class="ref" href="https://en.wikipedia.org/wiki/Psychological_pricing" data-tip="Wikipedia: Psychological pricing" aria-label="Источник 6: Wikipedia: Psychological pricing">[6]</a></span>.

Другая гипотеза объясняет дробные цены вроде 49 и 99 центов (или 45 и 95 центов) контролем над кассирами: чтобы выдать сдачу, продавцу приходилось открывать кассу и фиксировать продажу<span class="ref-run"><a class="ref" href="https://en.wikipedia.org/wiki/Psychological_pricing" data-tip="Wikipedia: Psychological pricing" aria-label="Источник 6: Wikipedia: Psychological pricing">[6]</a></span>. Какая именно причина запустила моду в 1920-е, из доступных источников не следует.

На вопрос из заголовка ответ выходит приземлённым: девятки всё ещё работают на больших реальных потоках, потому что внимание тормозит на первой цифре. Алгоритм Lyft пропустил ступеньку из-за заложенной в модель плавной кривой. При этом эффект зависит от контекста: рядом с пометкой о распродаже он слабеет, а в небольшом онлайн-опыте без сравнения товаров легко теряется в шуме.
