"""
gui.py — Современный интерфейс Passvex с закруглениями (исправленный).
Поле результата генерации поднято выше кнопки.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import os

from core import (
    GenerationOptions,
    generate_password,
    check_password,
    StrengthResult,
)


# ─── Темы ─────────────────────────────────────────────────────────────────────

THEMES = {
    "dark": {
        "bg": "#0f0f1a",
        "surface": "#1a1a2e",
        "surface_light": "#252542",
        "fg": "#e4e4f0",
        "accent": "#6366f1",
        "accent_hover": "#818cf8",
        "entry_bg": "#16162a",
        "entry_fg": "#e4e4f0",
        "btn_bg": "#6366f1",
        "btn_fg": "#ffffff",
        "bar_bg": "#2a2a4a",
        "tooltip_bg": "#252542",
        "tooltip_fg": "#e4e4f0",
        "label_secondary": "#9ca3af",
    },
    "light": {
        "bg": "#f8fafc",
        "surface": "#ffffff",
        "surface_light": "#f1f5f9",
        "fg": "#1e293b",
        "accent": "#6366f1",
        "accent_hover": "#4f46e5",
        "entry_bg": "#ffffff",
        "entry_fg": "#1e293b",
        "btn_bg": "#6366f1",
        "btn_fg": "#ffffff",
        "bar_bg": "#e2e8f0",
        "tooltip_bg": "#1e293b",
        "tooltip_fg": "#ffffff",
        "label_secondary": "#64748b",
    },
}


# ─── Утилиты рисования ────────────────────────────────────────────────────────

def draw_rounded_rect(canvas, x, y, width, height, radius, fill, outline="", outline_width=0):
    """Рисует прямоугольник с закругленными углами."""
    canvas.create_arc(x, y, x + 2*radius, y + 2*radius, start=90, extent=90,
                      fill=fill, outline=outline, width=outline_width)
    canvas.create_arc(x + width - 2*radius, y, x + width, y + 2*radius,
                      start=0, extent=90, fill=fill, outline=outline, width=outline_width)
    canvas.create_arc(x, y + height - 2*radius, x + 2*radius, y + height,
                      start=180, extent=90, fill=fill, outline=outline, width=outline_width)
    canvas.create_arc(x + width - 2*radius, y + height - 2*radius, x + width, y + height,
                      start=270, extent=90, fill=fill, outline=outline, width=outline_width)
    canvas.create_rectangle(x + radius, y, x + width - radius, y + height,
                           fill=fill, outline=outline, width=outline_width)
    canvas.create_rectangle(x, y + radius, x + width, y + height - radius,
                           fill=fill, outline=outline, width=outline_width)


# ─── Кастомные виджеты ───────────────────────────────────────────────────────

class RoundedButton(tk.Canvas):
    """Компактная кнопка с закругленными углами."""

    def __init__(self, master, text="", command=None, bg="#6366f1", fg="#ffffff",
                 radius=8, font=("Segoe UI", 10), width=0, height=0, **kwargs):
        self.text = text
        self.command = command
        self.btn_bg = bg
        self.btn_fg = fg
        self.radius = radius
        self.font = font
        self.hover = False
        self.custom_width = width
        self.custom_height = height

        super().__init__(master, highlightthickness=0, bg=master.cget("bg"),
                        cursor="hand2", **kwargs)

        if width and height:
            self.configure(width=width, height=height)

        self.bind("<Configure>", self._draw)
        self.bind("<Button-1>", self._click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _draw(self, event=None):
        self.delete("all")
        w = self.custom_width if self.custom_width else self.winfo_width()
        h = self.custom_height if self.custom_height else self.winfo_height()

        if w < 2 or h < 2:
            return

        color = self.btn_bg if not self.hover else self._lighten(self.btn_bg)
        draw_rounded_rect(self, 0, 0, w, h, self.radius, color)
        self.create_text(w // 2, h // 2, text=self.text, fill=self.btn_fg, font=self.font)

    def _click(self, event):
        if self.command:
            self.command()

    def _on_enter(self, event):
        self.hover = True
        self._draw()

    def _on_leave(self, event):
        self.hover = False
        self._draw()

    @staticmethod
    def _lighten(color):
        color = color.lstrip("#")
        r, g, b = int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)
        r, g, b = min(255, r + 30), min(255, g + 30), min(255, b + 30)
        return f"#{r:02x}{g:02x}{b:02x}"


class RoundedFrame(tk.Canvas):
    """Фрейм с закругленными углами."""

    def __init__(self, master, radius=10, bg=None, **kwargs):
        self.radius = radius
        self.frame_color = bg or "#1a1a2e"
        super().__init__(master, highlightthickness=0, bg=master.cget("bg"), **kwargs)
        self.bind("<Configure>", self._draw)

    def _draw(self, event=None):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 2 or h < 2:
            return
        draw_rounded_rect(self, 0, 0, w, h, self.radius, self.frame_color)


# ─── Tooltip ──────────────────────────────────────────────────────────────────

class Tooltip:
    def __init__(self, widget, text, theme_getter):
        self.widget = widget
        self.text = text
        self.theme_getter = theme_getter
        self.tip_window = None
        widget.bind("<Enter>", self._show)
        widget.bind("<Leave>", self._hide)

    def _show(self, _event):
        if self.tip_window:
            return
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 8
        theme = self.theme_getter()
        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        tw.configure(bg=theme["tooltip_bg"])
        label = tk.Label(tw, text=self.text, background=theme["tooltip_bg"],
                        foreground=theme["tooltip_fg"], font=("Segoe UI", 9),
                        padx=10, pady=6, wraplength=250, justify="left")
        label.pack()

    def _hide(self, _event):
        if self.tip_window:
            self.tip_window.destroy()
            self.tip_window = None


# ─── Основное приложение ────────────────────────────────────────────────────

class PassvexApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Passvex")
        self.root.geometry("540x580")
        self.root.minsize(480, 540)

        self.current_theme = "dark"
        self.theme = THEMES[self.current_theme]

        self._set_icon()
        self.root.configure(bg=self.theme["bg"])

        self._build_ui()
        self._gen_anim_id = None
        self._bar_anim_id = None

    def _set_icon(self):
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")
        if os.path.exists(icon_path):
            try:
                icon = tk.PhotoImage(file=icon_path)
                self.root.iconphoto(True, icon)
            except Exception:
                pass

    def _build_ui(self):
        # Заголовок
        header = tk.Frame(self.root, bg=self.theme["bg"])
        header.pack(fill="x", padx=20, pady=(15, 10))

        tk.Label(header, text="🔐 Passvex", font=("Segoe UI", 20, "bold"),
                bg=self.theme["bg"], fg=self.theme["accent"]).pack(side="left")

        # Компактная кнопка темы
        self.theme_btn = RoundedButton(
            header, text="", command=self._toggle_theme,
            bg=self.theme["surface_light"], fg=self.theme["fg"],
            font=("Segoe UI", 11), width=40, height=32
        )
        self.theme_btn.pack(side="right")
        Tooltip(self.theme_btn, "Переключить тему", lambda: self.theme)

        # Notebook
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=20, pady=10)

        self._style_notebook()

        self._build_generator_tab()
        self._build_checker_tab()

    def _style_notebook(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background=self.theme["bg"], borderwidth=0)
        style.configure("TNotebook.Tab", background=self.theme["surface"],
                       foreground=self.theme["fg"], padding=[20, 10],
                       font=("Segoe UI", 11))
        style.map("TNotebook.Tab",
                 background=[("selected", self.theme["accent"])],
                 foreground=[("selected", self.theme["btn_fg"])])

    def _build_generator_tab(self):
        tab = tk.Frame(self.notebook, bg=self.theme["bg"])
        self.notebook.add(tab, text="  Генератор  ")

        # Длина пароля
        length_frame = tk.Frame(tab, bg=self.theme["bg"])
        length_frame.pack(fill="x", padx=20, pady=(15, 8))

        tk.Label(length_frame, text="Длина пароля:", font=("Segoe UI", 11),
                bg=self.theme["bg"], fg=self.theme["fg"]).pack(side="left")

        self.length_var = tk.IntVar(value=16)
        self.length_label = tk.Label(length_frame, text="16",
                                    font=("Segoe UI", 11, "bold"),
                                    bg=self.theme["bg"], fg=self.theme["accent"],
                                    width=3)
        self.length_label.pack(side="right")

        self.length_slider = ttk.Scale(tab, from_=6, to=64, orient="horizontal",
                                      variable=self.length_var,
                                      command=self._on_slider_change)
        self.length_slider.pack(fill="x", padx=20, pady=(0, 15))
        Tooltip(self.length_slider, "Длина: 6–64 символа", lambda: self.theme)

        # Опции в закруглённой рамке
        opts_frame = RoundedFrame(tab, radius=12, bg=self.theme["surface"])
        opts_frame.pack(fill="x", padx=20, pady=10)
        opts_frame.configure(height=115)

        self.use_upper_var = tk.BooleanVar(value=True)
        self.use_digits_var = tk.BooleanVar(value=True)
        self.use_special_var = tk.BooleanVar(value=True)

        opts = [
            (self.use_upper_var, "Заглавные буквы (A-Z)", "Включить A-Z"),
            (self.use_digits_var, "Цифры (0-9)", "Включить цифры"),
            (self.use_special_var, "Спецсимволы (!@#$...)", "Включить спецсимволы"),
        ]

        for var, text, tip in opts:
            cb = tk.Checkbutton(opts_frame, text=text, variable=var,
                              font=("Segoe UI", 10), bg=self.theme["surface"],
                              fg=self.theme["fg"], selectcolor=self.theme["entry_bg"],
                              activebackground=self.theme["surface"])
            cb.pack(anchor="w", padx=15, pady=5)
            Tooltip(cb, tip, lambda: self.theme)

        # ─── Поле результата (ПЕРЕНЕСЕНО ВЫШЕ КНОПКИ) ─────────────────────
        result_frame = RoundedFrame(tab, radius=12, bg=self.theme["surface"])
        result_frame.pack(fill="x", padx=20, pady=10)
        result_frame.configure(height=48)

        self.gen_result_var = tk.StringVar(value="")
        self.gen_result_entry = tk.Entry(result_frame, textvariable=self.gen_result_var,
                                        font=("Consolas", 13), state="readonly",
                                        readonlybackground=self.theme["surface"],
                                        fg=self.theme["entry_fg"], bg=self.theme["surface"],
                                        bd=0, highlightthickness=0)
        self.gen_result_entry.pack(side="left", fill="x", expand=True, padx=12, pady=12)

        self.copy_btn = RoundedButton(result_frame, text="📋", command=self._copy_password,
                                     bg=self.theme["surface_light"], fg=self.theme["fg"],
                                     font=("Segoe UI", 11), width=42, height=36)
        self.copy_btn.pack(side="right", padx=8, pady=6)
        Tooltip(self.copy_btn, "Копировать пароль", lambda: self.theme)

        # Кнопка генерации (теперь ниже поля)
        self.gen_btn = RoundedButton(
            tab, text="⚡ Сгенерировать", command=self._generate,
            bg=self.theme["btn_bg"], fg=self.theme["btn_fg"],
            font=("Segoe UI", 12, "bold"), height=44
        )
        self.gen_btn.pack(fill="x", padx=20, pady=15)

        # Статус
        self.gen_status = tk.Label(tab, text="", font=("Segoe UI", 9),
                                  bg=self.theme["bg"], fg=self.theme["label_secondary"])
        self.gen_status.pack(pady=(5, 10))

    def _build_checker_tab(self):
        tab = tk.Frame(self.notebook, bg=self.theme["bg"])
        self.notebook.add(tab, text="  Проверка  ")

        # Поле ввода
        input_frame = RoundedFrame(tab, radius=12, bg=self.theme["surface"])
        input_frame.pack(fill="x", padx=20, pady=(15, 8))
        input_frame.configure(height=48)

        self.chk_entry_var = tk.StringVar()
        self.chk_entry = tk.Entry(input_frame, textvariable=self.chk_entry_var,
                                 font=("Consolas", 13), show="•",
                                 bg=self.theme["surface"], fg=self.theme["entry_fg"],
                                 bd=0, highlightthickness=0,
                                 insertbackground=self.theme["fg"])
        self.chk_entry.pack(fill="both", expand=True, padx=12, pady=12)
        Tooltip(self.chk_entry, "Введите пароль для проверки", lambda: self.theme)

        # Показать/скрыть
        self.show_var = tk.BooleanVar(value=False)
        self.show_cb = tk.Checkbutton(tab, text="Показать пароль", variable=self.show_var,
                                     command=self._toggle_show, font=("Segoe UI", 9),
                                     bg=self.theme["bg"], fg=self.theme["label_secondary"],
                                     selectcolor=self.theme["entry_bg"],
                                     activebackground=self.theme["bg"])
        self.show_cb.pack(anchor="w", padx=20, pady=(4, 10))

        # Кнопка проверки
        self.chk_btn = RoundedButton(tab, text="🔍 Проверить", command=self._check,
                                    bg=self.theme["btn_bg"], fg=self.theme["btn_fg"],
                                    font=("Segoe UI", 12, "bold"), height=44)
        self.chk_btn.pack(fill="x", padx=20, pady=10)

        # Полоса силы
        bar_frame = RoundedFrame(tab, radius=12, bg=self.theme["bar_bg"])
        bar_frame.pack(fill="x", padx=20, pady=10)
        bar_frame.configure(height=28)

        self.bar_canvas = tk.Canvas(bar_frame, height=28, bg=self.theme["bar_bg"],
                                   highlightthickness=0)
        self.bar_canvas.pack(fill="both", expand=True, padx=3, pady=3)
        self.bar_rect = self.bar_canvas.create_rectangle(0, 0, 0, 28,
                                                        fill=self.theme["bar_bg"], outline="")

        # Оценка
        self.rating_label = tk.Label(tab, text="", font=("Segoe UI", 14, "bold"),
                                    bg=self.theme["bg"], fg=self.theme["fg"])
        self.rating_label.pack(pady=(8, 4))

        # Детали
        self.details_label = tk.Label(tab, text="", font=("Segoe UI", 9),
                                     bg=self.theme["bg"], fg=self.theme["label_secondary"])
        self.details_label.pack(padx=20, pady=(2, 6))

        # Рекомендации
        self.rec_label = tk.Label(tab, text="", font=("Segoe UI", 9),
                                 bg=self.theme["bg"], fg=self.theme["fg"],
                                 justify="left", wraplength=480)
        self.rec_label.pack(padx=20, pady=(6, 15))

    # ─── Обработчики ──────────────────────────────────────────────────────────

    def _on_slider_change(self, _val):
        self.length_label.config(text=str(self.length_var.get()))

    def _generate(self):
        try:
            options = GenerationOptions(
                length=self.length_var.get(),
                use_digits=self.use_digits_var.get(),
                use_special=self.use_special_var.get(),
                use_uppercase=self.use_upper_var.get(),
                use_lowercase=True,
            )
            password = generate_password(options)
        except ValueError as e:
            messagebox.showwarning("Ошибка", str(e))
            return

        self.gen_result_var.set("")
        self.gen_result_entry.config(state="normal")
        self.gen_result_entry.delete(0, "end")
        self.gen_result_entry.config(state="readonly")

        if self._gen_anim_id:
            self.root.after_cancel(self._gen_anim_id)

        self._animate_reveal(password, 0)

        charset_info = []
        if self.use_upper_var.get():
            charset_info.append("A-Z")
        charset_info.append("a-z")
        if self.use_digits_var.get():
            charset_info.append("0-9")
        if self.use_special_var.get():
            charset_info.append("!@#...")
        self.gen_status.config(text=f"Алфавит: {' + '.join(charset_info)} | Длина: {len(password)}")

    def _animate_reveal(self, password: str, index: int):
        if index > len(password):
            self.gen_result_entry.config(state="readonly")
            return

        display = password[:index] + "█" * (len(password) - index)
        self.gen_result_var.set(display)
        self.gen_result_entry.config(state="normal")
        self.gen_result_entry.delete(0, "end")
        self.gen_result_entry.insert(0, display)
        self.gen_result_entry.config(state="readonly")

        delay = max(12, 40 - len(password) // 2)
        self._gen_anim_id = self.root.after(delay, self._animate_reveal, password, index + 1)

    def _copy_password(self):
        pwd = self.gen_result_var.get()
        if pwd and "█" not in pwd:
            self.root.clipboard_clear()
            self.root.clipboard_append(pwd)
            self.gen_status.config(text="✓ Скопировано в буфер обмена")
            self.root.after(2000, lambda: self.gen_status.config(text=""))
        else:
            messagebox.showinfo("Инфо", "Сначала сгенерируйте пароль.")

    def _check(self):
        password = self.chk_entry_var.get()
        if not password:
            messagebox.showinfo("Инфо", "Введите пароль для проверки.")
            return

        result = check_password(password)

        if self._bar_anim_id:
            self.root.after_cancel(self._bar_anim_id)
        self._animate_bar(0.0, result)

        self.rating_label.config(text=result.rating_label, fg=result.rating_color)
        self.details_label.config(
            text=f"Энтропия: {result.entropy} бит  •  Алфавит: {result.charset_size} симв.  •  Перебор: {result.brute_force_time}"
        )
        rec_text = "\n".join(f"• {r}" for r in result.recommendations)
        self.rec_label.config(text=rec_text)

    def _animate_bar(self, current: float, result: StrengthResult):
        target = result.bar_fraction
        step = 0.04

        if current >= target:
            current = target
        else:
            current += step

        color = self._interpolate_color(current, result.rating_color)

        width = self.bar_canvas.winfo_width()
        if width < 2:
            width = 480
        fill_width = int(width * current)

        self.bar_canvas.coords(self.bar_rect, 0, 0, fill_width, 28)
        self.bar_canvas.itemconfig(self.bar_rect, fill=color)

        if current < target:
            self._bar_anim_id = self.root.after(16, self._animate_bar, current, result)

    def _interpolate_color(self, fraction: float, target_color: str) -> str:
        r1, g1, b1 = 42, 42, 74
        r2, g2, b2 = self._hex_to_rgb(target_color)
        t = min(1.0, fraction / 0.3)
        r = int(r1 + (r2 - r1) * t)
        g = int(g1 + (g2 - g1) * t)
        b = int(b1 + (b2 - b1) * t)
        return f"#{r:02x}{g:02x}{b:02x}"

    @staticmethod
    def _hex_to_rgb(hex_color: str):
        hex_color = hex_color.lstrip("#")
        return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))

    def _toggle_show(self):
        if self.show_var.get():
            self.chk_entry.config(show="")
        else:
            self.chk_entry.config(show="•")

    def _toggle_theme(self):
        self.current_theme = "light" if self.current_theme == "dark" else "dark"
        self.theme = THEMES[self.current_theme]
        self.theme_btn.text = "🌙" if self.current_theme == "light" else "☀"
        self.theme_btn.btn_bg = self.theme["surface_light"]
        self.theme_btn.btn_fg = self.theme["fg"]
        self.theme_btn._draw()
        self._apply_theme()

    def _apply_theme(self):
        t = self.theme
        self.root.configure(bg=t["bg"])
        self._style_notebook()
        self._theme_widget(self.root, t)

    def _theme_widget(self, widget, t):
        try:
            widget.winfo_class()
        except tk.TclError:
            return

        if isinstance(widget, tk.Frame):
            try:
                widget.configure(bg=t["bg"])
            except tk.TclError:
                pass
        if isinstance(widget, tk.Label):
            try:
                widget.configure(bg=t["bg"])
            except tk.TclError:
                pass
        if isinstance(widget, tk.Checkbutton):
            try:
                widget.configure(bg=t["bg"], fg=t["fg"], selectcolor=t["entry_bg"],
                               activebackground=t["bg"])
            except tk.TclError:
                pass

        for child in widget.winfo_children():
            self._theme_widget(child, t)

    def run(self):
        self.root.mainloop()