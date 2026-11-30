# Поток решений и протокол обратной связи (ЛР 12)

Модуль связывает словесный TF-IDF с предметным словарём `lexicon_v1.json`, правилами допуска `K1` и циклом human-in-the-loop через локальные маршруты `POST /intent`, `POST /feedback` и `GET /feedback`.

## Схема потока решений и граница обновления данных

![Схема потока решений и обратной связи](feedback_flow.png)

```mermaid
flowchart TD
    Q["Запрос пользователя (text, role)"] --> LEX["Слой знаний K2 · lexicon_v1.json v1.0"]
    LEX -->|"нормализованные токены + applied_lexicon"| TFIDF["Модель · словесный TF-IDF по train"]
    DATA["Неизменяемый корпус clean v2 (60d80a7acb7eb7fa)"] -.->|"только чтение"| TFIDF
    TFIDF --> GATE["Фильтр допуска K1 · record_status == verified и доступ по роли"]
    GATE -->|"status: ok / off_topic / no_match / fallback"| OUT["Ответ с source, record_status, selection_basis"]
    OUT --> HUMAN["Решение человека K3 · client или trainer"]
    HUMAN -->|"select / reject"| FB["POST /feedback"]
    HUMAN -->|"correct / escalate"| FB
    FB -->|"немедленная запись события"| LOG["runtime/feedback.json (model_updated = false)"]
    LOG -->|"очередь pending_review (вне API 1.0)"| CUR["Проверка куратором корпуса (curator)"]
    CUR -->|"отклонено с причиной"| REJ["Архив решений · корпус и модель без изменений"]
    CUR -->|"принято по правилам ЛР 6"| NEXT["Новая версия данных clean v3 / lexicon v2"]
    NEXT -->|"проверка группового split и метрик"| EVAL["Контрольная переоценка до выпуска"]
```

### Что изменяется немедленно, а что остаётся прежним

- **Изменяется немедленно во время сессии:** только оперативный журнал `lab12/runtime/feedback.json` (добавляется событие с полями `event_id`, `action`, `actor_role`, `review_status` и ссылкой на `record_id`). В интерфейсе немедленно выполняется переход по выбранной кнопке (`select`) или открытие штатного меню (`manual_menu` при `reject`, `correct`, `escalate`).
- **Остаётся строго неизменным:** обучающий корпус `data/intents_clean_v2.csv` (`60d80a7acb7eb7fa`), файл разметки `data/annotations_v2.csv` (`6a87b4a2b6b32175`), предметный словарь `lab12/lexicon_v1.json` (`95b82eee46b7e7eb`), словарь IDF и веса модели в памяти (`model_updated = false`, `dataset_modified = false`).

## Полномочия ролей в human-in-the-loop

| Роль | Где действует | Доступные действия | Граница полномочий |
|---|---|---|---|
| Клиент (`client`) | В чате навигатора (`POST /intent`, `POST /feedback`) | `select` (доступные клиенту разделы), `reject`, `correct`, `escalate` | Не видит и не может выбрать тренерский раздел `clients` (`403 role_forbidden`); его правки не меняют модель напрямую |
| Тренер (`trainer`) | В чате навигатора (`POST /intent`, `POST /feedback`) | `select` (доступные тренеру разделы), `reject`, `correct`, `escalate` | Не видит и не может выбрать клиентский раздел `nutrition` (`403 role_forbidden`); правки уходят в `pending_review` |
| Куратор корпуса (`curator`) | Офлайн-процедура ревизии разметки (разработчик проекта Елфимов М. А.) | Проверка очереди `pending_review`, перевод сомнительных эталонов в `unknown`, выпуск `clean v3` | Не вызывается через открытый неаутентифицированный HTTP-эндпоинт 1.0 (`400 invalid_actor_role`) |

В учебном локальном API поле `actor_role` передаётся строкой для демонстрации маршрутизации решений; в рабочем веб-приложении Training Territory роль извлекается на сервере Express из проверенной сессии и дополнительно контролируется middleware доступа к PostgreSQL.

## Контракт видимости знаний в `POST /intent`

В дополнение к полям ЛР 11 ответ `POST /intent` возвращает:

- `request_id` - идентификатор запроса для связки с последующим вызовом `POST /feedback`;
- `lexicon_version` (`"1.0"`) и массив `applied_lexicon` (`[{"token": "...", "canonical": "...", "source": "navigator_lab/lab12/lexicon_v1.json#1.0"}]`);
- внутри каждой карточки `suggestions`:
  - `record_status` (`"verified"` - запись прошла сверку разметки ЛР 6);
  - `selection_basis`: `"exact_train_words"` при прямом совпадении слов из `train` или `"lexicon_normalized"`, когда карточка найдена за счёт предположения словаря синонимов/форм.

## Контракт `POST /feedback` и `GET /feedback`

Вход `POST /feedback` (UTF-8 JSON до `4096` байт):

| Поле | Тип | Условие | Описание |
|---|---|---|---|
| `action` | `string` | Обязательно | Одно из действий: `select`, `reject`, `correct`, `escalate` |
| `actor_role` | `string` | Обязательно | Пользовательская роль: `client` или `trainer` |
| `record_id` | `string \| null` | Обязательно для `correct` и `escalate` | Идентификатор эталонной записи из корпуса (`Q000..Q315`) |
| `request_id` | `string \| null` | Необязательно | Идентификатор исходного ответа `/intent` (`1..64` символа) |
| `selected_intent` | `string \| null` | Обязательно для `select` | Подтверждённый пользователем раздел (проверяется доступность по роли) |
| `proposed_intent` | `string \| null` | Обязательно для `correct` | Предлагаемое пользователем намерение для проверки куратором |
| `note` | `string \| null` | Необязательно | Пояснение пользователя (`1..300` символов, без персональных данных) |

Статусы ответа `POST /feedback`:
- `200`, `review_status: "recorded"` - для `select` и `reject` (оперативное решение пользователя зафиксировано, `ui_next_step` указывает маршрут раздела или `"manual_menu"`).
- `200`, `review_status: "pending_review"` - для `correct` и `escalate` (`reviewer_role: "curator"`, `model_updated: false`, `dataset_modified: false`, `ui_next_step: "manual_menu"`).
- `403`, `error: "role_forbidden"` - попытка подтвердить раздел чужой роли.
- `400` - нарушение схемы (`invalid_action`, `invalid_actor_role`, `record_id_required`, `unknown_record_id`, `invalid_selected_intent`, `invalid_proposed_intent`, `unexpected_field`, `invalid_note`, `unknown_fields`).

Маршрут `GET /feedback` возвращает сводку текущего журнала (`total_events`, `recorded`, `pending_review`, `auto_training_enabled: false`) и список сохранённых событий.
