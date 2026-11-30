"""Paleta, tipografia y widgets compartidos de la interfaz de Voicez Nova."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

# --- Colores ---------------------------------------------------------------
BG = "#0f1216"
SURFACE = "#151a20"
CARD = "#1a2028"
ELEVATED = "#222a34"
INPUT = "#10151b"
BORDER = "#2a333f"
TEXT = "#e7eaf0"
TEXT_MUTED = "#97a2b2"
TEXT_FAINT = "#687383"
ACCENT = "#4c8dff"
ACCENT_HOVER = "#6ba0ff"
SUCCESS = "#3fb950"
SUCCESS_BG = "#238636"
SUCCESS_HOVER = "#2ea043"
DANGER = "#f85149"
WARNING = "#d9a53a"

FONT = "Segoe UI"
MONO = "Consolas"


def font(size: int = 9, weight: str = "normal") -> tuple:
    return (FONT, size, weight)


def mono_font(size: int = 9, weight: str = "normal") -> tuple:
    return (MONO, size, weight)


def configure_styles(root: tk.Misc) -> None:
    """Configure ttk widgets so they match the dark theme."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "Nova.TCombobox",
        fieldbackground=ELEVATED,
        background=ELEVATED,
        foreground=TEXT,
        arrowcolor=TEXT_MUTED,
        bordercolor=BORDER,
        lightcolor=ELEVATED,
        darkcolor=ELEVATED,
        padding=(8, 4),
        relief="flat",
    )
    style.map(
        "Nova.TCombobox",
        fieldbackground=[("readonly", ELEVATED), ("disabled", SURFACE)],
        foreground=[("readonly", TEXT), ("disabled", TEXT_FAINT)],
        selectbackground=[("readonly", ELEVATED)],
        selectforeground=[("readonly", TEXT)],
        bordercolor=[("focus", ACCENT)],
        arrowcolor=[("active", TEXT)],
    )

    style.configure(
        "Nova.Vertical.TScrollbar",
        background=ELEVATED,
        troughcolor=BG,
        bordercolor=BG,
        arrowcolor=TEXT_MUTED,
        lightcolor=ELEVATED,
        darkcolor=ELEVATED,
        width=10,
        arrowsize=12,
    )
    style.map("Nova.Vertical.TScrollbar", background=[("active", BORDER)])

    style.configure(
        "Nova.Horizontal.TProgressbar",
        troughcolor=ELEVATED,
        background=ACCENT,
        bordercolor=ELEVATED,
        lightcolor=ACCENT,
        darkcolor=ACCENT,
        thickness=8,
    )

    root.option_add("*TCombobox*Listbox.background", ELEVATED)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", "#264f8f")
    root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
    root.option_add("*TCombobox*Listbox.borderWidth", 0)
    root.option_add("*TCombobox*Listbox.font", font(9))


_PALETTES = {
    "primary": (ACCENT, "#ffffff", ACCENT_HOVER),
    "success": (SUCCESS_BG, "#ffffff", SUCCESS_HOVER),
    "secondary": (ELEVATED, TEXT, BORDER),
    "ghost": (CARD, TEXT_MUTED, ELEVATED),
    "danger": ("#3a2124", "#ffb4ae", "#4a2a2d"),
}


class Button(tk.Button):
    """Flat button with a subtle hover colour that survives later changes."""

    def __init__(self, master, text: str = "", command=None, kind: str = "secondary",
                 small: bool = False, **kwargs):
        base, fg, hover = _PALETTES.get(kind, _PALETTES["secondary"])
        super().__init__(
            master,
            text=text,
            command=command,
            bg=base,
            fg=fg,
            activebackground=hover,
            activeforeground=fg,
            disabledforeground=TEXT_FAINT,
            font=font(8 if small else 9, "bold"),
            relief=tk.FLAT,
            bd=0,
            highlightthickness=0,
            cursor="hand2",
            padx=10 if small else 14,
            pady=3 if small else 6,
            **kwargs,
        )
        self._base_bg = base
        self._hover_bg = hover
        self.bind("<Enter>", self._on_enter, add="+")
        self.bind("<Leave>", self._on_leave, add="+")

    def _on_enter(self, _event=None):
        if str(self["state"]) != tk.DISABLED:
            super().configure(bg=self._hover_bg)

    def _on_leave(self, _event=None):
        if str(self["state"]) != tk.DISABLED:
            super().configure(bg=self._base_bg)

    def set_colors(self, base: str, fg: str | None = None, hover: str | None = None) -> None:
        self._base_bg = base
        self._hover_bg = hover or base
        super().configure(bg=base, activebackground=self._hover_bg)
        if fg is not None:
            super().configure(fg=fg, activeforeground=fg)


def button(parent, text: str, command, kind: str = "secondary",
           small: bool = False, **kwargs) -> Button:
    return Button(parent, text=text, command=command, kind=kind, small=small, **kwargs)


class Card(tk.Frame):
    """Panel with a one-pixel border, title, subtitle and optional header action."""

    def __init__(self, master, title: str | None = None, subtitle: str | None = None,
                 action: tuple[str, object] | None = None, padding=(18, 16), **kwargs):
        super().__init__(
            master,
            bg=CARD,
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=BORDER,
            **kwargs,
        )
        self.body = tk.Frame(self, bg=CARD)
        self.body.pack(fill=tk.BOTH, expand=True, padx=padding[0], pady=padding[1])

        if title or subtitle:
            head = tk.Frame(self.body, bg=CARD)
            head.pack(fill=tk.X, pady=(0, 12))
            texts = tk.Frame(head, bg=CARD)
            texts.pack(side=tk.LEFT, fill=tk.X, expand=True)
            if title:
                tk.Label(texts, text=title, bg=CARD, fg=TEXT, font=font(11, "bold"),
                         anchor=tk.W).pack(fill=tk.X)
            if subtitle:
                tk.Label(texts, text=subtitle, bg=CARD, fg=TEXT_MUTED, font=font(8),
                         anchor=tk.W).pack(fill=tk.X, pady=(2, 0))
            if action:
                label, command = action
                button(head, label, command, kind="ghost", small=True).pack(side=tk.RIGHT, pady=1)


class ScrollFrame(tk.Frame):
    """Vertically scrollable container that exposes its inner frame."""

    def __init__(self, master, bg: str = CARD):
        super().__init__(master, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0,
                                width=260, height=160)
        self.vsb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.canvas.yview,
                                 style="Nova.Vertical.TScrollbar")
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.vsb.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

    def _on_inner_configure(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfigure(self._window, width=event.width)

    def _on_wheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def bind_wheel_tree(self, widget=None) -> None:
        """Bind the mouse wheel on every child so scrolling feels natural."""
        for child in (widget or self.inner).winfo_children():
            child.bind("<MouseWheel>", self._on_wheel, add="+")
            self.bind_wheel_tree(child)


def text_area(parent, *, height: int = 6, state: str = tk.NORMAL,
              wrap: str = tk.WORD, mono: bool = False):
    """Return (wrapper, text widget) styled as an inset editor."""
    wrapper = tk.Frame(parent, bg=INPUT, highlightthickness=1, highlightbackground=BORDER)
    text = tk.Text(
        wrapper,
        height=height,
        width=1,
        wrap=wrap,
        bg=INPUT,
        fg=TEXT,
        insertbackground=TEXT,
        selectbackground="#264f8f",
        selectforeground="#ffffff",
        font=mono_font(9) if mono else font(10),
        relief=tk.FLAT,
        bd=0,
        highlightthickness=0,
        padx=10,
        pady=8,
        undo=True,
        state=state,
        spacing1=1,
        spacing3=2,
    )
    sb = ttk.Scrollbar(wrapper, orient=tk.VERTICAL, command=text.yview,
                       style="Nova.Vertical.TScrollbar")
    text.configure(yscrollcommand=sb.set)
    text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(1, 0), pady=1)
    sb.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 1), pady=1)
    return wrapper, text


def listbox(parent, **kwargs) -> tk.Listbox:
    options = dict(
        bg=INPUT,
        fg=TEXT,
        selectbackground="#264f8f",
        selectforeground="#ffffff",
        font=font(9),
        relief=tk.FLAT,
        bd=0,
        highlightthickness=1,
        highlightbackground=BORDER,
        highlightcolor=BORDER,
        activestyle="none",
    )
    options.update(kwargs)
    return tk.Listbox(parent, **options)
