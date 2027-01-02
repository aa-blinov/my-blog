export type DiagramId =
  | 'tropics-twilight'
  | 'back-flexion-load'
  | 'optical-hr-workout'
  | 'airplane-altitude-corridor';

export interface DiagramSpec {
  id: DiagramId;
  slug: string;
  label: string;
  title: string;
  lead: string;
  sourceNote: string;
  archiveTitle: string;
  beforeHeadingId?: string;
}

export const diagrams: Record<string, DiagramSpec> = {
  'science/physics/why-darkness-falls-so-fast-in-the-tropics': {
    id: 'tropics-twilight',
    slug: 'science/physics/why-darkness-falls-so-fast-in-the-tropics',
    label: 'Интерактивная схема',
    title: 'Почему угол заката меняет длину сумерек',
    lead: 'Подвигай ползунок широты и посмотри, как в день равноденствия солнце пересекает горизонт и три зоны сумерек. Пунктир показывает вертикальный путь на экваторе.',
    sourceNote: 'Расчёт для равноденствия: на 0° диск проходит горизонт за 127 с, гражданские сумерки (0..-6°) длятся около 24 мин, астрономические (0..-18°) около 72 мин (Cuadra 2023; USNO).',
    archiveTitle: 'Тропические сумерки и широта',
    beforeHeadingId: 'что-видят-фонари-и-телескопы',
  },
  'science/human-body/why-your-back-locks-bending-for-a-sock': {
    id: 'back-flexion-load',
    slug: 'science/human-body/why-your-back-locks-bending-for-a-sock',
    label: 'Интерактивная схема',
    title: 'Наклон за носком, рычаг и тонус поясницы',
    lead: 'Подвигай угол наклона и переключи состояние спины. На графике справа видно, как в здоровой пояснице около 50-55° мышцы затихают и вес держат связки, а при раздражении защита не гаснет.',
    sourceNote: 'Иллюстративная модель по мотивам исследований: фоновый тонус L5 5,7 против 7,7 мкВ (McGorry & Lin 2012), снижение расслабления при боли (Devecchi et al. 2025) и асимметрия кольца диска при скручивании (Šećerović et al. 2026).',
    archiveTitle: 'Наклон и спазм поясницы',
  },
  'science/tech/why-optical-heart-rate-sensors-fail-during-workouts': {
    id: 'optical-hr-workout',
    slug: 'science/tech/why-optical-heart-rate-sensors-fail-during-workouts',
    label: 'Интерактивная схема',
    title: 'Как шаг вмешивается в оптический сигнал пульса',
    lead: 'Потяни пульс и ритм шагов, чтобы увидеть, как к слабой волне крови примешивается тряска ремешка. На беге фотодиод легко принимает ритм шага за удары сердца.',
    sourceNote: 'Иллюстративная модель сигнала зелёного светодиода (~550 нм, Fine et al. 2021). В опыте Bent et al. (2020) средняя ошибка в движении выросла на 30% (7,2 -> 10,2 уд/мин).',
    archiveTitle: 'Оптический пульсометр и шаг',
    beforeHeadingId: 'правда-ли-что-часы-хуже-всего-работают-на-тёмной-коже',
  },
  'science/physics/why-airplanes-fly-at-ten-kilometers-where-people-cant-breathe': {
    id: 'airplane-altitude-corridor',
    slug: 'science/physics/why-airplanes-fly-at-ten-kilometers-where-people-cant-breathe',
    label: 'Интерактивная схема',
    title: 'Воздушная среда от взлёта до стратосферы',
    lead: 'Выбери высоту полёта по стандартной атмосфере. Выше воздух быстро разрежается, поэтому падает лобовое сопротивление, а салон держат не выше условных 2\u00a0438\u00a0м (8\u00a0000\u00a0фт).',
    sourceNote: 'Модель стандартной атмосферы ISA (Leishman, Embry-Riddle): на 0 км 1,225 кг/м³ и 101,3 кПа, на 10 км 0,41 кг/м³ и 26,4 кПа, на 11 км 0,36 кг/м³, 22,6 кПа и -56,5 °C. Предел давления в салоне 8 000 фт (2 438 м) по 14 CFR § 25.841.',
    archiveTitle: 'Эшелон и стандартная атмосфера',
    beforeHeadingId: 'как-организм-переживает-герметичный-салон',
  },
};

export const diagramList: DiagramSpec[] = Object.values(diagrams);
