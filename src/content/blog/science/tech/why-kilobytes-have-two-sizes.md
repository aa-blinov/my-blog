---
title: "Почему у килобайта два размера?"
date: 2026-12-10T10:00:00Z
draft: false
quality_read: 7.0
quality_share: 5.33
quality_status: diagnostic
quality_checked_at: "2026-12-10T19:35:00Z"
---

Файл размером ровно 1024 байта в двух программах может показать 1 KiB и 1.02 kB. Программы по-разному переводят одно и то же количество байтов в килобайты и округляют результат.

В метрической системе килобайт это 1000 байт. В старой компьютерной традиции под килобайтом часто понимали 1024 байта. Для второго значения теперь есть отдельное имя: кибибайт, KiB<span class="ref-run"><a class="ref" href="https://physics.nist.gov/cuu/Units/binary.html" data-tip="NIST, десятичные и двоичные приставки" aria-label="Источник 1: NIST, десятичные и двоичные приставки">[1]</a></span><span class="ref-run"><a class="ref" href="https://man7.org/linux/man-pages/man7/units.7.html" data-tip="Linux man-pages, десятичные и двоичные приставки" aria-label="Источник 2: Linux man-pages, десятичные и двоичные приставки">[2]</a></span>.

## Почему 1024 стали называть кило

Национальный институт стандартов и технологий США (NIST) описывает историю так: компьютерные специалисты начали использовать приставку «кило» для обозначения 1024. NIST связывает этот выбор с тем, что 1024 почти равно 1000. В первые десятилетия под килобайтом обычно понимали 1024 байта<span class="ref-run"><a class="ref" href="https://physics.nist.gov/cuu/Units/binary.html" data-tip="NIST, десятичные и двоичные приставки" aria-label="Источник 1: NIST, десятичные и двоичные приставки">[1]</a></span>.

Байт-адресуемая память это память, где у каждого байта есть свой адрес. Байт обычно состоит из восьми битов. Бит это один двоичный знак, ноль или единица.

Адрес тоже записан битами: по ним процессор понимает, к какому байту обратиться. Эта адресация объясняет, почему объёмы памяти удобно считать удвоением.<span class="ref-run"><a class="ref" href="https://web.eecs.utk.edu/~mbeck/classes/cs160/lectures/13_memory.pdf" data-tip="University of Tennessee, устройство основной памяти" aria-label="Источник 3: University of Tennessee, устройство основной памяти">[3]</a></span>

Один бит адреса даёт два варианта, два бита дают четыре, три бита восемь. Каждый следующий бит удваивает число вариантов.

Если ширина адреса составляет десять битов, он различает 1024 адреса. В байт-адресуемой памяти это позволяет обратиться к 1024 разным байтам<span class="ref-run"><a class="ref" href="https://web.eecs.utk.edu/~mbeck/classes/cs160/lectures/13_memory.pdf" data-tip="University of Tennessee, устройство основной памяти" aria-label="Источник 3: University of Tennessee, устройство основной памяти">[3]</a></span>.

Объёмы памяти и накопителей часто можно было получить последовательным удвоением. Например, 1024 байта получаются десятью удвоениями единицы. В компьютерных руководствах за такими объёмами закрепились названия «килобайт» и «мегабайт»: 1024 и 1048576 байт<span class="ref-run"><a class="ref" href="https://man7.org/linux/man-pages/man7/units.7.html" data-tip="Linux man-pages, десятичные и двоичные приставки" aria-label="Источник 2: Linux man-pages, десятичные и двоичные приставки">[2]</a></span>.

## Что изменилось в 1998 году

В декабре 1998 года Международная электротехническая комиссия ввела отдельные имена для двоичных величин. Кибибайт, KiB, получил имя от приставки «киби»<span class="ref-run"><a class="ref" href="https://physics.nist.gov/cuu/Units/binary.html" data-tip="NIST, десятичные и двоичные приставки" aria-label="Источник 1: NIST, десятичные и двоичные приставки">[1]</a></span><span class="ref-run"><a class="ref" href="https://man7.org/linux/man-pages/man7/units.7.html" data-tip="Linux man-pages, десятичные и двоичные приставки" aria-label="Источник 2: Linux man-pages, десятичные и двоичные приставки">[2]</a></span>.

## Как старая привычка попала в документацию

В 2006 году команда PowerShell опубликовала заметку «KB: 1024 vs 1000»<span class="ref-run"><a class="ref" href="https://devblogs.microsoft.com/powershell/kb-1024-vs-1000/" data-tip="Microsoft PowerShell Team, KB: 1024 vs 1000, 2006" aria-label="Источник 4: Microsoft PowerShell Team, KB: 1024 vs 1000, 2006">[4]</a></span>. В ней автор указал, что `1kb` означает 1024 и объяснил, что его аудирия использует KB в этом смысле. Запись `kb` неточна: строчное b обычно означает биты<span class="ref-run"><a class="ref" href="https://man7.org/linux/man-pages/man7/units.7.html" data-tip="Linux man-pages, десятичные и двоичные приставки" aria-label="Источник 2: Linux man-pages, десятичные и двоичные приставки">[2]</a></span>, но здесь речь о байтах. Это наблюдение автора, а не общее правило записи<span class="ref-run"><a class="ref" href="https://devblogs.microsoft.com/powershell/kb-1024-vs-1000/" data-tip="Microsoft PowerShell Team, KB: 1024 vs 1000, 2006" aria-label="Источник 4: Microsoft PowerShell Team, KB: 1024 vs 1000, 2006">[4]</a></span>.

## Почему два размера до сих пор видны

Старые обозначения сохранялись в документации и программах: менять их разом означало столкнуться с несовместимостью стандартов и уже работающих систем<span class="ref-run"><a class="ref" href="https://physics.nist.gov/cuu/Units/binary.html" data-tip="NIST, десятичные и двоичные приставки" aria-label="Источник 1: NIST, десятичные и двоичные приставки">[1]</a></span>. В документации Microsoft для Windows 10 сказано, что 1 KB означает 1000 байт, а функция StrFormatByteSizeA выдаёт размер по основанию 1000<span class="ref-run"><a class="ref" href="https://learn.microsoft.com/en-us/windows/win32/api/shlwapi/nf-shlwapi-strformatbytesizea" data-tip="Microsoft Learn, StrFormatByteSizeA и основание 10" aria-label="Источник 5: Microsoft Learn, StrFormatByteSizeA и основание 10">[5]</a></span>.

В GNU coreutils, стандартном наборе утилит Linux, обе системы доступны в одной программе: `ls -h` использует степени 1024, а `ls --si` степени 1000<span class="ref-run"><a class="ref" href="https://www.gnu.org/software/coreutils/manual/html_node/Block-size.html" data-tip="GNU coreutils, выбор основания размера блока" aria-label="Источник 6: GNU coreutils, выбор основания размера блока">[6]</a></span>.

Округление меняет только отображение, а не количество байтов. Библиотека file-size-humanizer показывает такой пересчёт: 1024 байта дают 1.02 kB в десятичном формате и 1 KiB в двоичном. В примере библиотеки десятичная подпись написана как KB, но стандартное обозначение здесь kB<span class="ref-run"><a class="ref" href="https://physics.nist.gov/cuu/Units/binary.html" data-tip="NIST, десятичные и двоичные приставки" aria-label="Источник 1: NIST, десятичные и двоичные приставки">[1]</a></span><span class="ref-run"><a class="ref" href="https://man7.org/linux/man-pages/man7/units.7.html" data-tip="Linux man-pages, десятичные и двоичные приставки" aria-label="Источник 2: Linux man-pages, десятичные и двоичные приставки">[2]</a></span><span class="ref-run"><a class="ref" href="https://raw.githubusercontent.com/BaseMax/file-size-humanizer/master/README.md" data-tip="BaseMax, пример десятичного форматирования размера" aria-label="Источник 7: BaseMax, пример десятичного форматирования размера">[7]</a></span>.

Разницу в записи создают выбор системы единиц<span class="ref-run"><a class="ref" href="https://www.gnu.org/software/coreutils/manual/html_node/Block-size.html" data-tip="GNU coreutils, выбор основания размера блока" aria-label="Источник 6: GNU coreutils, выбор основания размера блока">[6]</a></span> и округление<span class="ref-run"><a class="ref" href="https://raw.githubusercontent.com/BaseMax/file-size-humanizer/master/README.md" data-tip="BaseMax, пример десятичного форматирования размера" aria-label="Источник 7: BaseMax, пример десятичного форматирования размера">[7]</a></span>. Проверяйте единицу рядом с числом: kB обозначает десятичный килобайт, KiB двоичный. Если написано только KB, смотрите документацию программы. Старый компьютерный обычай пережил отдельный стандарт.
