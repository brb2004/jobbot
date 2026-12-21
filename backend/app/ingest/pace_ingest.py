import asyncio
import time

FASTEST, SLOWEST, EASE, STRIKES = 0.5, 10.0, 0.995, 5


class Pace:
    def __init__(self, gap: float | None = None):
        self.gap, self.next_at, self.lock = FASTEST if gap is None else gap, 0.0, asyncio.Lock()
        self.strikes = 0

    @property
    def tired(self) -> bool:
        return self.strikes >= STRIKES

    async def wait(self) -> None:
        async with self.lock:
            delay = self.next_at - time.monotonic()
            if delay > 0:
                await asyncio.sleep(delay)
            self.next_at = time.monotonic() + self.gap

    def pushed_back(self) -> None:
        self.strikes += self.gap >= SLOWEST
        self.gap = min(max(self.gap, FASTEST, 0.01) * 2, SLOWEST)

    def went_through(self) -> None:
        self.gap, self.strikes = max(self.gap * EASE, FASTEST), 0


PACES: dict[str, Pace] = {}


def pace_for(host: str) -> Pace:
    return PACES.setdefault(host, Pace())


class RateLimited(Exception):
    pass
