from enum import Enum, auto
from .config import FOCUS_MINUTES, SHORT_BREAK_MINUTES, LONG_BREAK_MINUTES, LONG_BREAK_INTERVAL


class Mode(Enum):
    IDLE = auto()
    FOCUS = auto()
    SHORT_BREAK = auto()
    LONG_BREAK = auto()


class TimerEngine:
    def __init__(self):
        self.mode = Mode.IDLE
        self.remaining = 0
        self.total_seconds = 0
        self.focus_count = 0
        self.running = False
        self.on_tick = None        # callback(remaining, total, mode)
        self.on_complete = None    # callback(mode)

    def start(self):
        if self.mode == Mode.IDLE:
            self._begin_focus()
        self.running = True

    def pause(self):
        self.running = False

    def resume(self):
        if self.mode != Mode.IDLE:
            self.running = True

    def toggle(self):
        if self.running:
            self.pause()
        else:
            self.resume()

    def reset(self):
        self.running = False
        self.mode = Mode.IDLE
        self.remaining = 0
        self.total_seconds = 0

    def skip(self):
        self.remaining = 0

    def tick(self):
        """Call every second. Returns True if state changed (timer completed)."""
        if not self.running:
            return False

        self.remaining -= 1
        if self.on_tick:
            self.on_tick(self.remaining, self.total_seconds, self.mode)

        if self.remaining <= 0:
            self.running = False
            if self.mode == Mode.FOCUS:
                self.focus_count += 1
                self._on_focus_complete()
            else:
                self._on_break_complete()
            if self.on_complete:
                self.on_complete(self.mode)
            return True
        return False

    def _begin_focus(self):
        self.mode = Mode.FOCUS
        self.remaining = FOCUS_MINUTES * 60
        self.total_seconds = self.remaining

    def _on_focus_complete(self):
        if self.focus_count % LONG_BREAK_INTERVAL == 0:
            self.mode = Mode.LONG_BREAK
            self.remaining = LONG_BREAK_MINUTES * 60
        else:
            self.mode = Mode.SHORT_BREAK
            self.remaining = SHORT_BREAK_MINUTES * 60
        self.total_seconds = self.remaining

    def _on_break_complete(self):
        self.mode = Mode.IDLE
        self.remaining = 0
        self.total_seconds = 0

    def progress(self):
        if self.total_seconds == 0:
            return 1.0
        return 1.0 - (self.remaining / self.total_seconds)

    def time_str(self):
        if self.mode == Mode.IDLE:
            m, s = FOCUS_MINUTES, 0
        else:
            m = self.remaining // 60
            s = self.remaining % 60
        return f"{m:02d}:{s:02d}"

    def color_key(self):
        return self.mode.name.lower()
