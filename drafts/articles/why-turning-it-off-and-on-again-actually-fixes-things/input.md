# Почему совет «выключи и включи снова» реально чинит технику?

- Секция: `dev`
- Миф (`myth: true`): `нет`

## Ключевые факты из поиска
- Jim Gray (1985, Tandem TR 85.7) broke down outages and explained transient 'soft' Heisenbugs cleared by restart.
- Huang et al. (1995) formalized software rejuvenation.
- Candea & Fox (2003, 2004) introduced crash-only software and microreboots (<600 ms vs 52 s full restart).
- Schroeder et al. (2009) measured Google DRAM errors (25,000-70,000 FIT/Mbit, >8% DIMMs/year).
- CMOS parasitic thyristor latch-up requires power cycling to clear (TI SCAA124; Pandey et al., 2024).

## Источники
- [1] George Candea and Armando Fox (2003) — Crash-Only Software (Proceedings of the 9th Workshop on Hot Topics in Operating Systems, USENIX Association) — https://www.usenix.org/events/hotos03/tech/full_papers/candea/candea.pdf
- [2] George Candea, Shinichi Kawamoto, Yuichi Fujiki, Greg Friedman, and Armando Fox (2004) — Microreboot — A Technique for Cheap Recovery (Proceedings of the 6th Symposium on Operating Systems Design and Implementation, USENIX Association) — https://www.usenix.org/legacy/events/osdi04/tech/full_papers/candea/candea.pdf
- [3] Bianca Schroeder, Eduardo Pinheiro, and Wolf-Dietrich Weber (2009) — DRAM Errors in the Wild: A Large-Scale Field Study (ACM SIGMETRICS Conference on Measurement and Modeling of Computer Systems) — https://www.cs.toronto.edu/~bianca/papers/sigmetrics09.pdf
- [4] Texas Instruments (2015) — Latch-Up White Paper (SCAA124) — https://www.ti.com/lit/wp/scaa124/scaa124.pdf
- [5] Ishan Pandey, Kinshuk Gupta, Vinod Kumar, A. R. Khan, and Sandhya V. Kamat (2024) — A Novel MOSFET based Single Event Latchup Detection, Current Limiting & Self Power Cycling circuit for Spacecraft systems (arXiv:2409.17056) — https://arxiv.org/abs/2409.17056
- [6] Heisenbug — transient software defects and restart behavior — https://en.wikipedia.org/wiki/Heisenbug
- [7] Software aging and rejuvenation — overview — https://en.wikipedia.org/wiki/Software_aging
