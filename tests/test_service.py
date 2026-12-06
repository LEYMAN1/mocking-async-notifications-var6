"""Асинхронные unit-тесты для NotificationService.send_all_async().

Замокированы только внешние зависимости (send_email, send_sms) через
unittest.mock.AsyncMock. Сама логика send_all_async() выполняется настоящая.
"""
import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from service import NotificationService

EMAIL = "user@example.com"
PHONE = "+79990001122"
MSG = "Hello"


@pytest.fixture
def service():
    """Сервис с замоканными send_email / send_sms (по умолчанию — успешные)."""
    svc = NotificationService()
    svc.send_email = AsyncMock(return_value="Email OK")
    svc.send_sms = AsyncMock(return_value="SMS OK")
    return svc


# ---------- Сценарий 1: оба успешны ----------

@pytest.mark.asyncio
async def test_send_all_success(service):
    result = await service.send_all_async(EMAIL, PHONE, MSG)

    assert result == {"email": "Email OK", "sms": "SMS OK"}
    service.send_email.assert_awaited_once_with(EMAIL, MSG)
    service.send_sms.assert_awaited_once_with(PHONE, MSG)


@pytest.mark.asyncio
async def test_send_all_runs_in_parallel(service):
    """Проверяем именно параллельность, без реальных пауз.

    email-мок ждёт события, которое ставит sms-мок. При последовательном
    выполнении email ждал бы вечно, и wait_for упал бы по таймауту.
    """
    sms_started = asyncio.Event()

    async def email(*_):
        await sms_started.wait()
        return "Email OK"

    async def sms(*_):
        sms_started.set()
        return "SMS OK"

    service.send_email = AsyncMock(side_effect=email)
    service.send_sms = AsyncMock(side_effect=sms)

    result = await asyncio.wait_for(service.send_all_async(EMAIL, PHONE, MSG), timeout=1)

    assert result == {"email": "Email OK", "sms": "SMS OK"}


# ---------- Сценарий 2: один упал ----------

@pytest.mark.asyncio
async def test_email_fails_sms_succeeds(service):
    error = ConnectionError("SMTP down")
    service.send_email.side_effect = error

    result = await service.send_all_async(EMAIL, PHONE, MSG)

    assert result["email"] is error  # исключение возвращается как значение
    assert result["sms"] == "SMS OK"  # падение email не отменило SMS
    service.send_sms.assert_awaited_once_with(PHONE, MSG)


@pytest.mark.asyncio
async def test_sms_fails_email_succeeds(service):
    service.send_sms.side_effect = RuntimeError("SMS gateway error")

    result = await service.send_all_async(EMAIL, PHONE, MSG)

    assert result["email"] == "Email OK"
    assert isinstance(result["sms"], RuntimeError)
    assert str(result["sms"]) == "SMS gateway error"


# ---------- Сценарий 3: оба упали ----------

@pytest.mark.asyncio
async def test_both_fail(service):
    service.send_email.side_effect = ConnectionError("SMTP down")
    service.send_sms.side_effect = ValueError("bad phone")

    result = await service.send_all_async(EMAIL, PHONE, MSG)

    assert isinstance(result["email"], ConnectionError)
    assert isinstance(result["sms"], ValueError)
    # оба вызова всё равно были выполнены
    service.send_email.assert_awaited_once()
    service.send_sms.assert_awaited_once()


# ---------- Сценарий 4: таймаут ----------

@pytest.mark.asyncio
async def test_timeout_error_from_dependency(service):
    """Зависимость сама бросает asyncio.TimeoutError (имитация таймаута)."""
    service.send_email.side_effect = asyncio.TimeoutError()

    result = await service.send_all_async(EMAIL, PHONE, MSG)

    assert isinstance(result["email"], asyncio.TimeoutError)
    assert result["sms"] == "SMS OK"


@pytest.mark.asyncio
async def test_timeout_on_slow_dependency(service):
    """Зависимость «зависла»: внешний wait_for обрывает весь вызов."""

    async def hang(*_):
        await asyncio.sleep(10)  # реально не ждём: wait_for отменит через 50 мс

    service.send_sms.side_effect = hang

    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(service.send_all_async(EMAIL, PHONE, MSG), timeout=0.05)


# ---------- Ветка except в send_all_async ----------

@pytest.mark.asyncio
async def test_unexpected_error_in_gather_returns_error_dict(service):
    """Покрывает ветку except: gather сам падает (не из-за send_*)."""
    def failing_gather(*coros, **kwargs):
        for coro in coros:  # корутины не будут awaited — закрываем, чтобы не было warning
            coro.close()
        raise RuntimeError("boom")

    with patch("service.asyncio.gather", side_effect=failing_gather):
        result = await service.send_all_async(EMAIL, PHONE, MSG)

    assert result == {"error": "boom"}


# ---------- Верификация параметров ----------

@pytest.mark.asyncio
async def test_called_with_exact_arguments(service):
    await service.send_all_async("a@b.c", "+1", "Привет")

    service.send_email.assert_awaited_once_with("a@b.c", "Привет")
    service.send_sms.assert_awaited_once_with("+1", "Привет")
    assert service.send_email.await_count == 1
    assert service.send_sms.await_count == 1
