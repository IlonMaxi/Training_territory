# Набор обычных, сложных и негативных входов (ЛР 11)

Ниже приведены 18 контрольных сценариев для минимального модуля ИИ-навигатора Training Territory (`POST /intent`, кроме последнего сценария проверки маршрутизации). Фактическое поведение снято автоматическим прогоном `python -m navigator_lab.lab11 run` с запущенного локального HTTP-сервера и сохранено без сокращений в `../results/lab11/api_examples.json` (SHA-256/16 `92cadc6decd8d774`, модель `word_tfidf_nearest_query` v1.0, данные `60d80a7acb7eb7fa`, конфигурация `269169cc30ae2efa`).

## Результаты проверки входов

| Случай | Вход | Ожидаемое поведение | Фактическое поведение | Основание |
|---|---|---|---|---|
| `normal_client` | `{"text": "цена абонемента", "role": "client"}` | `200`, `status: "ok"`, кнопка `subscription` | `200`, `status: "ok"`, `subscription` (`Q184`, `score=0.707107`) | Нормальный пользовательский сценарий |
| `multi_suggestions` | `{"text": "когда следующая тренировка", "role": "client"}` | `200`, `status: "ok"`, до 3 разных разделов, ничья по `query_id` | `200`, `status: "ok"`, `schedule` (`Q078`, `0.427076`), `subscription` (`Q185`, `0.427076`), `workout` (`Q295`, `0.36175`) | R3 (три кнопки) и правило разрешения равных оценок |
| `role_filter_partial` | `{"text": "прогресс клиентов", "role": "client"}` | `200`, `status: "ok"`, `clients` скрыт для клиента, остаётся `progress` | `200`, `status: "ok"`, `progress` (`Q064`, `score=0.507783`), `clients` исключён | R4 и фильтрация по роли до отсечения топ-`k` |
| `role_trainer_allowed` | `{"text": "клиенты", "role": "trainer"}` | `200`, `status: "ok"`, кнопка `clients` для тренера | `200`, `status: "ok"`, `clients` (`Q308`, `score=1.0`, `/Profile?menu=clients`) | R4 (доступ тренера к разделу клиентов) |
| `role_blocked_fallback` | `{"text": "клиенты", "role": "client"}` | `200`, `status: "fallback"`, пустой список, `manual_menu` | `200`, `status: "fallback"`, `suggestions: []`, `fallback_action: "manual_menu"` | Все совпадения недоступны роли `client` |
| `off_topic` | `{"text": "погода завтра", "role": "client"}` | `200`, `status: "off_topic"`, пустой список, `manual_menu` | `200`, `status: "off_topic"`, `suggestions: []`, `fallback_action: "manual_menu"` | R2 (посторонний запрос, первый сосед `other`) |
| `word_form_no_match` | `{"text": "абонемент", "role": "client"}` | `200`, `status: "no_match"`, пустой список, `manual_menu` | `200`, `status: "no_match"`, `suggestions: []`, `fallback_action: "manual_menu"` | Известная граница словесного TF-IDF (в `train` только «абонемента») |
| `english_no_match` | `{"text": "my schedule", "role": "client"}` | `200`, `status: "no_match"`, пустой список, `manual_menu` | `200`, `status: "no_match"`, `suggestions: []`, `fallback_action: "manual_menu"` | Неизвестный для словаря язык |
| `punctuation_no_match` | `{"text": "?!...", "role": "client"}` | `200`, `status: "no_match"`, пустой список, `manual_menu` | `200`, `status: "no_match"`, `suggestions: []`, `fallback_action: "manual_menu"` | Длина 5 симв. валидна, но буквенно-цифровых токенов нет |
| `empty_query` | `{"text": "   "}` | `400`, `error: "empty_query"` | `400`, `error: "empty_query"` | Контракт: пустой ввод после `strip()` |
| `query_too_long` | `{"text": "а" * 501}` | `400`, `error: "query_too_long"` | `400`, `error: "query_too_long"` | Контракт: лимит `max_query_chars = 500` из ЛР 10 |
| `bad_type` | `{"text": 42}` | `400`, `error: "text_must_be_string"` | `400`, `error: "text_must_be_string"` | Контракт: неверный тип поля `text` |
| `invalid_role` | `{"text": "расписание", "role": "admin"}` | `400`, `error: "invalid_role"` | `400`, `error: "invalid_role"` | Контракт: допустимы только роли `client` и `trainer` |
| `unknown_fields` | `{"query": "расписание"}` | `400`, `error: "unknown_fields"` | `400`, `error: "unknown_fields"` | Контракт: запрет незадекларированных полей |
| `array_root` | `["расписание"]` | `400`, `error: "object_required"` | `400`, `error: "object_required"` | Контракт: корень JSON должен быть объектом |
| `invalid_json` | сырое тело `{"text": "расписание"` | `400`, `error: "invalid_json"` | `400`, `error: "invalid_json"` | Контракт: синтаксическая ошибка JSON |
| `payload_too_large` | сырое тело > `4096` байт (`4212` байт) | `400`, `error: "payload_too_large"` | `400`, `error: "payload_too_large"` | Контракт: лимит тела `max_body_bytes = 4096` |
| `unknown_path` | `POST /unknown` с `{"text": "расписание"}` | `404`, `error: "not_found"` | `404`, `error: "not_found"` | Маршрутизация HTTP-сервера |

Примечание к сокращению в таблице: в строках `query_too_long` и `payload_too_large` повторяющиеся символы показаны формулой длины (`501` символ и `4212` байт); в машиночитаемом файле `../results/lab11/api_examples.json` входные строки и ответы сохранены полностью без обрезки.

## Что проверяет набор `unittest`

Команда `python -m unittest navigator_lab.lab11.tests -v` из папки `ml_service` выполняет 8 тестовых методов (плюс 24 теста предыдущих ЛР в `navigator_lab.tests`):

1. Размеры фиксированного разбиения (`193 / 63 / 58`), SHA-256 набора `intents_clean_v2.csv` (`60d80a7acb7eb7fa`) и полную неизменность словаря и весов IDF при замене текстов в `validation` и `test`.
2. Точное совпадение ранжирования и косинусных оценок с `NearestQueryBaseline` из ЛР 7 на всех 63 запросах `validation`, разрешение ничьих по `query_id` и флаг обратной связи `human_decision_required = true`.
3. Разделение успешных статусов `ok`, `off_topic` и `no_match` с переключением `fallback_action` на `"manual_menu"`.
4. Ролевой фильтр допуска (`clients` только у `trainer`, `nutrition` только у `client`, статус `fallback` при блокировке всех найденных разделов и ролевые маршруты `/ClientPage#schedule` и `/TrainerPage#schedule`).
5. Отсутствие секретов в `config.json`, изменение `config_hash` при смене `k` и граничное значение длины `500` символов.
6. Негативные входы, коды HTTP `400 / 404 / 405`, некорректную UTF-8 последовательность и все 18 сценариев через реальный локальный HTTP-сервер.

Эти модульные и контрактные проверки подтверждают корректность интерфейса, детерминированность и защиту от невалидного ввода, но не заменяют пользовательскую проверку сценария с кнопками и итоговую оценку на отложенном `test`.
