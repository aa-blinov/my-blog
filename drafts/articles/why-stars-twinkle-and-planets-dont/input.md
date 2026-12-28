# Почему звёзды мерцают, а планеты светят ровно?

Секция: science/physics
Миф: нет

## Ключевые факты

- Мерцание звёзд (астрономическая сцинтилляция) возникает из-за турбулентности земной атмосферы: движущиеся слои воздуха с разной температурой, плотностью и показателем преломления искажают фронт волны, создавая на земле бегущие светлые и тёмные «тени» и флуктуации яркости (Osborn et al. 2015; Dravins et al. 1997).
- В модели колмогоровской турбулентности масштаб когерентности волнового фронта описывается параметром Фрида r0 (диаметр апертуры, на котором среднеквадратичная фазовая аберрация равна 1 радиану); r0 растёт с длиной волны как λ^(6/5) и на хороших астрономических площадках в видимом диапазоне (~500 нм) составляет порядка 10–20 см (Davies & Kasper 2012, arXiv:1201.5741).
- Звёзды из-за огромных расстояний ведут себя как точечные источники света: угловой диаметр Сириуса A составляет 5,89 ± 0,16 миллисекунды дуги (~0,0059″; Hanbury Brown, Davis & Allen 1974), а даже одного из крупнейших видимых гигантов, Бетельгейзе, — лишь 45,03 ± 0,12 миллисекунды дуги (~0,045″ в H-диапазоне; Haubois et al. 2009).
- Планеты гораздо ближе и образуют протяжённые диски в десятки угловых секунд: например, угловой диаметр Юпитера с Земли меняется от 30,5 до 50,1 секунды дуги (в среднем 46,9″ в противостоянии; NASA NSSDCA Jupiter Fact Sheet 2024) — на три порядка больше, чем у Бетельгейзе, поэтому флуктуации от разных точек диска усредняются.
- У горизонта мерцание усиливается и появляются вспышки разных цветов: с ростом зенитного угла атмосферная дисперсия разводит лучи разных длин волн в пространстве, поэтому они проходят сквозь немного разные турбулентные ячейки и сцинтиллируют некогерентно; у крупных телескопов (1–10 м) индекс «цветовой» сцинтилляции убывает пропорционально D^(-3) (Kornilov 2011; Dravins et al. 1997).
- Классическая формула Янга (1967) занижает медианный шум сцинтилляции на крупных обсерваториях вроде Ла-Пальмы и Параналя, поэтому Osborn et al. (2015) рекомендуют использовать реальные профили оптической турбулентности.
- Идею в реальном времени компенсировать атмосферные искажения с помощью датчика волнового фронта и деформируемого зеркала впервые предложил Horace W. Babcock в 1953 году; современная адаптивная оптика использует в том числе искусственные натриевые лазерные опорные звёзды (около 589 нм) (Babcock 1953; Davies & Kasper 2012).

## Источники

- [1] James Osborn, D. Föhring, V. S. Dhillon & R. W. Wilson (2015) — Atmospheric scintillation in astronomical photometry (Monthly Notices of the Royal Astronomical Society, 452(2):1707–1716, arXiv:1506.06921) — https://arxiv.org/abs/1506.06921
  Explains atmospheric scintillation noise from turbulent layers in ground-based astronomy and shows that Young's 1967 formula underestimates median scintillation noise at major observatories such as La Palma and Paranal compared with real turbulence profiles.
- [2] Victor Kornilov (2011) — How achromatic is the stellar scintillation on large telescopes? (Monthly Notices of the Royal Astronomical Society, 417(2):1105–1113, arXiv:1106.5516) — https://arxiv.org/abs/1106.5516
  Shows why twinkling exhibits color fluctuations: atmospheric dispersion away from zenith separates rays of different wavelengths so they sample different turbulence pockets, and proves colour scintillation scales as D^(-3) for 1–10 m telescopes.
- [3] Dainis Dravins, Lennart Lindegren, Eva Mezey & Andrew T. Young (1997) — Atmospheric Intensity Scintillation of Stars. II. Dependence on Optical Wavelength (Publications of the Astronomical Society of the Pacific, 109(736):725–737, bibcode 1997PASP..109..725D) — https://ui.adsabs.harvard.edu/abs/1997PASP..109..725D/abstract
  Landmark observational and theoretical study of chromatic decorrelation of scintillation ('flying shadows') and wavelength-dependent refraction across the optical spectrum.
- [4] Richard Davies & Markus Kasper (2012) — Adaptive Optics for Astronomy (Annual Review of Astronomy and Astrophysics, 50:305–351, arXiv:1201.5741) — https://arxiv.org/abs/1201.5741
  Authoritative review defining Kolmogorov turbulence, the Fried parameter r0 (1 rad rms phase aberration, scaling as lambda^(6/5), typically ~10–20 cm at 500 nm at good sites), and modern adaptive optics using sodium laser guide stars (~589 nm).
- [5] Horace W. Babcock (1953) — The Possibility of Compensating Astronomical Seeing (Publications of the Astronomical Society of the Pacific, 65(386):229, bibcode 1953PASP...65..229B) — https://ui.adsabs.harvard.edu/abs/1953PASP...65..229B/abstract
  Foundational paper proposing real-time compensation of atmospheric seeing with a wavefront sensor, fast feedback loop, and deformable mirror — the origin of adaptive optics.
- [6] R. Hanbury Brown, J. Davis & L. R. Allen (1974) — The Angular Diameters of 32 Stars (Monthly Notices of the Royal Astronomical Society, 167(1):121–136, bibcode 1974MNRAS.167..121H) — https://ui.adsabs.harvard.edu/abs/1974MNRAS.167..121H/abstract
  Directly measured the limb-darkened angular diameter of Sirius A as 5.89 ± 0.16 milliarcseconds (~0.0059 arcseconds) with the Narrabri Stellar Intensity Interferometer, quantifying how point-like even the brightest star is.
- [7] X. Haubois, G. Perrin, S. Lacour, T. Verhoelst, S. Meimon, L. Mugnier, E. Thiébaut, J. P. Berger, S. T. Ridgway, J. D. Monnier, R. Millan-Gabet & W. Traub (2009) — Imaging the spotty surface of Betelgeuse in the H band (Astronomy and Astrophysics, 508:923–932, arXiv:0910.4167) — https://arxiv.org/abs/0910.4167
  Interferometric measurement giving Betelgeuse a Rosseland angular diameter of 45.03 ± 0.12 milliarcseconds (~0.045 arcseconds) — showing that even a giant nearby supergiant remains far below 0.05 arcseconds.
- [8] David R. Williams / NASA Space Science Data Coordinated Archive (2024) — Jupiter Fact Sheet — https://nssdc.gsfc.nasa.gov/planetary/factsheet/jupiterfact.html
  Official NASA observational parameters confirming Jupiter's apparent angular diameter from Earth ranges from 30.5 to 50.1 arcseconds (mean 46.9 arcseconds at opposition), ~1,000 times wider than Betelgeuse.
