from fakeredis import FakeAsyncRedis

from app.services.error_reporter import ErrorReporter
from app.services.notifier import NullNotifier


async def test_reports_once_per_signature_and_escapes_html() -> None:
    sent: list[tuple[int, str]] = []

    async def send(chat: int, text: str) -> None:
        sent.append((chat, text))

    async def chat() -> int | None:
        return 42

    rep = ErrorReporter(FakeAsyncRedis(decode_responses=True), send, chat)
    await rep.report("api <x>", "Traceback ... ValueError")
    await rep.report("api <x>", "Traceback ... ValueError")
    await rep.report("other", "boom")
    assert [c for c, _ in sent] == [42, 42]
    assert "&lt;x&gt;" in sent[0][1]


async def test_reporter_never_raises() -> None:
    async def send(chat: int, text: str) -> None:
        raise RuntimeError("telegram down")

    async def no_chat() -> int | None:
        return None

    redis = FakeAsyncRedis(decode_responses=True)
    await ErrorReporter(redis, send, no_chat).report("a", "b")  # no chat configured

    async def chat() -> int | None:
        return 1

    await ErrorReporter(redis, send, chat).report("c", "d")  # send failure is swallowed and logged


async def test_null_notifier_is_a_noop() -> None:
    n = NullNotifier()
    for coro in (
        n.payment_approved(None),
        n.payment_rejected(None, "r"),
        n.access_granted(None),  # type: ignore[arg-type]
        n.payment_decided(None, None, "a"),
        n.new_receipt(None, None),
    ):  # type: ignore[arg-type]
        assert await coro is None
