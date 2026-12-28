# Почему полоса загрузки почти всегда врёт и зависает на 99%?

Секция: dev
Миф: нет

## Ключевые факты

- The first graphical progress bar in computing appeared in Mitchell Model's 1979 PhD thesis; Brad A. Myers formalized percent-done progress indicators at ACM CHI 1985 (ACM SIGCHI Bulletin, volume 16, issue 4, pages 11–17), finding in a database task with 48 students that 86% preferred having a progress bar because it reduced anxiety and made waiting feel shorter.
- Jakob Nielsen's 1993 response-time limits (from Usability Engineering) define 0.1 second as feeling instantaneous, 1.0 second as preserving uninterrupted flow of thought, and 10 seconds as the attention threshold beyond which software must display continuous progress feedback.
- Chris Harrison, Brian Amento, Stacey Kuznetsov, and Robert M. Bell (ACM UIST 2007) explained that real bottlenecks in CPU, disk I/O, and bandwidth force progress bars into non-linear pauses and jumps; users preferred accelerating bars and strongly disliked pauses near the end.
- Chris Harrison, Zhiquan Yeo, and Scott E. Hudson (ACM CHI 2010) showed that adding animated ribbing moving backward in a decelerating pattern reduced perceived waiting duration by 11% compared with a standard solid bar of the same real length.
- Mounia Ziat, Wafa Saoud, Sonja Prychitko, Philip Servos, and Simon Grondin (2022, Scientific Reports, PMC9213475) held physical speed and distance constant over 3, 4, and 5 second intervals and found that more small progression steps led people to underestimate duration, whereas fewer large steps dilated perceived time.
- Qihan Wang, Xinyue Kang, and Pei-Luen Patrick Rau (2022, arXiv:2211.13909) used adaptive Bayesian psychophysics and eye tracking across 40 trials per non-constant 5-second bar and found that constant and slow-to-fast bars felt faster because the final segment disproportionately anchors perceived duration; Benomar et al. (2025, arXiv:2509.19662) formalize scheduling under uncertain, noisy, or adversarial progress-bar estimates when true job lengths are unknown.

## Источники

- [1] Chris Harrison, Brian Amento, Stacey Kuznetsov, and Robert M. Bell (2007) — Rethinking the Progress Bar (ACM Symposium on User Interface Software and Technology, pages 115–118) — https://www.chrisharrison.net/index.php/Research/RethinkingProgressBar
  Documents why CPU, disk, and bandwidth bottlenecks force non-linear progress bars, and shows that users prefer accelerating progress and penalize pauses near completion.
- [2] Chris Harrison, Zhiquan Yeo, and Scott E. Hudson (2010) — Faster Progress Bars: Manipulating Perceived Duration with Visual Augmentations (ACM Conference on Human Factors in Computing Systems) — https://www.chrisharrison.net/projects/progressbars2/ProgressBarsHarrison.pdf
  Reports the controlled perceptual-equilibrium experiment where animated ribbing moving backward in a decelerating manner reduced perceived duration by 11% versus a solid progress bar.
- [3] Mounia Ziat, Wafa Saoud, Sonja Prychitko, Philip Servos, and Simon Grondin (2022) — Malleability of time through progress bars and throbbers (Scientific Reports, volume 12, article 10400, PMID 35729219, PMCID PMC9213475) — https://pmc.ncbi.nlm.nih.gov/articles/PMC9213475/
  Open-access experiment testing 3, 4, and 5 second intervals with constant real speed and distance: many small steps caused time underestimation while fewer large steps dilated perceived wait time.
- [4] Qihan Wang, Xinyue Kang, and Pei-Luen Patrick Rau (2022) — The Magic of Slow-to-Fast and Constant: Evaluating Time Perception of Progress Bars by Bayesian Model (arXiv:2211.13909) — https://arxiv.org/abs/2211.13909
  Measures the point of subjective equality for non-constant 5-second bars with eye tracking, showing constant and slow-to-fast bars feel faster due to anchoring on the final segment.
- [5] Ziyad Benomar, Romain Cosson, Alexander Lindermayr, and Jens Schlöter (2025) — Non-Clairvoyant Scheduling with Progress Bars (arXiv:2509.19662) — https://arxiv.org/abs/2509.19662
  Theoretical computer science model of progress bars as noisy, adversarial, or stochastic completion-fraction estimates when true job running times are unknown beforehand.
- [6] Katie Sherwin (2014) — Progress Indicators Make a Slow System Less Insufferable (Nielsen Norman Group) — https://www.nngroup.com/articles/progress-indicators/
  Explains UX evidence that dynamic progress indicators reduce user uncertainty and increase willingness to wait compared with static screens, and recommends determinate bars for long waits.
- [7] Jakob Nielsen (1993) — Response Times: The 3 Important Limits (Nielsen Norman Group, from Usability Engineering) — https://www.nngroup.com/articles/response-times-3-important-limits/
  Establishes the classic 0.1-second, 1.0-second, and 10-second human perceptual thresholds dictating when feedback and percent-done progress indicators are needed.
- [8] Wikipedia — Progress bar (Overview article) — https://en.wikipedia.org/wiki/Progress_bar
  Complementary historical overview covering Gantt charts (1896, Karol Adamiecki and Henry Gantt), Mitchell Model's 1979 PhD thesis, Brad A. Myers' 1985 CHI paper, and determinate versus indeterminate indicators.
