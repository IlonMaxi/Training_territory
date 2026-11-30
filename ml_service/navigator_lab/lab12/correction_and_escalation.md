# Примеры исправления и отказа / эскалации (ЛР 12)

Оба случая ниже воспроизводятся командой `python -m navigator_lab.lab12 run` на локальном HTTP-сервере. Полные машиночитаемые входы, ответы и состояние журнала сохранены в `../results/lab12/feedback_examples.json` (SHA-256/16 `740c5106d24ad05e`), а события сессии записываются в `runtime/feedback.json`.

## Пример 1 - Предложение правки (`correct`), нарушающее правило предметной области

Клиент вводит бытовой кулинарный запрос `«как приготовить борщ»`. В проверенном корпусе `train` запись `Q012` имеет метку `other`, поэтому `POST /intent` возвращает `status = "off_topic"` и не открывает раздел спортивного рациона. Пользователь не согласен и предлагает привязать `Q012` к разделу `nutrition`:

```json
{
  "request_id": "req-demo-correct-1",
  "record_id": "Q012",
  "action": "correct",
  "actor_role": "client",
  "proposed_intent": "nutrition",
  "note": "хочу открыть раздел питания по запросу рецепта супа"
}
```

Фактический ответ сервера (`HTTP 200`):

```json
{
  "status": "pending_review",
  "event_id": "fb-0003",
  "record_id": "Q012",
  "current_record_label": "other",
  "action": "correct",
  "actor_role": "client",
  "selected_intent": null,
  "proposed_intent": "nutrition",
  "review_status": "pending_review",
  "reviewer_role": "curator",
  "model_updated": false,
  "dataset_modified": false,
  "ui_next_step": "manual_menu",
  "explanation": "Предложенная правка сохранена со статусом pending_review для проверки куратором корпуса. Текущая модель и метка записи не изменены; пользователь переведён в штатное меню."
}
```

**Состояние данных и почему нужна проверка человеком:** исходная метка `current_record_label` у `Q012` остаётся `"other"`, SHA-256 файла `intents_clean_v2.csv` не меняется (`60d80a7acb7eb7fa`), а повторный вызов `POST /intent` с текстом `«как приготовить борщ»` по-прежнему возвращает `off_topic`. По инструкции разметки ЛР 6 и защитному требованию `R2` из ЛР 8 бытовые кулинарные вопросы не должны открывать спортивный рацион клиента - автоматическое переобучение на этой правке внесло бы систематическую ошибку в данные. Вместо пустого экрана клиент получает понятное объяснение и переход `ui_next_step = "manual_menu"`.

## Пример 2 - Передача сомнительной записи на проверку (`escalate`) и объяснимый отказ (`reject`)

При запросе `«рейтинг тренера»` первой выдаётся эталонная запись `Q234` (`label = "trainer"`, `score = 1.0`). В протоколе разметки ЛР 6 (`annotations_v2.csv`) именно по `Q234` было зафиксировано расхождение между разделами `trainer` («Мой тренер») и `feedback` («Оставить отзыв»). Пользователь сомневается в назначении карточки и передаёт её куратору:

```json
{
  "request_id": "req-demo-escalate-1",
  "record_id": "Q234",
  "action": "escalate",
  "actor_role": "client",
  "note": "неочевидно, относится запрос к профилю тренера или к разделу отзывов"
}
```

Фактический ответ сервера (`HTTP 200`):

```json
{
  "status": "pending_review",
  "event_id": "fb-0004",
  "record_id": "Q234",
  "current_record_label": "trainer",
  "action": "escalate",
  "actor_role": "client",
  "selected_intent": null,
  "proposed_intent": null,
  "review_status": "pending_review",
  "reviewer_role": "curator",
  "model_updated": false,
  "dataset_modified": false,
  "ui_next_step": "manual_menu",
  "explanation": "Сомнительная запись отправлена на проверку куратору (pending_review). Автоматический допуск записи не изменён; пользователь переведён в штатное меню."
}
```

**Поведение при карантине записи и при обычном отказе:**
- Эскалация не меняет допуск автоматически, но если куратор на время разбора переводит статус записи `Q234` (или `Q308`) в `"unknown"`, фильтр `K1` немедленно исключает её из выдачи `POST /intent` даже при `score = 1.0` (проверяется тестом `test_unknown_record_status_removes_item_regardless_of_score` в `lab12/tests.py`).
- Если пользователю просто не подошли предложенные кнопки (сценарий `reject_to_manual_menu` для `Q047`), действие `reject` сохраняется со статусом `recorded` и сразу возвращает `ui_next_step = "manual_menu"` с текстовым пояснением.
