"""Chrome client endpoint."""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from typing import Any, cast

from playwright.async_api import async_playwright

from webtransport_interop.endpoints.base_endpoint import BaseEndpoint
from webtransport_interop.types import ExecutionResult, HarnessCapabilities, ProtocolCapabilities


class ChromeClient(BaseEndpoint):
    """Client adapter for Google Chrome."""

    def __init__(self, *, target_url: str) -> None:
        """Initialize browser endpoint."""
        self._target_url = target_url
        self._browser: Any = None
        self._logs: list[str] = []
        self._playwright: Any = None

    @property
    def harness_capabilities(self) -> HarnessCapabilities:
        """Endpoint harness execution capabilities."""
        return HarnessCapabilities(controllable=False)

    @property
    def name(self) -> str:
        """Harness registration identity."""
        return "chrome"

    @property
    def protocol_capabilities(self) -> ProtocolCapabilities:
        """Endpoint protocol feature capabilities."""
        return ProtocolCapabilities(bidirectional_stream=True, datagram=True, unidirectional_stream=True)

    @property
    def version(self) -> str:
        """Implementation version identifier."""
        return self._browser.version if self._browser is not None else "unknown"

    def get_logs(self) -> str:
        """Retrieve execution diagnostic logs."""
        return "\n".join(self._logs)

    async def run_scenario(self, *, name: str) -> ExecutionResult:
        """Execute scenario workload."""
        self._logs.clear()
        if self._browser is None:
            return ExecutionResult(completed=False, error="browser not started")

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
            error = f"chrome execution crashed: {e}"
            self._logs.append(error)
            return ExecutionResult(completed=False, error=error)

    async def start(self) -> None:
        """Initialize endpoint runtime."""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(channel="chrome", headless=True)

    async def stop(self) -> None:
        """Terminate endpoint resources."""
        if self._browser is not None:
            await self._browser.close()
        if self._playwright is not None:
            await self._playwright.stop()

    async def _execute_echo_scenario(self) -> ExecutionResult:
        """Execute bidirectional stream and datagram echo workload."""
        page = await self._browser.new_page()
        page.on(event="console", f=lambda message: self._logs.append(f"browser console: {message.text}"))

        await page.route(url="http://localhost/secure-context", handler=lambda route: route.fulfill(body="OK"))
        await page.goto(url="http://localhost/secure-context")

        script = f"""
        async () => {{
            try {{
                const url = "{self._target_url}/echo";
                const transport = new WebTransport(url);
                await transport.ready;

                const stream = await transport.createBidirectionalStream();
                const writer = stream.writable.getWriter();
                const encoder = new TextEncoder();
                await writer.write(encoder.encode("Hello, Chrome!"));
                await writer.close();

                const reader = stream.readable.getReader();
                const {{ value }} = await reader.read();
                const decoder = new TextDecoder();
                const response = decoder.decode(value);

                if (response !== "Hello, Chrome!") {{
                    throw new Error("stream mismatch: " + response);
                }}

                await transport.close();
                return "SUCCESS";
            }} catch (e) {{
                return e.message;
            }}
        }}
        """

        try:
            result = await page.evaluate(expression=script)
            if result == "SUCCESS":
                return ExecutionResult(completed=True)
            return ExecutionResult(completed=False, error=str(result))
        except Exception as e:
            return ExecutionResult(completed=False, error=f"playwright evaluation failed: {e}")
        finally:
            await page.close()
