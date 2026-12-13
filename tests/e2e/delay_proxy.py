"""A TCP proxy that delays every chunk in both directions: a stand-in for a slow, high-latency link (ADR 0031).

`delay` is one way, in seconds, and can change while connections are open, so a test can make a healthy link
suddenly bad. It adds latency only: no loss, no jitter, no bandwidth cap.
"""

import asyncio
import threading
import time

from tests.e2e.net import free_port


class DelayProxy:
    def __init__(self, upstream_port: int) -> None:
        self.delay = 0.0
        self.port = free_port()
        self._upstream = upstream_port
        self._server: asyncio.Server | None = None
        self._loop = asyncio.new_event_loop()
        started = threading.Event()
        self._thread = threading.Thread(target=self._run, args=(started,), daemon=True)
        self._thread.start()
        started.wait(5)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def _run(self, started: threading.Event) -> None:
        asyncio.set_event_loop(self._loop)
        self._server = self._loop.run_until_complete(
            asyncio.start_server(self._handle, "127.0.0.1", self.port)
        )
        started.set()
        self._loop.run_forever()
        self._loop.close()

    async def _handle(
        self, client_r: asyncio.StreamReader, client_w: asyncio.StreamWriter
    ) -> None:
        up_r, up_w = await asyncio.open_connection("127.0.0.1", self._upstream)
        await asyncio.gather(
            self._pipe(client_r, up_w),
            self._pipe(up_r, client_w),
            return_exceptions=True,
        )

    async def _pipe(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        queue: asyncio.Queue[tuple[float, bytes] | None] = asyncio.Queue()

        async def receive() -> None:
            while data := await reader.read(65536):
                queue.put_nowait((time.monotonic() + self.delay, data))
            queue.put_nowait(None)

        async def send() -> None:
            while (item := await queue.get()) is not None:
                await asyncio.sleep(max(0.0, item[0] - time.monotonic()))
                writer.write(item[1])
                await writer.drain()
            writer.close()

        await asyncio.gather(receive(), send())

    def stop(self) -> None:
        async def close_everything() -> None:
            if self._server:
                self._server.close()
            for task in asyncio.all_tasks() - {asyncio.current_task()}:
                task.cancel()
            await asyncio.sleep(0)  # let the cancellations close their sockets

        asyncio.run_coroutine_threadsafe(close_everything(), self._loop).result(5)
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(5)
