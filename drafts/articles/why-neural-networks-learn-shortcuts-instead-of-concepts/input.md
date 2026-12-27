# Сырьё

Тема или вопрос: Почему нейросети цепляются за случайные подсказки? (Shortcut learning / «эффект Умного Ганса» в машинном обучении.)

Мысль, которую хочет донести автор: Высокая точность на тестовом наборе не гарантирует, что модель усвоила смысл задачи. Оптимизация выбирает самое короткое и дешёвое правило, которое разделяет примеры в обучающей выборке: водяной знак в углу фото лошади, снег за волком, зелёную траву под коровой, тип рентгеновского аппарата в конкретной больнице, текстуру вместо формы или совпадение слов в паре предложений. Когда мир меняется и подсказка пропадает, точность резко падает.

Истории, цифры, имена, ссылки:
- Lapuschkin et al. (2019), Nature Communications / arXiv:1902.10178 — «Unmasking Clever Hans predictors and assessing what machines really learn» (эффект Умного Ганса, водяной знак / тег авторского права на снимках лошадей в PASCAL VOC 2007, метод SpRAy).
- Geirhos et al. (2020), Nature Machine Intelligence / arXiv:2004.07780 — «Shortcut learning in deep neural networks» (обобщение механизма: принцип кратчайшего пути, коровы на пляже, параллель с психологией и обучением).
- Ribeiro, Singh, Guestrin (2016), KDD 2016 / arXiv:1602.04938 — «Why Should I Trust You? Explaining the Predictions of Any Classifier» (LIME, классификатор волков и хаски, который опирается на снег на фоне).
- Beery, Van Horn, Perona (2018), ECCV 2018 / arXiv:1807.04975 — «Recognition in Terra Incognita» (камеры наблюдения Caltech Camera Traps, коровы в необычном окружении / падение точности на новых локациях).
- Zech et al. (2018), PLOS Medicine — «Variable generalization performance of a deep learning model to detect pneumonia in chest radiographs: A cross-sectional study» (пневмония на рентгенах из трёх больниц, металлические метки / переносные аппараты / разница в частоте болезни между клиниками).
- Geirhos et al. (2019), ICLR 2019 / arXiv:1811.12231 — «ImageNet-trained CNNs are biased towards texture; increasing shape bias improves accuracy and robustness» (конфликт формы и текстуры: кот с кожей слона, Stylized-ImageNet).
- McCoy, Pavlick, Linzen (2019), ACL 2019 — «Right for the Wrong Reasons: Diagnosing Syntactic Heuristics in Natural Language Inference» (датасет HANS, синтаксические эвристики перекрытия слов в NLP).

Что сознательно выброшено:
- Ковид-рентгены (DeGrave et al. 2021) — кейс Zech et al. 2018 (более 150 тыс. рентгенов, три больницы) уже закрывает медицину без дублирования одного сюжета.
- Общий разговор о «непрозрачности ИИ» и морали о том, «насколько опасен искусственный интеллект».
- Атаки с наклейками (adversarial patches) — в блоге уже есть отдельная статья `ai/why-adversarial-stickers-fool-computer-vision`.
- Подробности архитектур свёрточных сетей и математика обратного распространения ошибки.
