import os
import tkinter as tk
from PIL import Image, ImageTk
from .timer_engine import TimerEngine, Mode
from .config import COLORS, FONT_LARGE, FONT_MEDIUM, FONT_SMALL, MODE_LABELS
from .notification import notify
from .stats_manager import StatsManager


def draw_ring(canvas, mode_color_key, progress, cx, cy, r, width):
    canvas.delete("ring")
    color = COLORS.get(mode_color_key, COLORS["text"])
    canvas.create_arc(
        cx - r, cy - r, cx + r, cy + r,
        start=90, extent=-359.9, outline=COLORS["ring_bg"],
        width=width, style="arc", tags="ring")
    if progress > 0:
        canvas.create_arc(
            cx - r, cy - r, cx + r, cy + r,
            start=90, extent=-progress * 359.9, outline=color,
            width=width, style="arc", tags="ring")


BUTTON_SPECS = [
    ("开始", "_on_start"),
    ("暂停", "_on_pause"),
    ("重置", "_on_reset"),
]


class MainWindow:
    def __init__(self, root, engine=None, stats=None, on_switch_to_mini=None):
        self.root = root
        self.engine = engine or TimerEngine()
        self.stats = stats or StatsManager()
        self.on_switch_to_mini = on_switch_to_mini
        self._after_id = None
        self._last_mode = None
        self._cached_today = self.stats.today_count()

        self.root.title("番茄时钟")
        self.root.configure(bg=COLORS["bg"])
        self.root.resizable(False, False)

        win_w, win_h = 420, 660
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - win_w) // 2
        y = (sh - win_h) // 2
        self.root.geometry(f"{win_w}x{win_h}+{x}+{y}")

        self._build_menu()
        self._build_ui()

        self.engine.on_complete = self._on_timer_complete
        self._last_mode = self.engine.mode
        self._tick()

    def _build_menu(self):
        menubar = tk.Menu(self.root)
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="切换到迷你窗口", command=self._switch_to_mini)
        view_menu.add_separator()
        view_menu.add_command(label="查看统计", command=self._show_stats)
        menubar.add_cascade(label="视图", menu=view_menu)
        self.root.config(menu=menubar)

    def _build_ui(self):
        frame = tk.Frame(self.root, bg=COLORS["bg"])
        frame.pack(expand=True, fill="both", padx=24, pady=24)

        self.mode_label = tk.Label(
            frame, text=MODE_LABELS[self.engine.color_key()],
            font=FONT_MEDIUM, bg=COLORS["bg"], fg=COLORS["text"])
        self.mode_label.pack(pady=(0, 8))

        self.canvas_size = 280
        self.canvas = tk.Canvas(
            frame, width=self.canvas_size, height=self.canvas_size,
            bg=COLORS["bg"], highlightthickness=0)
        self.canvas.pack(pady=(0, 8))
        draw_ring(self.canvas, self.engine.color_key(), 1.0, 140, 140, 120, 12)

        self.time_label = tk.Label(
            frame, text=self.engine.time_str(),
            font=FONT_LARGE, bg=COLORS["bg"], fg=COLORS["text"])
        self.time_label.place(in_=self.canvas, relx=0.5, rely=0.5, anchor="center")

        self.count_label = tk.Label(
            frame, text=f"今日完成: {self._cached_today} 个番茄",
            font=FONT_SMALL, bg=COLORS["bg"], fg=COLORS["text"])
        self.count_label.pack(pady=(0, 8))

        char_frame = tk.Frame(frame, bg=COLORS["bg"])
        char_frame.pack(pady=(0, 12))
        base_dir = os.path.dirname(__file__)
        self.char_imgs = []
        for filename in ("character.png", "robot.png"):
            path = os.path.join(base_dir, "data", filename)
            try:
                pil_img = Image.open(path)
            except (FileNotFoundError, OSError):
                continue
            ratio = 140 / pil_img.height
            new_w = int(pil_img.width * ratio)
            pil_img = pil_img.resize((new_w, 140), Image.LANCZOS)
            img = ImageTk.PhotoImage(pil_img)
            self.char_imgs.append(img)
            lbl = tk.Label(char_frame, image=img, bg=COLORS["bg"])
            lbl.pack(side="left", padx=6)

        btn_frame = tk.Frame(frame, bg=COLORS["bg"])
        btn_frame.pack()
        button_commands = {"_on_start": self._on_start, "_on_pause": self._on_pause, "_on_reset": self._on_reset}
        for i, (text, cmd_name) in enumerate(BUTTON_SPECS):
            btn = tk.Button(
                btn_frame, text=text, command=button_commands[cmd_name],
                font=FONT_SMALL, bg=COLORS["button"], fg=COLORS["button_text"],
                activebackground=COLORS["ring_bg"], activeforeground=COLORS["text"],
                relief="flat", padx=20, pady=8, width=8)
            btn.pack(side="left", padx=4)
            if cmd_name == "_on_start":
                self.start_btn = btn
            elif cmd_name == "_on_pause":
                self.pause_btn = btn
            elif cmd_name == "_on_reset":
                self.reset_btn = btn

    def _schedule_tick(self, delay_ms):
        if self._after_id:
            self.root.after_cancel(self._after_id)
        self._after_id = self.root.after(delay_ms, self._tick)

    def _update_ring(self):
        draw_ring(self.canvas, self.engine.color_key(), self.engine.progress(),
                  140, 140, 120, 12)

    def _tick(self):
        self._after_id = None
        changed = self.engine.tick()

        self._update_ring()
        self.time_label.config(text=self.engine.time_str())

        if self.engine.mode != self._last_mode:
            self.mode_label.config(text=MODE_LABELS[self.engine.color_key()])
            self._last_mode = self.engine.mode

        if changed and self.engine.mode == Mode.IDLE:
            self._cached_today = self.stats.today_count()
            self.count_label.config(text=f"今日完成: {self._cached_today} 个番茄")

        if self.engine.running:
            self._schedule_tick(1000)

    def _on_timer_complete(self, mode):
        if mode == Mode.FOCUS:
            self.stats.record_focus(self.engine.total_seconds)
            self._cached_today = self.stats.today_count()
            notify("番茄时间到！", "一个专注周期完成，休息一下吧。")

    def _on_start(self):
        self.engine.start()
        self._schedule_tick(50)

    def _on_pause(self):
        if self.engine.running:
            self.engine.pause()
            self.pause_btn.config(text="继续")
        else:
            self.engine.resume()
            self.pause_btn.config(text="暂停")
            self._schedule_tick(50)

    def _on_reset(self):
        self.engine.reset()
        self._update_ring()
        self.time_label.config(text=self.engine.time_str())
        self.mode_label.config(text=MODE_LABELS[self.engine.color_key()])
        self._last_mode = self.engine.mode
        self.pause_btn.config(text="暂停")

    def _switch_to_mini(self):
        if self.on_switch_to_mini:
            self.root.withdraw()
            self.on_switch_to_mini()

    def _show_stats(self):
        StatsWindow(self.root, self.stats)


class StatsWindow(tk.Toplevel):
    def __init__(self, parent, stats):
        super().__init__(parent)
        self.stats = stats
        self.title("统计")
        self.configure(bg=COLORS["bg"])
        self.resizable(False, False)
        self.geometry("320x260")
        self.transient(parent)

        tk.Label(self, text="番茄统计", font=FONT_MEDIUM,
                 bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(16, 8))

        today = self.stats.today_count()
        week = self.stats.week_count()
        total = self.stats.total_count()

        for label, value in [
            ("今日完成", f"{today} 个番茄"),
            ("本周完成", f"{week} 个番茄"),
            ("总计完成", f"{total} 个番茄"),
        ]:
            row = tk.Frame(self, bg=COLORS["bg"])
            row.pack(pady=4)
            tk.Label(row, text=f"{label}:  ", font=FONT_SMALL,
                     bg=COLORS["bg"], fg=COLORS["text"]).pack(side="left")
            tk.Label(row, text=value, font=FONT_SMALL,
                     bg=COLORS["bg"], fg=COLORS["text"]).pack(side="left")

        tk.Button(self, text="关闭", command=self.destroy,
                  font=FONT_SMALL, bg=COLORS["button"], fg=COLORS["button_text"],
                  relief="flat", padx=20, pady=6).pack(pady=(16, 8))
