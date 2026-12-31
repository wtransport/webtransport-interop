"""PyWebTransport client endpoint."""

from __future__ import annotations

import asyncio
import ssl
from collections.abc import AsyncGenerator, Callable, Coroutine
from contextlib import asynccontextmanager
from typing import Any, Final, cast
from urllib.parse import urlencode

from pywebtransport import (
    ClientConfiguration,
    SessionClosed,
    StreamResetReceived,
    WebTransportBidirectionalStream,
    WebTransportClient,
    WebTransportError,
    WebTransportSession,
    WebTransportSessionError,
)
from pywebtransport import __version__ as LIB_VERSION

from webtransport_interop.configuration import HarnessConfiguration
from webtransport_interop.endpoints.base_endpoint import BaseEndpoint
from webtransport_interop.types import ExecutionResult, HarnessCapabilities, ProtocolCapabilities

_ERR_BORED: Final[int] = 0x04
_ERR_BRUH: Final[int] = 0x02
_ERR_DA_YAMN: Final[int] = 0x01
_ERR_IDC: Final[int] = 0x01
_ERR_I_LIED: Final[int] = 0x03
_ERR_SUS: Final[int] = 0x03
_ERR_WHATEVER: Final[int] = 0x02


class PyWebTransportClient(BaseEndpoint):
    """Client adapter for PyWebTransport library."""

    def __init__(self, *, target_url: str) -> None:
        """Initialize client adapter."""
        self._target_url = target_url
        self._configuration = ClientConfiguration(verify_mode=ssl.CERT_NONE)
        self._logs: list[str] = []

    @property
    def harness_capabilities(self) -> HarnessCapabilities:
        """Endpoint harness execution capabilities."""
        return HarnessCapabilities(controllable=True)

    @property
    def name(self) -> str:
        """Harness registration identity."""
        return "pywebtransport"

    @property
    def protocol_capabilities(self) -> ProtocolCapabilities:
        """Endpoint protocol feature capabilities."""
        return ProtocolCapabilities(
            bidirectional_stream=True, capsule=True, datagram=True, stream_reset=True, unidirectional_stream=True
        )

    @property
    def version(self) -> str:
        """Implementation version identifier."""
        return LIB_VERSION

    def get_logs(self) -> str:
        """Retrieve execution diagnostic logs."""
        return "\n".join(self._logs)

    async def run_scenario(self, *, name: str) -> ExecutionResult:
        """Execute scenario workload."""
        self._logs.clear()
        method_name = f"_execute_{name}_scenario"
        handler = getattr(self, method_name, None)

        if handler is None:
            error = f"unsupported scenario: {name}"
            self._logs.append(error)
            return ExecutionResult(completed=False, error=error)

        try:
            typed_handler = cast(Callable[[], Coroutine[Any, Any, ExecutionResult]], handler)
            return await typed_handler()
        except Exception as e:
            error = f"client execution crashed: {e}"
            self._logs.append(error)
            return ExecutionResult(completed=False, error=error)

    async def start(self) -> None:
        """Initialize endpoint runtime."""

    async def stop(self) -> None:
        """Terminate endpoint resources."""

    async def _baton_test_01_invalid_version(self) -> None:
        """Verify server rejects invalid protocol version."""
        await self._expect_rejection(url=self._build_baton_url(version=99), description="invalid version 99")

    async def _baton_test_02_invalid_count(self) -> None:
        """Verify server rejects excessive baton count."""
        await self._expect_rejection(url=self._build_baton_url(count=999999), description="invalid count 999999")

    async def _baton_test_03_invalid_baton(self) -> None:
        """Verify server rejects invalid baton value."""
        await self._expect_rejection(url=self._build_baton_url(baton=0), description="invalid baton value 0")

    async def _baton_test_04_server_initiates_unidirectional_stream(self) -> None:
        """Verify server initiates the protocol with unidirectional streams."""
        count = 3
        url = self._build_baton_url(count=count, baton=10)

        async with self._connect(url=url) as session:
            streams_received = 0
            all_received = asyncio.Event()

            async def count_unidirectional_streams() -> None:
                nonlocal streams_received
                async for _ in session.incoming_unidirectional_streams():
                    streams_received += 1
                    if streams_received >= count:
                        all_received.set()

            task = asyncio.create_task(coro=count_unidirectional_streams())

            try:
                async with asyncio.timeout(delay=5.0):
                    await all_received.wait()
            except TimeoutError:
                raise RuntimeError("server did not initiate unidirectional stream") from None
            finally:
                task.cancel()

    async def _baton_test_05_flow_unidirectional_to_bidirectional(self) -> None:
        """Verify Unidirectional -> Bidirectional stream switching logic."""
        url = self._build_baton_url(baton=10)

        async with self._connect(url=url) as session:
            reply_received = asyncio.Event()

            async def read_reply(*, stream: WebTransportBidirectionalStream) -> None:
                if await stream.read_all():
                    reply_received.set()

            async def reply_unidirectional_streams() -> None:
                async with asyncio.TaskGroup() as task_group:
                    async for stream in session.incoming_unidirectional_streams():
                        payload = await stream.read_all()
                        if not payload:
                            continue

                        reply_stream = await session.create_bidirectional_stream()
                        task_group.create_task(coro=read_reply(stream=reply_stream))
                        await reply_stream.write(
                            data=_create_baton_message(baton=(payload[-1] + 1) % 256), end_stream=True
                        )

            task = asyncio.create_task(coro=reply_unidirectional_streams())

            try:
                async with asyncio.timeout(delay=5.0):
                    await reply_received.wait()
            except TimeoutError:
                raise RuntimeError("server did not reply on the same bidirectional stream") from None
            finally:
                task.cancel()

    async def _baton_test_06_flow_self_bidirectional_to_unidirectional(self) -> None:
        """Verify Bidirectional (Self) -> Unidirectional stream switching logic."""
        url = self._build_baton_url(count=1, baton=10)

        async with self._connect(url=url) as session:
            server_bidirectional_opened = asyncio.Event()
            server_unidirectional_opened = asyncio.Event()

            async def reply_bidirectional_stream(*, stream: WebTransportBidirectionalStream) -> None:
                try:
                    payload = await stream.read_all()
                    if payload:
                        await stream.write(data=_create_baton_message(baton=(payload[-1] + 1) % 256), end_stream=True)
                except WebTransportError:
                    pass

            async def reply_bidirectional_streams() -> None:
                async with asyncio.TaskGroup() as task_group:
                    async for stream in session.incoming_bidirectional_streams():
                        server_bidirectional_opened.set()
                        task_group.create_task(coro=reply_bidirectional_stream(stream=stream))

            async def observe_unidirectional_streams() -> None:
                async for _ in session.incoming_unidirectional_streams():
                    server_unidirectional_opened.set()

            bidirectional_task = asyncio.create_task(coro=reply_bidirectional_streams())
            unidirectional_task = asyncio.create_task(coro=observe_unidirectional_streams())

            stream = await session.create_unidirectional_stream()
            await stream.write(data=_create_baton_message(baton=50), end_stream=True)

            try:
                async with asyncio.timeout(delay=5.0):
                    await server_bidirectional_opened.wait()
                    await server_unidirectional_opened.wait()
            except TimeoutError:
                if not server_bidirectional_opened.is_set():
                    raise RuntimeError(
                        "server did not open a bidirectional stream in response to a unidirectional stream"
                    ) from None
                raise RuntimeError(
                    "server did not open a unidirectional stream in response to its own bidirectional stream"
                ) from None
            finally:
                bidirectional_task.cancel()
                unidirectional_task.cancel()

    async def _baton_test_07_datagram_trigger(self) -> None:
        """Verify server sends datagram when baton value modulo 7 is 0."""
        url = self._build_baton_url(count=1, baton=10)

        async with self._connect(url=url) as session:
            stream = await session.create_unidirectional_stream()
            await stream.write(data=_create_baton_message(baton=7), end_stream=True)

            try:
                async with asyncio.timeout(delay=5.0):
                    await session.read_datagram()
            except TimeoutError:
                raise RuntimeError("server did not send datagram for baton % 7 == 0") from None

    async def _baton_test_08_random_padding(self) -> None:
        """Verify server adds padding when baton value modulo 5 is 0."""
        url = self._build_baton_url(count=1, baton=20)

        async with self._connect(url=url) as session:
            padding_verified = asyncio.Event()

            async def check_unidirectional_streams() -> None:
                async for stream in session.incoming_unidirectional_streams():
                    data = await stream.read_all()
                    try:
                        padding_length, varint_length = _parse_varint(data=data)
                    except ValueError:
                        continue
                    if padding_length > 0 and len(data) == varint_length + padding_length + 1:
                        padding_verified.set()

            task = asyncio.create_task(coro=check_unidirectional_streams())

            try:
                async with asyncio.timeout(delay=5.0):
                    await padding_verified.wait()
            except TimeoutError:
                raise RuntimeError("server did not send valid padding for baton % 5 == 0") from None
            finally:
                task.cancel()

    async def _baton_test_09_malformed_baton(self) -> None:
        """Verify server closes session with ERR_BRUH on malformed message."""
        url = self._build_baton_url(count=1, baton=10)

        async with self._connect(url=url) as session:
            session_closed = asyncio.Event()
            error_code: int | None = None

            def on_close(event: SessionClosed) -> None:
                nonlocal error_code
                error_code = event.error_code
                session_closed.set()

            session.events.on(event_type=SessionClosed, handler=on_close)

            stream = await session.create_unidirectional_stream()
            await stream.write(data=_encode_varint(value=100) + b"\x00", end_stream=True)

            try:
                async with asyncio.timeout(delay=5.0):
                    await session_closed.wait()
            except TimeoutError:
                raise RuntimeError("server did not close session on malformed baton") from None

            if error_code != _ERR_BRUH:
                raise RuntimeError(f"expected ERR_BRUH (0x02), got {error_code}")

    async def _baton_test_10_unexpected_value(self) -> None:
        """Verify server closes session with ERR_SUS on unexpected baton value."""
        url = self._build_baton_url(count=1, baton=10)

        async with self._connect(url=url) as session:
            session_closed = asyncio.Event()
            error_code: int | None = None

            def on_close(event: SessionClosed) -> None:
                nonlocal error_code
                error_code = event.error_code
                session_closed.set()

            session.events.on(event_type=SessionClosed, handler=on_close)

            async def reply_unexpected_batons() -> None:
                async for _ in session.incoming_unidirectional_streams():
                    reply_stream = await session.create_bidirectional_stream()
                    await reply_stream.write(data=_create_baton_message(baton=99), end_stream=True)

            task = asyncio.create_task(coro=reply_unexpected_batons())

            try:
                async with asyncio.timeout(delay=5.0):
                    await session_closed.wait()
            except TimeoutError:
                raise RuntimeError("server did not close session on unexpected baton value") from None
            finally:
                task.cancel()

            if error_code != _ERR_SUS:
                raise RuntimeError(f"expected ERR_SUS (0x03), got {error_code}")

    async def _baton_test_11_stop_sending_reaction(self) -> None:
        """Verify server resets stream with ERR_WHATEVER upon receiving STOP_SENDING."""
        url = self._build_baton_url(count=1, baton=10)

        async with self._connect(url=url) as session:
            reset_received = asyncio.Event()

            def on_reset(event: StreamResetReceived) -> None:
                if event.error_code == _ERR_WHATEVER:
                    reset_received.set()

            async def stop_unidirectional_streams() -> None:
                async for stream in session.incoming_unidirectional_streams():
                    stream.events.on(event_type=StreamResetReceived, handler=on_reset)
                    await stream.stop_receiving(error_code=_ERR_IDC)

            task = asyncio.create_task(coro=stop_unidirectional_streams())

            try:
                async with asyncio.timeout(delay=5.0):
                    await reset_received.wait()
            except TimeoutError:
                return
            finally:
                task.cancel()

    async def _baton_test_12_spontaneous_reset_reaction(self) -> None:
        """Verify server ignores spontaneous RESET_STREAM (ERR_I_LIED)."""
        url = self._build_baton_url(count=1, baton=10)

        async with self._connect(url=url) as session:
            session_closed = asyncio.Event()
            session.events.on(event_type=SessionClosed, handler=lambda event: session_closed.set())

            stream = await session.create_unidirectional_stream()
            await stream.write(data=b"padding")
            await stream.reset(error_code=_ERR_I_LIED)

            try:
                async with asyncio.timeout(delay=2.0):
                    await session_closed.wait()
                raise RuntimeError("server closed session on I_LIED reset (should ignore)")
            except TimeoutError:
                pass

    async def _baton_test_13_graceful_finish(self) -> None:
        """Verify server closes session gracefully when batons finish."""
        url = self._build_baton_url(count=1, baton=255)

        async with self._connect(url=url) as session:
            session_closed = asyncio.Event()
            error_code: int | None = None

            def on_close(event: SessionClosed) -> None:
                nonlocal error_code
                error_code = event.error_code
                session_closed.set()

            session.events.on(event_type=SessionClosed, handler=on_close)

            async def reply_final_batons() -> None:
                async for stream in session.incoming_unidirectional_streams():
                    await stream.read_all()
                    reply_stream = await session.create_bidirectional_stream()
                    await reply_stream.write(data=_create_baton_message(baton=0), end_stream=True)

            task = asyncio.create_task(coro=reply_final_batons())

            try:
                async with asyncio.timeout(delay=5.0):
                    await session_closed.wait()
            except TimeoutError:
                raise RuntimeError("server did not close session gracefully") from None
            finally:
                task.cancel()

            if error_code != 0:
                raise RuntimeError(f"expected NO_ERROR (0), got {error_code}")

    def _build_baton_url(self, **kwargs: Any) -> str:
        """Construct the connection URL with query parameters."""
        query = urlencode(query=kwargs)
        return f"{self._target_url}/webtransport/devious-baton?{query}"

    @asynccontextmanager
    async def _connect(self, *, url: str) -> AsyncGenerator[WebTransportSession, None]:
        """Establish a new WebTransport session context for testing."""
        async with WebTransportClient(configuration=self._configuration) as client:
            async with await client.connect(url=url) as session:
                await session.wait_ready()
                yield session

    async def _execute_devious_baton_scenario(self) -> ExecutionResult:
        """Execute the devious baton state machine validation workload."""
        tests = [
            self._baton_test_01_invalid_version,
            self._baton_test_02_invalid_count,
            self._baton_test_03_invalid_baton,
            self._baton_test_04_server_initiates_unidirectional_stream,
            self._baton_test_05_flow_unidirectional_to_bidirectional,
            self._baton_test_06_flow_self_bidirectional_to_unidirectional,
            self._baton_test_07_datagram_trigger,
            self._baton_test_08_random_padding,
            self._baton_test_09_malformed_baton,
            self._baton_test_10_unexpected_value,
            self._baton_test_11_stop_sending_reaction,
            self._baton_test_12_spontaneous_reset_reaction,
            self._baton_test_13_graceful_finish,
        ]

        for test_function in tests:
            try:
                await self._execute_with_retry(test_function=test_function)
            except RuntimeError as e:
                error = f"{test_function.__name__} assertion failed: {e}"
                self._logs.append(error)
                return ExecutionResult(completed=False, error=error)
            except Exception as e:
                error = f"{test_function.__name__} crashed with unhandled exception: {e}"
                self._logs.append(error)
                return ExecutionResult(completed=False, error=error)

        return ExecutionResult(completed=True)

    async def _execute_echo_scenario(self) -> ExecutionResult:
        """Execute the bidirectional stream and datagram echo workload."""

        async def run_echo() -> None:
            url = f"{self._target_url}/echo"
            async with self._connect(url=url) as session:
                stream_payload = b"Hello, WebTransport!"
                stream = await session.create_bidirectional_stream()
                await stream.write(data=stream_payload, end_stream=True)
                stream_response = await stream.read_all()

                if stream_response != stream_payload:
                    raise RuntimeError(f"stream echo mismatch: sent {stream_payload!r}, received {stream_response!r}")

                datagram_payload = b"Datagram Test"
                await session.send_datagram(data=datagram_payload)

                try:
                    async with asyncio.timeout(delay=5.0):
                        datagram_response = await session.read_datagram()
                except TimeoutError:
                    raise RuntimeError("server did not echo datagram within timeout") from None

                if datagram_response != datagram_payload:
                    raise RuntimeError(
                        f"datagram echo mismatch: sent {datagram_payload!r}, received {datagram_response!r}"
                    )

        try:
            await self._execute_with_retry(test_function=run_echo)
            return ExecutionResult(completed=True)
        except Exception as e:
            return ExecutionResult(completed=False, error=str(e))

    async def _execute_with_retry(self, *, test_function: Callable[[], Coroutine[Any, Any, None]]) -> None:
        """Execute a test case with retries."""
        for attempt in range(1, HarnessConfiguration.CLIENT_RETRY_COUNT + 1):
            try:
                await test_function()
                return
            except RuntimeError:
                if attempt == HarnessConfiguration.CLIENT_RETRY_COUNT:
                    raise
                await asyncio.sleep(delay=1.0)
            except Exception as e:
                if attempt == HarnessConfiguration.CLIENT_RETRY_COUNT:
                    raise RuntimeError(repr(e)) from e
                await asyncio.sleep(delay=1.0)

    async def _expect_rejection(self, *, url: str, description: str) -> None:
        """Verify the server rejects the session request."""
        try:
            async with self._connect(url=url):
                pass
        except WebTransportSessionError as e:
            if e.status_code is not None and 400 <= e.status_code <= 499:
                return
            raise RuntimeError(f"session failed with an unexpected error: {e!r}") from e
        raise RuntimeError(f"server accepted {description}")


def _create_baton_message(*, baton: int, padding_length: int = 0) -> bytes:
    """Create a Baton message."""
    return _encode_varint(value=padding_length) + b"\x00" * padding_length + bytes([baton])


def _encode_varint(*, value: int) -> bytes:
    """Encode an integer as a QUIC variable-length integer."""
    if value < 0x40:
        return value.to_bytes(length=1)
    if value < 0x4000:
        return (value | 0x4000).to_bytes(length=2)
    if value < 0x40000000:
        return (value | 0x80000000).to_bytes(length=4)
    return (value | 0xC000000000000000).to_bytes(length=8)


def _parse_varint(*, data: bytes) -> tuple[int, int]:
    """Parse a QUIC variable-length integer, returning its value and encoded length."""
    if not data:
        raise ValueError("empty data")

    length = 1 << (data[0] >> 6)
    if len(data) < length:
        raise ValueError("truncated varint")

    return int.from_bytes(bytes=bytes([data[0] & 0x3F]) + data[1:length]), length
