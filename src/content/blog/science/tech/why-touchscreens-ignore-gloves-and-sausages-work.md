---
title: "Почему экран смартфона игнорирует перчатку, но срабатывает от сосиски?"
date: 2026-12-26T19:59:00Z
draft: false
quality_read: 7.5
quality_share: 7.17
quality_status: diagnostic
quality_checked_at: "2026-12-26T20:29:49Z"
---

Зимой на остановке звонит телефон. Ты жмёшь по кнопке в шерстяной перчатке, давишь сильнее, а экран молчит. Стоит стянуть перчатку, и вызов проходит сразу, хотя магазинная сосиска сработала бы точно так же.

Сенсор ловит сбой слабого электрического поля у стекла и обходится без датчика нажима. Сухая шерсть с воздухом прячет кожу, а влажная солёная сосиска проводит ток почти как палец.

## Что спрятано под стеклом?

Под защитным стеклом работают две отдельные сетки электродов: передающие линии (TX) и приёмные (RX)<span class="ref-run"><a class="ref" href="https://software-dl.ti.com/msp430/msp430_public_sw/mcu/msp430/CapTIvate_Design_Center/latest/exports/docs/users_guide/html/CapTIvate_Technology_Guide_html/markdown/ch_basics.html" data-tip="Texas Instruments: CapTIvate Technology Guide (Basics)" aria-label="Источник 1: Texas Instruments: CapTIvate Technology Guide (Basics)">[1]</a></span>. Их делают прозрачными, обычно из оксида индия-олова<span class="ref-run"><a class="ref" href="https://software-dl.ti.com/msp430/msp430_public_sw/mcu/msp430/CapTIvate_Design_Center/latest/exports/docs/users_guide/html/CapTIvate_Technology_Guide_html/markdown/ch_design_guide.html" data-tip="Texas Instruments: CapTIvate Technology Guide (Design Guide)" aria-label="Источник 2: Texas Instruments: CapTIvate Technology Guide (Design Guide)">[2]</a></span>. На каждом пересечении возникает взаимная ёмкость: пара проводников удерживает заряд через электрическое поле.

Похоже на радиоприёмник, который сбивается, когда подносишь ладонь, не касаясь корпуса. Тело человека проводит ток и связано с землёй, поэтому палец над экраном уводит часть поля между TX и RX<span class="ref-run"><a class="ref" href="https://software-dl.ti.com/msp430/msp430_public_sw/mcu/msp430/CapTIvate_Design_Center/latest/exports/docs/users_guide/html/CapTIvate_Technology_Guide_html/markdown/ch_basics.html" data-tip="Texas Instruments: CapTIvate Technology Guide (Basics)" aria-label="Источник 1: Texas Instruments: CapTIvate Technology Guide (Basics)">[1]</a></span>. Взаимная ёмкость узла падает обычно меньше чем на 1 пикофараду (крошечную долю заряда).

## При чём тут толщина перчатки и вода

Защитное стекло и перчатка лежат поверх сетки TX и RX, между электродами и пальцем<span class="ref-run"><a class="ref" href="https://software-dl.ti.com/msp430/msp430_public_sw/mcu/msp430/CapTIvate_Design_Center/latest/exports/docs/users_guide/html/CapTIvate_Technology_Guide_html/markdown/ch_design_guide.html" data-tip="Texas Instruments: CapTIvate Technology Guide (Design Guide)" aria-label="Источник 2: Texas Instruments: CapTIvate Technology Guide (Design Guide)">[2]</a></span>. На чувствительность влияют две вещи: толщина преграды (ёмкость падает обратно пропорционально расстоянию) и диэлектрическая проницаемость, то есть способность материала пропускать электрическое поле.

По данным Texas Instruments, у воздуха проницаемость равна 1.0, у тканевых и утеплённых перчаток меньше 2, у кожаных и пластиковых от 2 до 4, а у стекла около 8<span class="ref-run"><a class="ref" href="https://software-dl.ti.com/msp430/msp430_public_sw/mcu/msp430/CapTIvate_Design_Center/latest/exports/docs/users_guide/html/CapTIvate_Technology_Guide_html/markdown/ch_design_guide.html" data-tip="Texas Instruments: CapTIvate Technology Guide (Design Guide)" aria-label="Источник 2: Texas Instruments: CapTIvate Technology Guide (Design Guide)">[2]</a></span>. Воздух гасит поле особенно сильно: зазор в 1 миллиметр без влаги ослабляет сигнал примерно так же, как 8 миллиметров стекла. Сухая шерсть и утолщает слой, и прячет воздух.

У воды другая физика. В 1956 году К. Г. Малмберг и А. А. Мариотт измерили в Национальном бюро стандартов США: на низких частотах при 25 градусах Цельсия диэлектрическая проницаемость воды составила 78.3<span class="ref-run"><a class="ref" href="https://nvlpubs.nist.gov/nistpubs/jres/56/jresv56n1p1_A1b.pdf" data-tip="Malmberg, Maryott (1956): NBS, Dielectric Constant of Water" aria-label="Источник 3: Malmberg, Maryott (1956): NBS, Dielectric Constant of Water">[3]</a></span>. Влажная кожа и сосиска ещё и проводят ток благодаря солям, поэтому в голой руке уводят часть поля экрана<span class="ref-run"><a class="ref" href="https://software-dl.ti.com/msp430/msp430_public_sw/mcu/msp430/CapTIvate_Design_Center/latest/exports/docs/users_guide/html/CapTIvate_Technology_Guide_html/markdown/ch_basics.html" data-tip="Texas Instruments: CapTIvate Technology Guide (Basics)" aria-label="Источник 1: Texas Instruments: CapTIvate Technology Guide (Basics)">[1]</a></span>.

## Почему старые экраны слушались стилуса?

В 1965 году инженер Эрик Артур Джонсон зафиксировал идею (патент США вышел в 1969 году): прозрачная панель перед экраном старого кинескопа замечала палец по сдвигу ёмкости порядка пикофарад или по сопротивлению кожи<span class="ref-run"><a class="ref" href="https://patents.google.com/patent/US3482241A/en" data-tip="US Patent 3,482,241: E. A. Johnson (1965/1969)" aria-label="Источник 4: US Patent 3,482,241: E. A. Johnson (1965/1969)">[4]</a></span>.

Но старые телефоны часто брали резистивный сенсор. По обзору Абдула Хакима Анвера с соавторами (2022), там два электрода разделяет слабо проводящая прослойка, и лёгкий нажим меняет сопротивление. Такой экран слушается пальца и обычного стилуса<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC9229189/" data-tip="Anwer et al. (2022): Sensors, PMC9229189" aria-label="Источник 5: Anwer et al. (2022): Sensors, PMC9229189">[5]</a></span>.

Ёмкостная сетка опрашивает каждое пересечение по отдельности, поэтому за один скан ловит сразу несколько пальцев<span class="ref-run"><a class="ref" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC9229189/" data-tip="Anwer et al. (2022): Sensors, PMC9229189" aria-label="Источник 5: Anwer et al. (2022): Sensors, PMC9229189">[5]</a></span>. Ради мультитача производители выбрали её, а расплачиваемся за это зимой.

## Когда спасает серебро, а когда еда

В заявке 2010 года (патент выдан в 2013 году) Кэрол Энн Азиаги описала вязаные перчатки из шерсти или акрила: в кончики большого и указательного пальцев вплетают посеребрённый нейлон, соединяя кожу со стеклом. Цельную проволоку из меди, золота или серебра заявительница считает неудачной, потому что та дороже и может царапать экран<span class="ref-run"><a class="ref" href="https://patents.google.com/patent/US8528117B2/en" data-tip="US Patent 8,528,117: C. A. Asiaghi (2010/2013)" aria-label="Источник 6: US Patent 8,528,117: C. A. Asiaghi (2010/2013)">[6]</a></span>.

В Южной Корее зимой 2010 года обошлись проще. Владельцы iPhone жали на стекло закусочными сосисками Maxbon, а блогер CNET купил в соседнем магазине сосиску длиной около пяти сантиметров, и та сработала. Один пользователь сыграл двумя сосисками в музыкальную игру, другой посоветовал кожуру мандарина<span class="ref-run"><a class="ref" href="https://zdnet.co.kr/view/?no=20100212163345" data-tip="ZDNet Korea (2010): iPhone и сосиски" aria-label="Источник 7: ZDNet Korea (2010): iPhone и сосиски">[7]</a></span>.

Газета New York Press написала, что продажи Maxbon подскочили на 40 процентов. Журналист ZDNet Korea сразу уточнил: продажи выросли, но никто не доказал, что помогли именно айфоны. А в одном из технологических блогов главным минусом такого зимнего стилуса назвали запах сосиски на руках и экране<span class="ref-run"><a class="ref" href="https://zdnet.co.kr/view/?no=20100212163345" data-tip="ZDNet Korea (2010): iPhone и сосиски" aria-label="Источник 7: ZDNet Korea (2010): iPhone и сосиски">[7]</a></span>.
