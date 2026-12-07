# Сценарий показа Alpha-демонстратора (ЛР 13)

## 1. Пользовательская история и конечное полезное действие

Поскольку ЛР 3 выполнялась на учебном наборе качества вина, а начиная с ЛР 5 проект переведён на ИИ-навигатор Training Territory (см. `settings.md`), ключевая пользовательская история взята из проектного плана Задания 1 (разделы 1, 4.2 и 9):

- **Роль:** клиент веб-платформы (`client`).
- **Исходный запрос:** короткая русскоязычная формулировка про подписку - `«абонемент»` (в нормальном режиме со словарём) и `«цена абонемента»` (в резервном режиме без словаря).
- **Полезное конечное действие:** клиент видит карточку раздела **«Подписка и оплата»** (`subscription`) с источником (`Q184 «срок абонемента»`), статусом допуска (`record_status = "verified"`) и основанием подбора (`selection_basis`), подтверждает выбор кликом через `POST /feedback` (`action = "select"`), получает целевой маршрут `/Profile?menu=subscription` и подтверждение записи события в журнал (`status = "recorded"`, `model_updated = false`).

Переход без подтверждения человека (`human_decision_required = true`) и публикация/изменение данных корпуса в границы alpha-версии не входят.

![Схема сквозного сценария Alpha-демонстратора](alpha_flow.png)

## 2. Последовательность действий и ожидаемые статусы

1. Запустить локальный Alpha API и проверить `GET /health` -> `HTTP 200`, `status = "ok"`, `mode = "normal"`, `lexicon_available = true`, `index_scope = "train_only"`.
2. Отправить `POST /intent` с `{"text": "абонемент", "role": "client"}` -> `HTTP 200`, `status = "ok"`, карточка `subscription` (`Q184`), `record_status = "verified"`, `selection_basis = "lexicon_normalized"`, `source = "navigator_lab/data/intents_clean_v2.csv#train"`.
3. Подтвердить выбор `subscription` (`Q184`) через `POST /feedback` с `action = "select"` и `actor_role = "client"` -> `HTTP 200`, `status = "recorded"`, `event_id = "fb-0001"`, `ui_next_step = "/Profile?menu=subscription"`, `model_updated = false`.
4. Отправить пустую строку `{"text": "   ", "role": "client"}` -> `HTTP 400`, `status = "error"`, `error = "empty_query"` (модель не вызывается).
5. Отправить запрос на другом языке `{"text": "my subscription", "role": "client"}` -> `HTTP 200`, `status = "no_match"`, пустой список `suggestions = []`, `fallback_action = "manual_menu"`.
6. Отправить посторонний запрос `{"text": "погода завтра", "role": "client"}` -> `HTTP 200`, `status = "off_topic"`, `suggestions = []`, `fallback_action = "manual_menu"` (защитное правило `R2`).
7. Переключиться на контролируемый резервный режим (`--simulate-failure`, имитация отказа словаря `lexicon_v1.json`) и проверить `GET /health` -> `HTTP 200`, `mode = "fallback"`, `lexicon_available = false`.
8. Повторить синонимический запрос `{"text": "абонемент", "role": "client"}` в резервном режиме -> `HTTP 200`, `status = "fallback"`, `fallback_mode = "manual_menu_only"`, `suggestions = []`, `fallback_action = "manual_menu"` (отличие деградации от обычного `no_match`).
9. Отправить запрос с точным словом корпуса `{"text": "цена абонемента", "role": "client"}` в резервном режиме -> `HTTP 200`, `status = "fallback"`, `fallback_mode = "literal_tfidf_only"`, сохранённый полезный результат `subscription` (`Q184`, `exact_train_words`, `score = 0.707107`).
10. Подтвердить выбор `subscription` (`Q184`) через `POST /feedback` -> `HTTP 200`, `status = "recorded"`, `event_id = "fb-0002"`, `ui_next_step = "/Profile?menu=subscription"`, `model_updated = false`.

Режим ожидания в локальном API соответствует синхронному ожиданию HTTP-ответа (время ответа каждого шага фиксируется в `walkthrough.json`); в качестве необязательного расширения сверх минимальных требований МУ добавлена локальная веб-панель (`ui.py`, `GET /`), отображающая индикатор ожидания на время `fetch()`.

## 3. Фактический протокол прогона (`results/lab13/walkthrough.json`)

| Шаг | Режим | Путь | HTTP | Фактический ответ |
|---|---|---|---|---|
| 1. Проверка готовности | `normal` | `GET /health` | `200` | `ok`: `mode=normal`, `train=193`, `data=60d80a7acb7eb7fa` |
| 2. Поиск по словарю (`«абонемент»`) | `normal` | `POST /intent` | `200` | `ok`: `subscription` (`Q184`, `verified`, `lexicon_normalized`) |
| 3. Подтверждение выбора (`select`) | `normal` | `POST /feedback` | `200` | `recorded`: `fb-0001`, `/Profile?menu=subscription`, `model_updated=false` |
| 4. Пустой запрос (`"   "`) | `normal` | `POST /intent` | `400` | `error`: `empty_query` |
| 5. Другой язык (`«my subscription»`) | `normal` | `POST /intent` | `200` | `no_match`: `[]`, `fallback_action=manual_menu` |
| 6. Посторонний запрос (`«погода завтра»`) | `normal` | `POST /intent` | `200` | `off_topic`: `[]`, `fallback_action=manual_menu` |
| 7. Проверка резерва (`/health`) | `fallback` | `GET /health` | `200` | `ok`: `mode=fallback`, `lexicon_available=false` |
| 8. Синоним без словаря (`«абонемент»`) | `fallback` | `POST /intent` | `200` | `fallback` (`manual_menu_only`): `[]`, `manual_menu` |
| 9. Буквальный запрос (`«цена абонемента»`) | `fallback` | `POST /intent` | `200` | `fallback` (`literal_tfidf_only`): `subscription` (`Q184`, `exact_train_words`) |
| 10. Подтверждение в резерве (`select`) | `fallback` | `POST /feedback` | `200` | `recorded`: `fb-0002`, `/Profile?menu=subscription`, `model_updated=false` |

## 4. Данные демонстрации и разделение с независимой оценкой

- В демонстрации используются только разрешённые учебные фразы из корпуса `navigator_lab/data/intents_clean_v2.csv` (`60d80a7acb7eb7fa`, разметка `annotations_v2.csv`, `6a87b4a2b6b32175`) и обезличенные запросы без персональных данных и секретов.
- Индекс Alpha API строится строго на обучающем срезе `train` (`193` фразы, `index_scope = "train_only"`), без объединения с `validation` или `test`.
- Независимые метрики качества получены отдельно на отложенном срезе `validation` (`63` фразы, ЛР 7 - ЛР 9): словесный TF-IDF `macro-F1 = 0,425`, `accuracy = 0,460`, ошибки на `other = 2/8`, попадание в топ-3 `39/55`; срез `test` (`58` фраз) не используется. Интерактивные запросы из настоящего прогона проверяют переходы и состояния alpha-версии и не сопоставляются с метриками на `validation` как равный эксперимент.
