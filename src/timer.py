import asyncio
import time

DEFAULT_ROUND_TIME = 15.0


class RoundTimer:
    def __init__(self, durasi=DEFAULT_ROUND_TIME):
        self.durasi = float(durasi)
        self._start = None
        self._end_unix = None

    def mulai(self):
        self._start = time.monotonic()
        self._end_unix = int(time.time() + self.durasi)
        return self

    def waktu_berjalan(self):
        if self._start is None:
            return 0.0
        return max(0.0, time.monotonic() - self._start)

    def sisa_waktu(self):
        return max(0.0, self.durasi - self.waktu_berjalan())

    def habis(self):
        return self.sisa_waktu() <= 0

    def discord_countdown(self):
        if self._end_unix is None:
            return f"{int(self.durasi)} detik"
        return f"<t:{self._end_unix}:R>"


async def tunggu_selesai(event, durasi=DEFAULT_ROUND_TIME):
    try:
        await asyncio.wait_for(event.wait(), timeout=durasi)
        return True
    except asyncio.TimeoutError:
        return False
