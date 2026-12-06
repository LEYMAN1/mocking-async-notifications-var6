# Вариант 6: Мокирование асинхронных вызовов

Асинхронные unit-тесты для `NotificationService.send_all_async()` (параллельная отправка email и SMS).
`send_email()` и `send_sms()` заменены на `unittest.mock.AsyncMock`, поэтому тесты не используют
реальные паузы `asyncio.sleep` и выполняются за доли секунды.

## Структура

```
service.py              # тестируемый сервис
tests/test_service.py   # асинхронные тесты (9 шт.)
pytest.ini              # pythonpath, режим pytest-asyncio
requirements.txt
report.md               # анализ подхода и ответы на контрольные вопросы
```

## Сценарии

| # | Сценарий | Тесты |
|---|----------|-------|
| 1 | Оба успешны | `test_send_all_success`, `test_send_all_runs_in_parallel` |
| 2 | Email упал, SMS успешен (и наоборот) | `test_email_fails_sms_succeeds`, `test_sms_fails_email_succeeds` |
| 3 | Оба упали | `test_both_fail` |
| 4 | Таймаут | `test_timeout_error_from_dependency`, `test_timeout_on_slow_dependency` |
| + | Ветка `except` в `send_all_async` | `test_unexpected_error_in_gather_returns_error_dict` |
| + | Проверка аргументов вызовов | `test_called_with_exact_arguments` |

## Запуск

Python 3.8+.

```bash
pip install -r requirements.txt
pytest tests/ -v
```
