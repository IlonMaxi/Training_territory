# Пользовательская проверка alpha-версии ИИ-навигатора Training Territory (ЛР 15)

Комплект артефактов протокола пользовательской проверки, обезличенных заметок когнитивного пилот-прогона (заменяющий метод на реальных ответах `0.1.0-alpha`), сводки с backlog `B1 - B6` и обновлений документации (`Model Card v1.1`, новый риск `RK9`).

## Быстрый запуск пилотного прогона и автотестов (из `ml_service`, Python 3.10+)

```powershell
cd C:\Users\elfim\Training_territory\ml_service
python -m navigator_lab.lab15 run
python -m unittest navigator_lab.lab15.tests -v
python -m unittest discover -s . -p "tests.py" -v
```

## Материалы сдачи ЛР 15 (относительно `navigator_lab/lab15/`)

| Требуемый материал | Файл |
|---|---|
| Протокол исследования и бланк реальных сессий | `research_protocol.md` |
| Обезличенные заметки пилот-прогона (`U1 - U5`) | `simulated_notes.md` |
| Сводка результатов и backlog с приоритетами (`B1 - B6`) | `research_findings.md`, `user_eval_map.png` |
| Обновление Model Card, риск-реестра (`RK9`) и критерий опровержения | `documentation_update.md` |
| Исполняемый прогон пилота, аудит `ui.py` и воспроизводимые артефакты | `pilot.py`, `__main__.py`, `../results/lab15/pilot_walkthrough.json`, `../results/lab15/lab15_summary.json` |
| Автотесты проверок пилота, пробелов UI и отсутствия ПДн | `tests.py` |
