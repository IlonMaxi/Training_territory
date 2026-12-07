# Принятые меры, трассировка и открытые риски (ЛР 14)

## 1. Связь рисков с требованиями, компонентами, тестами и следующими работами

| ID риска | Связь с требованиями и правилами | Компонент системы | Подтверждающий автотест (`unittest`) | Связь со следующей работой |
|---|---|---|---|---|
| `RK1` Недопущенная запись | `K1`, разметка ЛР 6 (`annotations_v2.csv`) | `lab12/module.py` (`rank_tokens`), `data.py` (`read_checked`) | `lab12/tests.py::test_unknown_record_status_removes_item_regardless_of_score`, `lab14/tests.py::test_high_risk_rk1_unverified_record_blocked` | Веб-экран ревизии и версионированный выпуск `clean v3` (этап 4/6) |
| `RK2` Чужая роль и подмена `role` | `R4`, `K1`, `ADR-01` (ЛР 10) | `lab11/module.py`, `lab12/module.py`, `lab13/config.json` (`127.0.0.1`) | `lab12/tests.py::test_role_boundaries_and_feedback_errors`, `lab14/tests.py::test_high_risk_rk2_role_and_localhost_guards` | Интеграция серверной сессии Express и `requireClientAccess` (этап 4) |
| `RK3` Приватность и утечка ПДн | Задание 2 (обезличивание), `ADR-01` | `lab12/module.py` (`ALLOWED_*_FIELDS`, `record_feedback`) | `lab12/tests.py::test_feedback_workflow_does_not_modify_model_or_dataset`, `lab14/tests.py::test_high_risk_rk3_no_pii_and_unknown_fields_rejected` | Согласие пользователей, таблица событий PostgreSQL с обезличиванием (этап 2/4) |
| `RK4` Порча корпуса и переполнение ввода | `K3`, `review_policy.md`, контракт ЛР 11 | `lab12/module.py` (`record_feedback`, `parse_raw_body`, `validate_intent_payload`) | `lab11/tests.py`, `lab12/tests.py::test_feedback_workflow_does_not_modify_model_or_dataset`, `lab14/tests.py::test_high_risk_rk4_feedback_cannot_poison_or_overflow` | Rate limiting на Express и офлайн/веб-процедура ревизии `pending_review` (этап 4/6) |
| `RK5` Ложная трактовка `score`, `other` и отрицание | `R2`, `R3`, `K3`, `ADR-01` | `lab13/module.py` (`human_decision_required`, `selection_basis`, `off_topic`) | `lab12/tests.py::test_lexicon_preserves_off_topic_guardrail_on_validation`, `lab14/tests.py::test_observed_failure_examples_reproducible` | Пользовательская проверка понимания карточек и `score` в ЛР 15; обработка отрицания |
| `RK6` Сегментная неравномерность (опечатки, роли, язык) | `R1`, `R3`, таксономия ЛР 8, `H1` ЛР 9 | `baseline.py`, `lab12/lexicon_v1.json`, `lab13/module.py` | `lab09`, `lab13/tests.py`, `lab14/tests.py::test_observed_failure_examples_reproducible` | Эксперимент `H2` (стоп-слова), `H3` (порог + кнопки), пополнение `clean v3`, проверка в ЛР 15 |
| `RK7` Контекстная ошибка словаря `K2` | `K2`, `lexicon_v1.json` (v1.0) | `lab12/lexicon_v1.json`, `lab13/module.py` (`--simulate-failure`) | `lab13/tests.py::test_controlled_failure_mode_behavior`, `lab14/tests.py::test_observed_failure_examples_reproducible` | Ревизия неоднозначных правил в `lexicon_v2.json` с экспертом предметной области |
| `RK8` Останов процесса API | `ADR-01` (ЛР 10), `lab13/limitations.md` | Целевой прокси Express + чат Nuxt (вне автономной alpha) | Не закрыто автотестом в автономной alpha (открытый риск) | Интеграционный тест таймаута и `HTTP 502` в Express + ручное меню Nuxt (этап 4/6) |

## 2. Реализованные меры (подтверждены кодом и тестами)

Перечислены только меры, которые реально работают в коде alpha-версии (`ml_service/navigator_lab/lab11-lab14`) и проверяются автотестами:

- **Фильтр допуска источников и ролей (`K1`):** исключение записей с `record_status != "verified"` независимо от `score`; ролевая фильтрация (`clients` только `trainer`, `nutrition` только `client`) до отбора топ-3; HTTP `403 role_forbidden` при попытке выбора чужого раздела в `POST /feedback`; отклонение `actor_role = "curator"` (`HTTP 400`).
- **Контроль целостности данных и конфигурации:** проверка SHA-256 `intents_clean_v2.csv` (`60d80a7acb7eb7fa`) и `annotations_v2.csv` (`6a87b4a2b6b32175`) при каждом запуске через `read_checked()`, контроль неизменности SHA-256 корпуса и словаря `lexicon_v1.json` (`95b82eee46b7e7eb`) после вызовов API.
- **Строгие ограничения ввода:** лимит тела `4096` байт (`payload_too_large`), длины запроса `1..500` символов (`empty_query`, `query_too_long`), длины комментария `300` символов, запрет лишних JSON-полей (`unknown_fields -> 400`).
- **Разделение статусов и явный контролируемый fallback:** отдельные статусы `ok`, `no_match`, `off_topic`, `fallback` (`literal_tfidf_only`, `manual_menu_only`, `role_restricted_manual_menu`, `off_topic_literal_guard`) и флаг `--simulate-failure`.
- **Контур human-in-the-loop без автообучения (`K3`):** обязательный флаг `human_decision_required = true`, маркер `selection_basis` и список `applied_lexicon`, отдельное хранение событий в `runtime/feedback.json`, статус `pending_review` для `correct`/`escalate`, постоянные флаги `model_updated = false` и `dataset_modified = false`.
- **Ограничение среды запуска:** `host = 127.0.0.1` (`localhost`), полностью локальный расчёт без внешних API и секретов.

## 3. Открытые риски и невыполненные задачи (не считать закрытыми)

Наличие описания в паспорте и реестре **не закрывает** перечисленные ниже пункты - они остаются открытыми ограничениями применимости alpha-версии:

1. **Серверная аутентификация и сессия (`RK2`):** ограничение запуска на `localhost` компенсирует риск только в учебном локальном режиме и не равно реализованной авторизации Express + `requireClientAccess`.
2. **Оценка на реальных пользователях и естественных запросах (`RK5`, `RK6`):** проверка удобства кнопок, понимания `score` и доли успешных переходов на живых пользователях запланирована в ЛР 15 и на опытной эксплуатации.
3. **Поддержка отрицания, опечаток, морфологии и контекста (`F2`, `F4`, `F5`, `F6`, `F7`):** текущая модель не понимает отрицание (`«не абонемент»`), не исправляет опечатки (`«насртойки профиля»`) и допускает контекстные ложные срабатывания словаря (`«блок питания»`).
4. **Веб-экран ревизии куратора и промышленный журнал (`RK3`, `RK4`):** ревизия `pending_review` выполняется офлайн; локальный JSON-файл `runtime/feedback.json` не рассчитан на многопроцессную нагрузку и должен быть заменён таблицей PostgreSQL с обезличиванием.
5. **Обработка полного отказа процесса API на уровне Express (`RK8`):** требуется интеграционный тест перехвата таймаута/`502` и автоматического переключения интерфейса Nuxt на ручное меню.
6. **Ограничение частоты запросов (`RK4`):** rate limiting в Express для защиты очереди `pending_review` от спама не реализован.
7. **Итоговая оценка на отложенном срезе `test` (`58` фраз):** не проводилась и остаётся зарезервированной до отбора кандидата, прошедшего пороги ЛР 8 на `validation`.

## 4. Конкретные правила остановки, ограничения и передачи решения человеку (самопроверка)

- **Остановить сервис / заблокировать выпуск:**
  - расхождение SHA-256 файлов `intents_clean_v2.csv`, `annotations_v2.csv` или `lexicon_v1.json`;
  - появление в выдаче `POST /intent` карточки с `record_status != "verified"` (`RK1`);
  - нарушение ролевого запрета (`client` получил `clients` или `POST /feedback` не вернул `403`, `RK2`);
  - обнаружение запуска локального сервера вне `127.0.0.1` или передачи данных наружу (`RK2`, `RK3`);
  - падение защитного теста `other <= 2/8` после правки словаря (`RK5`, `RK7`).
- **Ограничить работу (перевести в резервный режим):**
  - при сбое или выявлении вредного правила словаря `lexicon_v1.json` (`RK7`) - включить `--simulate-failure` (`literal_tfidf_only` / `manual_menu_only`) до выпуска исправленного `lexicon_v2.json`;
  - до прохождения всех пяти порогов ЛР 8 - сохранять строгий запрет автоматического перехода (`human_decision_required = true`) и работу исключительно в режиме подсказок на `localhost`.
- **Передать решение человеку:**
  - выбор любого целевого раздела выполняется только кликом пользователя (`select`);
  - при статусах `no_match`, `off_topic`, `fallback` или действии `reject` управление сразу передаётся пользователю через штатное ручное меню (`manual_menu`);
  - все спорные карточки и предложения правок (`correct`, `escalate`) переводятся в очередь `pending_review` для офлайн-решения куратора корпуса без изменения модели.
