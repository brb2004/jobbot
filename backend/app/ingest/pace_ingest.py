import asyncio
import time

FASTEST, SLOWEST, EASE = 0.1, 5.0, 0.98


class Pace:
    def __init__(self, gap: float = FASTEST):
        self.gap, self.next_at, self.lock = gap, 0.0, asyncio.Lock()

    async def wait(self) -> None:
        async with self.lock:
            delay = self.next_at - time.monotonic()
            if delay > 0:
                await asyncio.sleep(delay)
            self.next_at = time.monotonic() + self.gap

    def pushed_back(self) -> None:
        self.gap = min(self.gap * 2, SLOWEST)

    def went_through(self) -> None:
        self.gap = max(self.gap * EASE, FASTEST)
