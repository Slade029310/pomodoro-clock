import tkinter as tk
from .timer_engine import TimerEngine, Mode
from .config import COLORS, MODE_LABELS_MINI
from .notification import notify
from .stats_manager import StatsManager
from .main_window import draw_ring


class MiniWindow:
    def __init__(self, engine=None, stats=None, on_switch_to_main=None, on_quit=None):
        self.engine = engine or TimerEngine()
        self.stats = stats or StatsManager()
        self.on_switch_to_main = on_switch_to_main
        self.on_quit = on_quit
        self._after_id = None
        self._last_mode = None
        self._cached_today = self.stats.today_count()

        self.win = tk.Toplevel()
        self.win.title("番茄时钟 - 迷你")
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=COLORS["bg"])

        self._drag_x = 0
        self._drag_y = 0
        self._dragged = False

        self.win.bind("<Button-1>", self._on_press)
        self.win.bind("<ButtonRelease-1>", self._on_release)
        self.win.bind("<B1-Motion>", self._on_drag)
        self.win.bind("<Button-3>", self._on_right_click)
        self.win.bind("<Button-2>", self._on_right_click)

        self._build_ui()
        self._position()

        self.engine.on_complete = self._on_timer_complete
        self._last_mode = self.engine.mode
        self._tick()

    def _build_ui(self):
        size = 140
        self.canvas = tk.Canvas(
            self.win, width=size, height=size,
            bg=COLORS["bg"], highlightthickness=0)
        self.canvas.pack(padx=8, pady=(8, 2))

        self.time_label = tk.Label(
            self.win, text=self.engine.time_str(),
            font=("Segoe UI", 22, "bold"), bg=COLORS["bg"], fg=COLORS["text"])
        self.time_label.place(in_=self.canvas, relx=0.5, rely=0.35, anchor="center")

        self.mode_label = tk.Label(
            self.win, text=MODE_LABELS_MINI[self.engine.color_key()],
            font=("Segoe UI", 9), bg=COLORS["bg"], fg=COLORS["text"])
        self.mode_label.place(in_=self.canvas, relx=0.5, rely=0.62, anchor="center")

        self.status_label = tk.Label(
            self.win, text="点击开始",
            font=("Segoe UI", 8), bg=COLORS["bg"], fg="#6C7086")
        self.status_label.place(in_=self.canvas, relx=0.5, rely=0.78, anchor="center")

        draw_ring(self.canvas, self.engine.color_key(), 1.0, 70, 70, 60, 6)

    def _position(self):
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        self.win.geometry(f"+{sw - 170}+{sh - 220}")

    def _schedule_tick(self, delay_ms):
        if self._after_id:
            self.win.after_cancel(self._after_id)
        self._after_id = self.win.after(delay_ms, self._tick)

    def _tick(self):
        self._after_id = None
        changed = self.engine.tick()

        draw_ring(self.canvas, self.engine.color_key(), self.engine.progress(),
                  70, 70, 60, 6)
        self.time_label.config(text=self.engine.time_str())

        if self.engine.mode != self._last_mode:
            self.mode_label.config(text=MODE_LABELS_MINI[self.engine.color_key()])
            self._last_mode = self.engine.mode

        if self.engine.running:
            self.status_label.config(text="点击暂停")
        elif self.engine.mode == Mode.IDLE:
            if changed:
                self._cached_today = self.stats.today_count()
            self.status_label.config(text="点击开始")
        else:
            self.status_label.config(text="已暂停")

        if self.engine.running:
            self._schedule_tick(1000)

    def _on_timer_complete(self, mode):
        if mode == Mode.FOCUS:
            self.stats.record_focus(self.engine.total_seconds)
            self._cached_today = self.stats.today_count()
            notify("番茄时间到！", "一个专注周期完成。")

    def _on_press(self, event):
        self._drag_x = event.x
        self._drag_y = event.y
        self._dragged = False

    def _on_release(self, event):
        if not self._dragged:
            self.engine.toggle()
            if self.engine.running:
                self._schedule_tick(50)

    def _on_drag(self, event):
        dx = event.x - self._drag_x
        dy = event.y - self._drag_y
        if abs(dx) > 3 or abs(dy) > 3:
            self._dragged = True
        if self._dragged:
            x = self.win.winfo_x() + dx
            y = self.win.winfo_y() + dy
            self.win.geometry(f"+{x}+{y}")
            self._drag_x = event.x
            self._drag_y = event.y

    def _on_right_click(self, event):
        menu = tk.Menu(self.win, tearoff=0)
        menu.add_command(label="切换到主窗口", command=self._go_main)
        menu.add_separator()
        menu.add_command(label="退出", command=self._quit)
        menu.post(event.x_root, event.y_root)

    def _go_main(self):
        self.win.withdraw()
        if self.on_switch_to_main:
            self.on_switch_to_main()

    def _quit(self):
        if self.on_quit:
            self.on_quit()
        else:
            self.win.destroy()

    def show(self):
        self.win.deiconify()
        self.win.lift()
        self._tick()

    def destroy(self):
        self.win.destroy()
