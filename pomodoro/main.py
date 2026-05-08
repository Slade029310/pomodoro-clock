import tkinter as tk
from .timer_engine import TimerEngine
from .stats_manager import StatsManager
from .main_window import MainWindow
from .mini_window import MiniWindow
from .config import COLORS


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.engine = TimerEngine()
        self.stats = StatsManager()
        self.main_window = None
        self.mini_window = None

        self._build_main()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _build_main(self):
        self.main_window = MainWindow(
            self.root,
            engine=self.engine,
            stats=self.stats,
            on_switch_to_mini=self._switch_to_mini,
        )

    def _switch_to_mini(self):
        if self.mini_window is None:
            self.mini_window = MiniWindow(
                engine=self.engine,
                stats=self.stats,
                on_switch_to_main=self._switch_to_main,
                on_quit=self._on_close,
            )
        else:
            self.mini_window.show()

    def _switch_to_main(self):
        self.root.deiconify()
        self.root.lift()

    def _on_close(self):
        if self.mini_window:
            self.mini_window.destroy()
        self.root.destroy()


def main():
    App()


if __name__ == "__main__":
    main()
