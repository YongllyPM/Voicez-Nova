import tkinter as tk
from tkinter import messagebox, ttk, filedialog
import re
import threading
import time
import os
import sys
import urllib.request
import subprocess
import ctypes
from collections import OrderedDict
import updater
import ui_theme as theme

try:
    import win32com.client
    import pythoncom
    SAPI_AVAILABLE = True
except ImportError:
    SAPI_AVAILABLE = False


class VoicezNova:
    def __init__(self, root):
        self.root = root
        self.root.title("Voicez Nova")
        self.root.geometry("1000x740")
        self.root.minsize(880, 700)
        self.root.resizable(True, True)
        self.root.configure(bg=theme.BG)

        self.voices = []
        self.characters = []
        self.voice_assignments = {}
        self.character_vars = {}
        self.rate = 0
        self.playback_stop = False
        self.skip_requested = False
        self.splash = None
        self.update_check_in_progress = False
        self.update_window_open = False
        self.update_check_interval_ms = 6 * 60 * 60 * 1000  # cada 6 horas
        self.update_state = "idle"
        self.pending_update = None
        self.update_error = None
        self.update_center = None
        self.skipped_version = None
        self.last_check_text = None
        self.detect_voices()

        self.build_gui()
        if self.voices:
            self.populate_reference()
        self.show_splash()
        self.root.after(1500, lambda: self.check_for_updates(silent=True))
        self.root.after(self.update_check_interval_ms, self._periodic_update_check)

    def _periodic_update_check(self):
        self.check_for_updates(silent=True)
        self.root.after(self.update_check_interval_ms, self._periodic_update_check)

    def show_splash(self):
        splash = tk.Toplevel(self.root)
        self.splash = splash
        splash.title("")
        splash.geometry("380x250")
        splash.configure(bg=theme.SURFACE)
        splash.resizable(False, False)
        splash.overrideredirect(True)
        splash.attributes("-topmost", True)
        splash.transient(self.root)

        self.root.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - 380) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - 250) // 2
        splash.geometry(f"+{x}+{y}")

        border = tk.Frame(splash, bg=theme.SURFACE, highlightthickness=1,
                          highlightbackground=theme.BORDER)
        border.pack(fill=tk.BOTH, expand=True)

        badge = tk.Frame(border, bg=theme.ACCENT, width=48, height=48)
        badge.pack(pady=(24, 12))
        badge.pack_propagate(False)
        tk.Label(badge, text="VN", bg=theme.ACCENT, fg="#ffffff",
                 font=theme.font(14, "bold")).pack(expand=True)

        tk.Label(border, text="Voicez Nova", font=theme.font(20, "bold"),
                 bg=theme.SURFACE, fg=theme.TEXT).pack()

        tk.Label(border,
                 text=f"Version {updater.APP_VERSION} · {updater.get_arch_display_name(updater.get_app_architecture())}",
                 font=theme.font(9), bg=theme.SURFACE, fg=theme.TEXT_MUTED).pack(pady=(4, 14))

        tk.Frame(border, bg=theme.BORDER, height=1, width=220).pack()

        tk.Label(border, text="Creado por YongllyPM", font=theme.font(9),
                 bg=theme.SURFACE, fg=theme.TEXT_MUTED).pack(pady=(14, 3))

        tk.Label(border, text="\u00a9 2026 Yonglly. Todos los derechos reservados.",
                 font=theme.font(8), bg=theme.SURFACE, fg=theme.TEXT_FAINT).pack()

        theme.button(border, "Cerrar", splash.destroy, kind="secondary", small=True).pack(pady=(12, 0))

        def _dismiss(_event=None):
            try:
                if splash.winfo_exists():
                    splash.destroy()
            except tk.TclError:
                pass

        def _bind_dismiss(widget):
            if isinstance(widget, tk.Button):
                return
            widget.bind("<Button-1>", _dismiss)
            for child in widget.winfo_children():
                _bind_dismiss(child)

        _bind_dismiss(splash)
        _bind_dismiss(border)

        def _close_splash():
            try:
                if splash.winfo_exists():
                    splash.destroy()
            except tk.TclError:
                pass

        splash.after(10000, _close_splash)

    def detect_voices(self):
        if not SAPI_AVAILABLE:
            messagebox.showwarning("Advertencia", "pywin32 no instalado. Solo disponible el modo formateo.")
            return
        try:
            pythoncom.CoInitialize()
            speaker = win32com.client.Dispatch("SAPI.SpVoice")
            self.voices = [(v.GetDescription(), v.Id) for v in speaker.GetVoices()]
            speaker = None
        except Exception:
            self.voices = []
        finally:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass

    def build_gui(self):
        theme.configure_styles(self.root)

        # --- Cabecera -----------------------------------------------------
        header = tk.Frame(self.root, bg=theme.SURFACE, height=68)
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        brand = tk.Frame(header, bg=theme.SURFACE)
        brand.pack(side=tk.LEFT, padx=(20, 0), pady=13)

        badge = tk.Frame(brand, bg=theme.ACCENT, width=40, height=40)
        badge.pack(side=tk.LEFT)
        badge.pack_propagate(False)
        tk.Label(badge, text="VN", bg=theme.ACCENT, fg="#ffffff",
                 font=theme.font(11, "bold")).pack(expand=True)

        titles = tk.Frame(brand, bg=theme.SURFACE)
        titles.pack(side=tk.LEFT, padx=(11, 0))
        tk.Label(titles, text="Voicez Nova", bg=theme.SURFACE, fg=theme.TEXT,
                 font=theme.font(14, "bold"), anchor=tk.W).pack(fill=tk.X)
        tk.Label(titles, text="Texto a voz multipersonaje", bg=theme.SURFACE,
                 fg=theme.TEXT_MUTED, font=theme.font(8), anchor=tk.W).pack(fill=tk.X)

        self.update_pill = tk.Frame(header, bg=theme.ELEVATED, cursor="hand2",
                                    highlightthickness=1, highlightbackground=theme.BORDER)
        self.update_pill.pack(side=tk.RIGHT, padx=(0, 20), pady=16)

        self._pill_inner = tk.Frame(self.update_pill, bg=theme.ELEVATED)
        self._pill_inner.pack(padx=12, pady=6)
        self.update_dot = tk.Label(self._pill_inner, text="\u25cf", bg=theme.ELEVATED,
                                   fg=theme.TEXT_FAINT, font=theme.font(9))
        self.update_dot.pack(side=tk.LEFT, padx=(0, 7))
        self.update_label = tk.Label(self._pill_inner, text="Comprobar actualizaciones",
                                     bg=theme.ELEVATED, fg=theme.TEXT,
                                     font=theme.font(9, "bold"))
        self.update_label.pack(side=tk.LEFT)
        tk.Label(self._pill_inner, text="\u203a", bg=theme.ELEVATED, fg=theme.TEXT_FAINT,
                 font=theme.font(11)).pack(side=tk.LEFT, padx=(7, 0))

        self._pill_widgets = []
        for widget in (self.update_pill, self._pill_inner, self.update_dot, self.update_label):
            self._pill_widgets.append(widget)
            widget.bind("<Button-1>", lambda e: self.open_update_center())
            widget.bind("<Enter>", lambda e: self._hover_pill(True))
            widget.bind("<Leave>", lambda e: self._hover_pill(False))
        for child in self._pill_inner.winfo_children():
            child.bind("<Button-1>", lambda e: self.open_update_center())
            child.bind("<Enter>", lambda e: self._hover_pill(True))
            child.bind("<Leave>", lambda e: self._hover_pill(False))

        tk.Frame(self.root, bg=theme.BORDER, height=1).pack(fill=tk.X)

        # --- Contenido principal -----------------------------------------
        content = tk.Frame(self.root, bg=theme.BG)
        content.pack(fill=tk.BOTH, expand=True, padx=18, pady=14)
        content.grid_columnconfigure(0, weight=3, uniform="nova")
        content.grid_columnconfigure(1, weight=2, uniform="nova")
        content.grid_rowconfigure(0, weight=1)

        left = tk.Frame(content, bg=theme.BG)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(0, weight=3)
        left.grid_rowconfigure(1, weight=2)

        right = tk.Frame(content, bg=theme.BG)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(0, weight=1)

        convo = theme.Card(left, title="Conversaci\u00f3n",
                           subtitle="Un personaje por l\u00ednea, con el formato  Nombre: texto")
        convo.grid(row=0, column=0, sticky="nsew")

        editor_wrap, self.txt_input = theme.text_area(convo.body, height=10)
        editor_wrap.pack(fill=tk.BOTH, expand=True)
        self.txt_input.insert("1.0", "Pedro: Hi, how are you?\n"
                                     "Juana: I'm good, thanks!\n"
                                     "Pedro: What's your name?\n"
                                     "Juana: My name is Juana, nice to meet you.")

        convo_actions = tk.Frame(convo.body, bg=theme.CARD)
        convo_actions.pack(fill=tk.X, pady=(12, 0))
        self.btn_paste = theme.button(convo_actions, "Pegar",
                                      self.paste_from_clipboard, kind="secondary")
        self.btn_paste.pack(side=tk.LEFT)
        self.btn_parse = theme.button(convo_actions, "Detectar personajes",
                                      self.parse_conversation, kind="primary")
        self.btn_parse.pack(side=tk.LEFT, padx=(8, 0))
        theme.button(convo_actions, "Limpiar", self.clear_conversation,
                     kind="ghost", small=True).pack(side=tk.LEFT, padx=(8, 0))
        tk.Label(convo_actions, text="Las voces se asignan autom\u00e1ticamente",
                 bg=theme.CARD, fg=theme.TEXT_FAINT,
                 font=theme.font(8)).pack(side=tk.LEFT, padx=(12, 0))

        preview = theme.Card(left, title="Vista previa",
                             subtitle="Texto formateado para Balabolka u otro reproductor",
                             action=("Copiar", self.copy_formatted))
        preview.grid(row=1, column=0, sticky="nsew", pady=(14, 0))

        output_wrap, self.txt_output = theme.text_area(preview.body, height=5,
                                                       state=tk.DISABLED, mono=True)
        output_wrap.pack(fill=tk.BOTH, expand=True)

        voices_card = theme.Card(right, title="Voces de personajes",
                                 subtitle="Elige una voz para cada personaje",
                                 action=("Gestionar", self.open_voice_manager))
        voices_card.grid(row=0, column=0, sticky="nsew")
        # Acceso rápido al catálogo de voces (dentro de Gestión de voces)
        voices_actions = tk.Frame(voices_card.body, bg=theme.CARD)
        voices_actions.pack(fill=tk.X, pady=(0, 8))
        theme.button(voices_actions, "Cat\u00e1logo de voces", self.open_voice_catalog,
                     kind="secondary", small=True).pack(side=tk.LEFT)
        theme.button(voices_actions, "Actualizar voces", self.refresh_voices_after_install,
                     kind="ghost", small=True).pack(side=tk.LEFT, padx=(6, 0))

        self.voice_scroll = theme.ScrollFrame(voices_card.body, bg=theme.CARD)
        self.voice_scroll.pack(fill=tk.BOTH, expand=True)
        self.voice_container = self.voice_scroll.inner
        self.voice_scroll.canvas.bind("<MouseWheel>", self.voice_scroll._on_wheel)

        playback = theme.Card(right, title="Reproducci\u00f3n",
                              subtitle="Escucha antes de exportar")
        playback.grid(row=1, column=0, sticky="nsew", pady=(14, 0))

        speed_row = tk.Frame(playback.body, bg=theme.CARD)
        speed_row.pack(fill=tk.X)
        tk.Label(speed_row, text="Velocidad", bg=theme.CARD, fg=theme.TEXT_MUTED,
                 font=theme.font(9)).pack(side=tk.LEFT)

        self.speed_entries = []
        for i in range(-10, 11):
            if i == -10:
                label = "Lento (-10)"
            elif i == 0:
                label = "Normal (0) \u2605"
            elif i == 10:
                label = "R\u00e1pido (+10)"
            else:
                label = str(i)
            self.speed_entries.append((i, label))

        self.rate_var = tk.StringVar()
        self.speed_combo = ttk.Combobox(speed_row, textvariable=self.rate_var,
                                        values=[l for _, l in self.speed_entries],
                                        state="readonly", font=theme.font(9), width=18,
                                        style="Nova.TCombobox")
        self.speed_combo.current(10)
        self.speed_combo.pack(side=tk.RIGHT)
        self.speed_combo.bind("<<ComboboxSelected>>", self.on_rate_change)

        self.lbl_speed_rec = tk.Label(playback.body, text="\u2605 Velocidad recomendada",
                                      font=theme.font(8), bg=theme.CARD, fg=theme.SUCCESS)
        self.lbl_speed_rec.pack(anchor=tk.E, pady=(3, 10))

        self.progress_bar = ttk.Progressbar(playback.body, mode="determinate",
                                            style="Nova.Horizontal.TProgressbar")
        self.progress_bar.pack(fill=tk.X)

        progress_row = tk.Frame(playback.body, bg=theme.CARD)
        progress_row.pack(fill=tk.X, pady=(6, 12))
        self.lbl_progress = tk.Label(progress_row, text="0 / 0", font=theme.font(8),
                                     bg=theme.CARD, fg=theme.TEXT_MUTED, anchor=tk.W)
        self.lbl_progress.pack(side=tk.LEFT)
        self.btn_prev_line = theme.button(progress_row, "\u25c0 Anterior", self.skip_prev,
                                          kind="ghost", small=True, state=tk.DISABLED)
        self.btn_prev_line.pack(side=tk.RIGHT, padx=(0, 6))
        self.btn_next_line = theme.button(progress_row, "Siguiente \u25b6", self.skip_next,
                                          kind="ghost", small=True, state=tk.DISABLED)
        self.btn_next_line.pack(side=tk.RIGHT)

        transport = tk.Frame(playback.body, bg=theme.CARD)
        transport.pack(fill=tk.X)
        self.btn_play = theme.button(transport, "\u25b6  Reproducir", self.play_conversation,
                                     kind="primary")
        self.btn_play.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.btn_stop = theme.button(transport, "Detener", self.stop_playback,
                                     kind="danger", state=tk.DISABLED)
        self.btn_stop.pack(side=tk.LEFT, padx=(8, 0))

        self.btn_audio = theme.button(playback.body, "Generar audio",
                                      self.start_generate_audio, kind="success")
        self.btn_audio.pack(fill=tk.X, pady=(12, 0))

        # --- Barra de estado ---------------------------------------------
        tk.Frame(self.root, bg=theme.BORDER, height=1).pack(fill=tk.X)
        status_frame = tk.Frame(self.root, bg=theme.SURFACE, height=32)
        status_frame.pack(fill=tk.X)
        status_frame.pack_propagate(False)
        self.lbl_status = tk.Label(status_frame, text="Listo",
                                   bg=theme.SURFACE, fg=theme.TEXT_MUTED,
                                   font=theme.font(8), anchor=tk.W, padx=18)
        self.lbl_status.pack(side=tk.LEFT, fill=tk.X, expand=True)

        arch_label = updater.get_arch_display_name(updater.get_app_architecture())
        self.lbl_version = tk.Label(status_frame,
                                    text=f"v{updater.APP_VERSION}  \u00b7  {arch_label}",
                                    bg=theme.SURFACE, fg=theme.TEXT_FAINT,
                                    font=theme.font(8), padx=18)
        self.lbl_version.pack(side=tk.RIGHT)
        self._refresh_update_pill()

    def populate_reference(self):
        for widget in self.voice_container.winfo_children():
            widget.destroy()

        if not self.voices:
            tk.Label(self.voice_container,
                     text="No se detectaron voces SAPI5 en el sistema.",
                     bg=theme.CARD, fg=theme.WARNING, font=theme.font(9),
                     anchor=tk.W, justify=tk.LEFT, wraplength=320).pack(fill=tk.X, pady=4)
            return

        for desc, _vid in self.voices:
            row = tk.Frame(self.voice_container, bg=theme.INPUT,
                           highlightthickness=1, highlightbackground=theme.BORDER)
            row.pack(fill=tk.X, pady=(0, 6))
            tk.Label(row, text="\u25cf", bg=theme.INPUT, fg=theme.SUCCESS,
                     font=theme.font(8)).pack(side=tk.LEFT, padx=(10, 7))
            tk.Label(row, text=desc, bg=theme.INPUT, fg=theme.TEXT,
                     font=theme.font(9), anchor=tk.W).pack(side=tk.LEFT, fill=tk.X,
                                                           expand=True, pady=7)
            theme.button(row, "Probar", lambda d=desc: self.preview_voice(d),
                         kind="ghost", small=True).pack(side=tk.RIGHT, padx=6, pady=4)
        self.voice_scroll.bind_wheel_tree()

    def parse_conversation(self):
        text = self.txt_input.get("1.0", tk.END).strip()
        if not text:
            messagebox.showwarning("Sin texto", "Pega una conversacion primero.")
            return

        lines = text.split("\n")
        chars = OrderedDict()
        parsed_lines = []
        pattern = re.compile(r"^\s*([A-Za-z\s]+?)\s*:\s*(.+)")

        for line in lines:
            line = line.strip()
            if not line:
                continue
            m = pattern.match(line)
            if m:
                name = m.group(1).strip()
                dialogue = m.group(2).strip()
                chars[name] = None
                parsed_lines.append((name, dialogue))
            else:
                parsed_lines.append((None, line))

        self.characters = list(chars.keys())
        self.parsed_lines = parsed_lines

        if not self.characters:
            self.set_status("No se detectaron personajes. Usa: Nombre: texto")
            messagebox.showwarning("Formato incorrecto",
                                   "No encontre personajes.\nUsa: Nombre: texto")
            return

        self.set_status(f"Detectados: {', '.join(self.characters)}")
        self.build_voice_assignments()
        if self.voices:
            self.auto_assign_voices()
        self.update_preview()

    def build_voice_assignments(self):
        for widget in self.voice_container.winfo_children():
            widget.destroy()
        self.character_vars = {}

        if not self.voices:
            tk.Label(self.voice_container,
                     text="No hay voces SAPI5 disponibles. Usa \u00abGestionar\u00bb para instalar una.",
                     bg=theme.CARD, fg=theme.WARNING, font=theme.font(9),
                     anchor=tk.W, justify=tk.LEFT, wraplength=320).pack(fill=tk.X, pady=4)
            return

        names = [v[0] for v in self.voices]
        for char in self.characters:
            row = tk.Frame(self.voice_container, bg=theme.INPUT,
                           highlightthickness=1, highlightbackground=theme.BORDER)
            row.pack(fill=tk.X, pady=(0, 8))

            top = tk.Frame(row, bg=theme.INPUT)
            top.pack(fill=tk.X, padx=9, pady=(7, 5))
            tk.Label(top, text=char, bg=theme.INPUT, fg=theme.TEXT,
                     font=theme.font(9, "bold"), anchor=tk.W).pack(side=tk.LEFT)

            var = tk.StringVar()
            self.character_vars[char] = var

            theme.button(top, "\u25b6 Probar", lambda v=var: self.preview_voice(v.get()),
                         kind="ghost", small=True).pack(side=tk.RIGHT)

            cmb = ttk.Combobox(row, textvariable=var, values=names, state="readonly",
                               font=theme.font(9), style="Nova.TCombobox")
            cmb.pack(fill=tk.X, padx=9, pady=(0, 8))
            cmb.bind("<<ComboboxSelected>>", lambda e, c=char: self.on_voice_change())
        self.voice_scroll.bind_wheel_tree()

    def auto_assign_voices(self):
        voice_names = [v[0] for v in self.voices]
        for i, char in enumerate(self.characters):
            idx = i % len(voice_names)
            if char in self.character_vars:
                self.character_vars[char].set(voice_names[idx])

    def on_voice_change(self):
        self.update_preview()

    def preview_voice(self, voice_name):
        if not voice_name or not SAPI_AVAILABLE:
            return
        t = threading.Thread(target=self._play_preview, args=(voice_name,), daemon=True)
        t.start()

    def _play_preview(self, voice_name):
        pythoncom.CoInitialize()
        try:
            speaker = win32com.client.Dispatch("SAPI.SpVoice")
            voices = speaker.GetVoices()
            for i in range(voices.Count):
                if voices.Item(i).GetDescription() == voice_name:
                    speaker.Voice = voices.Item(i)
                    break
            speaker.Speak(f"Hello, this is {voice_name}. Welcome to Voicez Nova.", 1)
            speaker.WaitUntilDone(30000)
            speaker = None
        finally:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass

    def check_for_updates(self, silent=True):
        if updater.UPDATE_APPLIED:
            self.update_state = "applied"
            self._refresh_update_pill()
            self._refresh_update_center()
            if not silent:
                messagebox.showinfo(
                    "Actualización instalada",
                    "La actualización ya se instaló.\n\n"
                    "Cierra Voicez Nova y vuelve a abrirlo para usar la nueva versión.",
                )
            return
        if self.update_check_in_progress:
            if not silent:
                self.set_status("Ya se está comprobando si hay actualizaciones...")
                self._refresh_update_center()
            return
        if self.update_window_open:
            if not silent:
                self.set_status("Hay una ventana de actualización abierta.")
            return

        self.update_check_in_progress = True
        self.update_state = "checking"
        self.update_error = None
        self._refresh_update_pill()
        self._refresh_update_center()
        if not silent:
            self.set_status("Buscando actualizaciones...")

        def worker():
            info = None
            error = None
            try:
                info = updater.fetch_latest_update()
            except Exception as exc:
                error = exc
            try:
                self.root.after(0, lambda: self._on_update_check_done(info, error, silent))
            except (tk.TclError, RuntimeError):
                pass

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_check_done(self, info, error, silent):
        self.update_check_in_progress = False
        self.last_check_text = time.strftime("%H:%M")

        if error is not None:
            self.update_error = str(error)
            self.update_state = "available" if self.pending_update is not None else "error"
            self._refresh_update_pill()
            self._refresh_update_center()
            if not silent:
                self.set_status("No se pudo comprobar actualizaciones. Revisa tu conexión.")
            return

        self.update_error = None

        if info is None:
            self.update_state = "up_to_date"
            self.pending_update = None
            self.skipped_version = None
            self._refresh_update_pill()
            self._refresh_update_center()
            if not silent:
                self.set_status(
                    f"Ya tienes la versión más reciente (v{updater.APP_VERSION}, "
                    f"{updater.get_arch_display_name(updater.get_app_architecture())})."
                )
            return

        self.update_state = "available"
        self.pending_update = info
        self._refresh_update_pill()
        self._refresh_update_center()
        self.set_status(f"Nueva versión disponible: v{info.version}")

        if self.update_window_open:
            return
        if silent and self.skipped_version == info.version:
            return
        if not silent and self.update_center is not None:
            return

        self._dismiss_splash()
        self.update_window_open = True
        updater.UpdateAvailableDialog(
            self.root,
            info,
            on_accept=self._open_update_progress,
            on_skip=self._on_update_skipped,
        )

    def _dismiss_splash(self):
        if getattr(self, "splash", None) is not None:
            try:
                if self.splash.winfo_exists():
                    self.splash.destroy()
            except tk.TclError:
                pass

    def _open_update_progress(self, info):
        self.pending_update = info
        self.update_window_open = True
        if self.update_center is not None:
            self.update_center.close(immediate=True)
            self.update_center = None
        updater.UpdateProgressWindow(
            self.root,
            info,
            on_closed=self._on_update_window_closed,
        )

    def _on_update_skipped(self):
        self.update_window_open = False
        info = self.pending_update
        if info is not None:
            self.skipped_version = info.version
            self.set_status(f"Actualización v{info.version} disponible cuando quieras.")
        self._refresh_update_pill()
        self._refresh_update_center()

    def _on_update_window_closed(self):
        self.update_window_open = False
        if updater.UPDATE_APPLIED:
            self.update_state = "applied"
            self.pending_update = None
            self.set_status("Actualización instalada. Cierra y vuelve a abrir Voicez Nova.")
        else:
            self.set_status("Listo")
        self._refresh_update_pill()
        self._refresh_update_center()

    # --- Estado del botón de actualizaciones ----------------------------
    def _update_status_info(self):
        """Return (text, dot colour, label colour) for the current state."""
        state = self.update_state
        if state == "checking":
            return ("Comprobando...", theme.ACCENT, theme.TEXT_MUTED)
        if state == "available" and self.pending_update is not None:
            return (f"Actualización v{self.pending_update.version}",
                    theme.ACCENT, theme.ACCENT)
        if state == "up_to_date":
            return (f"Actualizado · v{updater.APP_VERSION}", theme.SUCCESS, theme.TEXT)
        if state == "error":
            return ("Sin conexión", theme.DANGER, theme.TEXT_MUTED)
        if state == "applied":
            return ("Reinicia para actualizar", theme.WARNING, theme.WARNING)
        return ("Comprobar actualizaciones", theme.TEXT_FAINT, theme.TEXT)

    def _refresh_update_pill(self):
        if not hasattr(self, "update_label"):
            return
        text, dot, fg = self._update_status_info()
        self.update_label.config(text=text, fg=fg)
        self.update_dot.config(fg=dot)
        border = theme.ACCENT if self.update_state == "available" else theme.BORDER
        self.update_pill.config(highlightbackground=border, highlightcolor=border)

    def _hover_pill(self, inside):
        if not hasattr(self, "update_pill"):
            return
        color = theme.CARD if inside else theme.ELEVATED
        for widget in self._pill_widgets:
            try:
                widget.config(bg=color)
            except tk.TclError:
                pass
        for child in self._pill_inner.winfo_children():
            try:
                child.config(bg=color)
            except tk.TclError:
                pass

    def open_update_center(self):
        if self.update_window_open:
            return
        if self.update_center is not None:
            try:
                if self.update_center.win.winfo_exists():
                    self.update_center.win.deiconify()
                    self.update_center.win.lift()
                    self.update_center.win.focus_force()
                    self._refresh_update_center()
                    return
            except tk.TclError:
                pass
            self.update_center = None
        self.update_center = UpdateCenterWindow(self.root, self)
        self._refresh_update_center()
        if self.update_state in ("idle", "error"):
            self.check_for_updates(silent=False)

    def _refresh_update_center(self):
        center = getattr(self, "update_center", None)
        if center is None:
            return
        try:
            if center.win.winfo_exists():
                center.refresh()
        except tk.TclError:
            self.update_center = None

    def paste_from_clipboard(self):
        try:
            text = self.root.clipboard_get()
        except tk.TclError:
            self.set_status("El portapapeles est\u00e1 vac\u00edo o no tiene texto.")
            return
        if not text:
            self.set_status("El portapapeles est\u00e1 vac\u00edo.")
            return
        self.txt_input.delete("1.0", tk.END)
        self.txt_input.insert("1.0", text)
        self.set_status("Texto pegado desde el portapapeles.")

    def clear_conversation(self):
        self.txt_input.delete("1.0", tk.END)
        self.txt_output.config(state=tk.NORMAL)
        self.txt_output.delete("1.0", tk.END)
        self.txt_output.config(state=tk.DISABLED)
        for widget in self.voice_container.winfo_children():
            widget.destroy()
        self.characters = []
        self.parsed_lines = []
        self.character_vars = {}
        self.update_progress_ui(0, 0)
        self.populate_reference()
        self.set_status("Conversaci\u00f3n limpiada.")

    def open_voice_manager(self):
        VoiceManagerWindow(self.root, self)

    def open_voice_catalog(self):
        VoiceManagerWindow(self.root, self, focus="catalog")

    def get_formatted_text(self):
        if not hasattr(self, "parsed_lines"):
            self.parse_conversation()
            return ""

        lines_out = []
        voice_map = {}
        for char in self.characters:
            if char in self.character_vars:
                vname = self.character_vars[char].get()
                voice_map[char] = self.find_voice_name(vname)

        for name, dialogue in self.parsed_lines:
            if name and name in voice_map and voice_map[name]:
                vname = voice_map[name]
                lines_out.append(f"{{{{Voice={vname}}}}} {dialogue}")
            else:
                lines_out.append(dialogue)

        return "\n".join(lines_out)

    def find_voice_name(self, description):
        for desc, vid in self.voices:
            if desc == description:
                return description
        return ""

    def update_preview(self):
        text = self.get_formatted_text()
        self.txt_output.config(state=tk.NORMAL)
        self.txt_output.delete("1.0", tk.END)
        self.txt_output.insert("1.0", text)
        self.txt_output.config(state=tk.DISABLED)

    def copy_formatted(self):
        text = self.get_formatted_text()
        if not text:
            messagebox.showwarning("Sin contenido", "Primero detecta los personajes.")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.set_status("Texto formateado copiado al portapapeles. Pegalo en Balabolka.")

    def start_generate_audio(self):
        if not SAPI_AVAILABLE:
            messagebox.showerror("Error", "pywin32 no instalado.")
            return
        if not hasattr(self, "parsed_lines"):
            self.parse_conversation()
            if not hasattr(self, "parsed_lines"):
                return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".wav",
            filetypes=[("Audio WAV", "*.wav"), ("Audio MP3", "*.mp3")],
            title="Guardar audio como..."
        )
        if not file_path:
            return

        self.btn_audio.config(state=tk.DISABLED, text="Generando...")
        self.set_status("Generando audio...")

        def generate():
            try:
                self.generate_audio(file_path)
                self.root.after(0, lambda: self.set_status(f"Audio guardado: {file_path}"))
                self.root.after(0, lambda: messagebox.showinfo("Completado",
                                                                f"Audio generado:\n{file_path}"))
            except Exception as e:
                self.root.after(0, lambda: self.set_status(f"Error: {str(e)}"))
                self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
            finally:
                self.root.after(0, lambda: self.btn_audio.config(state=tk.NORMAL, text="Generar audio"))

        t = threading.Thread(target=generate, daemon=True)
        t.start()

    def generate_audio(self, file_path):
        pythoncom.CoInitialize()
        try:
            speaker = win32com.client.Dispatch("SAPI.SpVoice")
            speaker.Rate = self.rate
            stream = win32com.client.Dispatch("SAPI.SpFileStream")

            fmt = win32com.client.Dispatch("SAPI.SpAudioFormat")
            fmt.Type = 4
            stream.Format = fmt

            ext = os.path.splitext(file_path)[1].lower()
            if ext == ".mp3":
                file_path = file_path.replace(".mp3", ".wav")
                self.set_status("MP3 no soportado directamente. Se guardara como WAV.")

            stream.Open(file_path, 3)
            speaker.AudioOutputStream = stream

            voice_map = {}
            for char in self.characters:
                if char in self.character_vars:
                    vname = self.character_vars[char].get()
                    for desc, vid in self.voices:
                        if desc == vname:
                            voice_map[char] = vid
                            break

            current_voice = None
            for name, dialogue in self.parsed_lines:
                if name and name in voice_map:
                    vid = voice_map[name]
                    if vid != current_voice:
                        voice = speaker.GetVoices().Item(0)
                        all_voices = speaker.GetVoices()
                        for i in range(all_voices.Count):
                            if all_voices.Item(i).Id == vid:
                                voice = all_voices.Item(i)
                                break
                        speaker.Voice = voice
                        current_voice = vid
                    speaker.Speak(dialogue, 1)
                    speaker.WaitUntilDone(30000)
                elif dialogue.strip():
                    speaker.Speak(dialogue, 1)
                    speaker.WaitUntilDone(30000)

            stream.Close()
            speaker = None
            stream = None
        finally:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass

    def refresh_voices_after_install(self):
        self.detect_voices()
        if hasattr(self, "characters") and self.characters:
            self.build_voice_assignments()
            if self.voices:
                self.auto_assign_voices()
            self.update_preview()
        self.populate_reference()

    def set_status(self, msg):
        self.lbl_status.config(text=msg)

    def on_rate_change(self, event=None):
        selected = self.rate_var.get()
        for val, label in self.speed_entries:
            if label == selected:
                self.rate = val
                break

    def update_progress_ui(self, current, total):
        if total > 0:
            self.progress_bar["maximum"] = total
            self.progress_bar["value"] = current
            self.lbl_progress.config(text=f"{current} / {total}")
        else:
            self.progress_bar["value"] = 0
            self.lbl_progress.config(text="0 / 0")

    def skip_prev(self):
        if not hasattr(self, 'current_line_idx') or self.current_line_idx <= 0:
            return
        self.skip_to_idx = self.current_line_idx - 1
        self.skip_requested = True

    def skip_next(self):
        if not hasattr(self, 'current_line_idx') or self.current_line_idx >= len(self.parsed_lines) - 1:
            return
        self.skip_to_idx = self.current_line_idx + 1
        self.skip_requested = True

    def highlight_line(self, line_idx):
        self.txt_output.config(state=tk.NORMAL)
        self.txt_output.tag_remove("current", "1.0", tk.END)
        if 0 <= line_idx < len(self.parsed_lines):
            start = f"{line_idx + 1}.0"
            end = f"{line_idx + 2}.0"
            self.txt_output.tag_add("current", start, end)
            self.txt_output.tag_config("current", background="#094771")
            self.txt_output.see(start)
        self.txt_output.config(state=tk.DISABLED)

    def clear_line_highlight(self):
        self.txt_output.config(state=tk.NORMAL)
        self.txt_output.tag_remove("current", "1.0", tk.END)
        self.txt_output.config(state=tk.DISABLED)

    def play_conversation(self):
        if not SAPI_AVAILABLE:
            messagebox.showerror("Error", "pywin32 no instalado.")
            return
        if not hasattr(self, "parsed_lines"):
            self.parse_conversation()
            if not hasattr(self, "parsed_lines"):
                return

        self.playback_stop = False
        self.skip_requested = False
        self.current_line_idx = 0
        self.btn_play.config(state=tk.DISABLED)
        self.btn_stop.config(state=tk.NORMAL)
        self.btn_prev_line.config(state=tk.NORMAL)
        self.btn_next_line.config(state=tk.NORMAL)
        self.update_progress_ui(0, len(self.parsed_lines))
        self.set_status("Reproduciendo...")

        t = threading.Thread(target=self._play_thread, daemon=True)
        t.start()

    def stop_playback(self):
        self.playback_stop = True
        self.skip_requested = False
        self.set_status("Reproduccion detenida.")

    def _play_thread(self):
        pythoncom.CoInitialize()
        try:
            speaker = win32com.client.Dispatch("SAPI.SpVoice")
            speaker.Rate = self.rate

            voice_map = {}
            for char in self.characters:
                if char in self.character_vars:
                    vname = self.character_vars[char].get()
                    for desc, vid in self.voices:
                        if desc == vname:
                            voice_map[char] = vid
                            break

            total = len(self.parsed_lines)
            self.current_line_idx = 0
            current_voice = None

            while self.current_line_idx < total:
                if self.playback_stop:
                    break

                if self.skip_requested:
                    self.skip_requested = False
                    self.playback_stop = False
                    self.current_line_idx = self.skip_to_idx
                    continue

                name, dialogue = self.parsed_lines[self.current_line_idx]

                self.root.after(0, lambda i=self.current_line_idx: self.highlight_line(i))
                self.root.after(0, lambda i=self.current_line_idx, t=total: self.update_progress_ui(i, t))

                if name and name in voice_map:
                    vid = voice_map[name]
                    if vid != current_voice:
                        all_voices = speaker.GetVoices()
                        for i in range(all_voices.Count):
                            if all_voices.Item(i).Id == vid:
                                speaker.Voice = all_voices.Item(i)
                                break
                        current_voice = vid

                if dialogue.strip():
                    speaker.Speak(dialogue, 1)
                    speaker.WaitUntilDone(30000)

                if self.skip_requested:
                    self.skip_requested = False
                    self.current_line_idx = self.skip_to_idx
                else:
                    self.current_line_idx += 1

                self.root.after(0, lambda i=self.current_line_idx, t=total: self.update_progress_ui(i, t))

            speaker = None
            if not self.playback_stop:
                self.root.after(0, lambda: self.set_status("Reproduccion finalizada."))
            else:
                self.root.after(0, lambda: self.set_status("Detenido."))
        except Exception as e:
            self.root.after(0, lambda: self.set_status(f"Error: {str(e)}"))
        finally:
            self.root.after(0, lambda: self.btn_play.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.btn_stop.config(state=tk.DISABLED))
            self.root.after(0, lambda: self.btn_prev_line.config(state=tk.DISABLED))
            self.root.after(0, lambda: self.btn_next_line.config(state=tk.DISABLED))
            self.root.after(0, lambda: self.clear_line_highlight())
            self.root.after(0, lambda: self.update_progress_ui(0, 0))
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass


class UpdateCenterWindow:
    """Panel that shows the installed version and any available update."""

    def __init__(self, parent, app):
        self.app = app
        self.win = tk.Toplevel(parent)
        self.win.title("Actualizaciones - Voicez Nova")
        self.win.geometry("500x540")
        self.win.minsize(500, 460)
        self.win.configure(bg=theme.SURFACE)
        self.win.resizable(False, True)
        self.win.transient(parent)
        self.win.protocol("WM_DELETE_WINDOW", self.close)

        theme.configure_styles(self.win)
        self._center_on_parent(parent, 500, 540)
        self._build()
        self.win.lift()
        self.win.focus_force()

    def _center_on_parent(self, parent, width, height):
        parent.update_idletasks()
        px = parent.winfo_x()
        py = parent.winfo_y()
        pw = parent.winfo_width() or 1000
        ph = parent.winfo_height() or 740
        x = max(0, px + (pw - width) // 2)
        y = max(0, py + (ph - height) // 2)
        self.win.geometry(f"{width}x{height}+{x}+{y}")

    def _build(self):
        outer = tk.Frame(self.win, bg=theme.SURFACE)
        outer.pack(fill=tk.BOTH, expand=True, padx=22, pady=18)

        head = tk.Frame(outer, bg=theme.SURFACE)
        head.pack(fill=tk.X)

        badge = tk.Frame(head, bg=theme.ACCENT, width=38, height=38)
        badge.pack(side=tk.LEFT)
        badge.pack_propagate(False)
        tk.Label(badge, text="VN", bg=theme.ACCENT, fg="#ffffff",
                 font=theme.font(11, "bold")).pack(expand=True)

        texts = tk.Frame(head, bg=theme.SURFACE)
        texts.pack(side=tk.LEFT, padx=(11, 0))
        tk.Label(texts, text="Actualizaciones", bg=theme.SURFACE, fg=theme.TEXT,
                 font=theme.font(13, "bold"), anchor=tk.W).pack(fill=tk.X)
        tk.Label(texts, text="Mantén Voicez Nova al día", bg=theme.SURFACE,
                 fg=theme.TEXT_MUTED, font=theme.font(8), anchor=tk.W).pack(fill=tk.X)

        theme.button(head, "Cerrar", self.close, kind="ghost", small=True).pack(side=tk.RIGHT)

        tk.Frame(outer, bg=theme.BORDER, height=1).pack(fill=tk.X, pady=(14, 14))

        version_card = tk.Frame(outer, bg=theme.CARD, highlightthickness=1,
                                highlightbackground=theme.BORDER)
        version_card.pack(fill=tk.X)
        row = tk.Frame(version_card, bg=theme.CARD)
        row.pack(fill=tk.X, padx=14, pady=10)

        info = tk.Frame(row, bg=theme.CARD)
        info.pack(side=tk.LEFT)
        tk.Label(info, text="Versión instalada", bg=theme.CARD, fg=theme.TEXT_MUTED,
                 font=theme.font(8), anchor=tk.W).pack(fill=tk.X)
        tk.Label(info, text=f"v{updater.APP_VERSION}", bg=theme.CARD, fg=theme.TEXT,
                 font=theme.font(16, "bold"), anchor=tk.W).pack(fill=tk.X)

        tk.Label(row, text=updater.get_arch_display_name(updater.get_app_architecture()),
                 bg=theme.ELEVATED, fg=theme.TEXT_MUTED, font=theme.font(8),
                 padx=9, pady=3).pack(side=tk.RIGHT)

        self.dynamic = tk.Frame(outer, bg=theme.SURFACE)
        self.dynamic.pack(fill=tk.BOTH, expand=True, pady=(16, 0))

        foot = tk.Frame(outer, bg=theme.SURFACE)
        foot.pack(fill=tk.X, pady=(12, 0))
        theme.button(foot, "Cerrar", self.close, kind="ghost", small=True).pack(side=tk.RIGHT)
        theme.button(foot, "Buscar de nuevo",
                     lambda: self.app.check_for_updates(silent=False),
                     kind="secondary", small=True).pack(side=tk.RIGHT, padx=(0, 8))

    def _status_row(self, text, color, bold=False):
        row = tk.Frame(self.dynamic, bg=theme.SURFACE)
        row.pack(fill=tk.X, pady=(0, 6))
        tk.Label(row, text="\u25cf", bg=theme.SURFACE, fg=color,
                 font=theme.font(9)).pack(side=tk.LEFT, padx=(0, 7))
        tk.Label(row, text=text, bg=theme.SURFACE, fg=color,
                 font=theme.font(10, "bold" if bold else "normal"),
                 anchor=tk.W).pack(side=tk.LEFT, fill=tk.X, expand=True)

    def refresh(self):
        for widget in self.dynamic.winfo_children():
            widget.destroy()

        app = self.app
        state = app.update_state
        info = app.pending_update

        if state == "checking":
            self._status_row("Buscando actualizaciones...", theme.ACCENT, bold=True)
            tk.Label(self.dynamic, text="Consultando las últimas versiones publicadas en GitHub.",
                     bg=theme.SURFACE, fg=theme.TEXT_MUTED, font=theme.font(9),
                     anchor=tk.W, justify=tk.LEFT, wraplength=430).pack(fill=tk.X, pady=(6, 0))

        elif state == "available" and info is not None:
            self._status_row(f"Actualización v{info.version} disponible", theme.ACCENT, bold=True)
            tk.Label(self.dynamic,
                     text=f"{updater.get_arch_display_name(info.arch)}  \u00b7  "
                          f"{updater._format_size(info.size)}",
                     bg=theme.SURFACE, fg=theme.TEXT_MUTED, font=theme.font(8),
                     anchor=tk.W).pack(fill=tk.X, pady=(0, 10))

            tk.Label(self.dynamic, text="Novedades", bg=theme.SURFACE, fg=theme.TEXT,
                     font=theme.font(9, "bold"), anchor=tk.W).pack(fill=tk.X)
            notes_wrap, notes = theme.text_area(self.dynamic, height=5, mono=False)
            notes_wrap.pack(fill=tk.BOTH, expand=True, pady=(5, 12))
            notes.insert("1.0", info.release_notes or "Mejoras generales y correcciones.")
            notes.config(state=tk.DISABLED)

            actions = tk.Frame(self.dynamic, bg=theme.SURFACE)
            actions.pack(fill=tk.X)
            theme.button(actions, "Actualizar ahora", lambda: self._start(info),
                         kind="success").pack(side=tk.RIGHT)
            theme.button(actions, "Más tarde", self.close,
                         kind="ghost", small=True).pack(side=tk.RIGHT, padx=(0, 8))

        elif state == "up_to_date":
            self._status_row("Estás en la última versión", theme.SUCCESS, bold=True)
            detail = f"Voicez Nova v{updater.APP_VERSION} está actualizado."
            if app.last_check_text:
                detail += f"\nÚltima comprobación: {app.last_check_text}."
            tk.Label(self.dynamic, text=detail, bg=theme.SURFACE, fg=theme.TEXT_MUTED,
                     font=theme.font(9), anchor=tk.W, justify=tk.LEFT,
                     wraplength=430).pack(fill=tk.X, pady=(6, 0))

        elif state == "error":
            self._status_row("No se pudo comprobar", theme.DANGER, bold=True)
            message = app.update_error or "Revisa tu conexión a internet e inténtalo de nuevo."
            if len(message) > 300:
                message = message[:297].rstrip() + "..."
            tk.Label(self.dynamic, text=message, bg=theme.SURFACE, fg=theme.TEXT_MUTED,
                     font=theme.font(9), anchor=tk.W, justify=tk.LEFT,
                     wraplength=430).pack(fill=tk.X, pady=(6, 12))
            theme.button(self.dynamic, "Reintentar",
                         lambda: app.check_for_updates(silent=False),
                         kind="secondary").pack(anchor=tk.W)

        elif state == "applied":
            self._status_row("Actualización instalada", theme.SUCCESS, bold=True)
            tk.Label(self.dynamic,
                     text="Cierra Voicez Nova y vuelve a abrirlo para usar la nueva versión.",
                     bg=theme.SURFACE, fg=theme.TEXT_MUTED, font=theme.font(9),
                     anchor=tk.W, justify=tk.LEFT, wraplength=430).pack(fill=tk.X, pady=(6, 12))
            theme.button(self.dynamic, "Cerrar Voicez Nova ahora",
                         self._close_app, kind="secondary").pack(anchor=tk.W)

        else:
            self._status_row("Sin comprobaciones recientes", theme.TEXT_MUTED, bold=True)
            tk.Label(self.dynamic,
                     text="Pulsa «Buscar de nuevo» para consultar si hay una versión nueva.",
                     bg=theme.SURFACE, fg=theme.TEXT_MUTED, font=theme.font(9),
                     anchor=tk.W, justify=tk.LEFT, wraplength=430).pack(fill=tk.X, pady=(6, 0))

    def _start(self, info):
        self.app._open_update_progress(info)

    def _close_app(self):
        self.close(immediate=True)
        try:
            self.app.root.destroy()
        except tk.TclError:
            pass

    def close(self, immediate=False):
        self.app.update_center = None
        try:
            self.win.destroy()
        except tk.TclError:
            pass
        if not immediate:
            self.app._refresh_update_pill()


class VoiceManagerWindow:
    def __init__(self, parent, app, focus=None):
        self.app = app
        self.focus = focus
        self.win = tk.Toplevel(parent)
        self.win.title("Gestión de voces - Voicez Nova")
        self.win.geometry("860x820")
        self.win.minsize(760, 680)
        self.win.configure(bg=theme.BG)
        self.win.resizable(True, True)
        self.win.transient(parent)
        self.win.grab_set()
        theme.configure_styles(self.win)

        self.voice_rows = []
        self._catalog_card = None
        self.build_gui()
        self._center_on_parent(parent, 860, 820)
        if self.focus == "catalog":
            self.win.after(200, self._scroll_to_catalog)

    def _center_on_parent(self, parent, width, height):
        parent.update_idletasks()
        px = parent.winfo_x()
        py = parent.winfo_y()
        pw = parent.winfo_width() or 1000
        ph = parent.winfo_height() or 740
        x = max(0, px + (pw - width) // 2)
        y = max(0, py + (ph - height) // 2)
        self.win.geometry(f"{width}x{height}+{x}+{y}")

    def build_gui(self):
        header = tk.Frame(self.win, bg=theme.SURFACE, height=66)
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        brand = tk.Frame(header, bg=theme.SURFACE)
        brand.pack(side=tk.LEFT, padx=(20, 0), pady=13)

        badge = tk.Frame(brand, bg=theme.ACCENT, width=38, height=38)
        badge.pack(side=tk.LEFT)
        badge.pack_propagate(False)
        tk.Label(badge, text="VN", bg=theme.ACCENT, fg="#ffffff",
                 font=theme.font(11, "bold")).pack(expand=True)

        titles = tk.Frame(brand, bg=theme.SURFACE)
        titles.pack(side=tk.LEFT, padx=(10, 0))
        tk.Label(titles, text="Gesti\u00f3n de voces", bg=theme.SURFACE, fg=theme.TEXT,
                 font=theme.font(13, "bold"), anchor=tk.W).pack(fill=tk.X)
        tk.Label(titles, text="Voces SAPI5 disponibles en este equipo",
                 bg=theme.SURFACE, fg=theme.TEXT_MUTED, font=theme.font(8),
                 anchor=tk.W).pack(fill=tk.X)

        theme.button(header, "Cerrar", self.win.destroy,
                     kind="ghost", small=True).pack(side=tk.RIGHT, padx=(0, 18), pady=20)

        tk.Frame(self.win, bg=theme.BORDER, height=1).pack(fill=tk.X)

        scroll = theme.ScrollFrame(self.win, bg=theme.BG)
        scroll.pack(fill=tk.BOTH, expand=True, padx=18, pady=14)
        scroll.bind_wheel_tree()
        content = scroll.inner

        installed_card = theme.Card(
            content,
            title="Voces instaladas",
            subtitle="Selecciona una voz y pru\u00e9bala antes de asignarla",
            action=("Actualizar lista", self.refresh_installed_list),
        )
        installed_card.pack(fill=tk.BOTH, expand=True)

        self.installed_listbox = theme.listbox(installed_card.body, height=6)
        self.installed_listbox.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        installed_actions = tk.Frame(installed_card.body, bg=theme.CARD)
        installed_actions.pack(fill=tk.X)
        tk.Label(installed_actions,
                 text="Las voces nuevas aparecen al reiniciar la aplicaci\u00f3n.",
                 bg=theme.CARD, fg=theme.TEXT_FAINT, font=theme.font(8),
                 anchor=tk.W).pack(side=tk.LEFT)
        theme.button(installed_actions, "Probar seleccionada", self.preview_selected,
                     kind="primary", small=True).pack(side=tk.RIGHT)
        theme.button(installed_actions, "Gestionar / refrescar", self.refresh_installed_list,
                     kind="secondary", small=True).pack(side=tk.RIGHT, padx=(0, 8))

        # --- Catálogo (tipo tienda) ---
        catalog_card = theme.Card(
            content,
            title="Cat\u00e1logo de voces",
            subtitle="Descarga voces SAPI5. La previsualizaci\u00f3n se activar\u00e1 cuando haya muestra.",
        )
        catalog_card.pack(fill=tk.BOTH, expand=True, pady=(14, 0))
        self._catalog_card = catalog_card
        self._scroll = scroll

        filters = tk.Frame(catalog_card.body, bg=theme.CARD)
        filters.pack(fill=tk.X, pady=(0, 8))

        tk.Label(filters, text="Idioma:", bg=theme.CARD, fg=theme.TEXT_MUTED,
                 font=theme.font(8)).pack(side=tk.LEFT)
        self.catalog_lang_var = tk.StringVar(value="Todos")
        self.catalog_lang_menu = tk.OptionMenu(filters, self.catalog_lang_var, "Todos")
        self.catalog_lang_menu.config(bg=theme.INPUT, fg=theme.TEXT, font=theme.font(8),
                                      highlightthickness=0, bd=0, activebackground=theme.ELEVATED)
        self.catalog_lang_menu["menu"].config(bg=theme.INPUT, fg=theme.TEXT)
        self.catalog_lang_menu.pack(side=tk.LEFT, padx=(6, 14))

        tk.Label(filters, text="G\u00e9nero:", bg=theme.CARD, fg=theme.TEXT_MUTED,
                 font=theme.font(8)).pack(side=tk.LEFT)
        self.catalog_gender_var = tk.StringVar(value="Todos")
        self.catalog_gender_menu = tk.OptionMenu(filters, self.catalog_gender_var, "Todos", "Hombre", "Mujer")
        self.catalog_gender_menu.config(bg=theme.INPUT, fg=theme.TEXT, font=theme.font(8),
                                        highlightthickness=0, bd=0, activebackground=theme.ELEVATED)
        self.catalog_gender_menu["menu"].config(bg=theme.INPUT, fg=theme.TEXT)
        self.catalog_gender_menu.pack(side=tk.LEFT, padx=(6, 14))

        theme.button(filters, "Aplicar", self.render_catalog,
                     kind="secondary", small=True).pack(side=tk.LEFT)

        self.catalog_container = tk.Frame(catalog_card.body, bg=theme.CARD)
        self.catalog_container.pack(fill=tk.BOTH, expand=True)

        self.catalog_status = tk.Label(catalog_card.body,
                                       text="Cat\u00e1logo local. Las descargas abren la fuente oficial.",
                                       bg=theme.CARD, fg=theme.TEXT_FAINT, font=theme.font(8), anchor=tk.W)
        self.catalog_status.pack(fill=tk.X, pady=(6, 0))

        sources_card = theme.Card(
            content,
            title="Instalar m\u00e1s voces",
            subtitle="Fuentes gratuitas compatibles con SAPI5",
        )
        sources_card.pack(fill=tk.X, pady=(14, 0))

        sources = [
            ("Voces de Windows",
             "Instala voces directamente desde Configuraci\u00f3n de Windows.",
             self.open_windows_speech),
            ("RHVoice - Gratuito y open source",
             "Voces naturales en varios idiomas. Descarga el instalador y ejec\u00fatalo.",
             self.open_rhvoice),
            ("NaturalVoiceSAPIAdapter",
             "Convierte las voces modernas de Microsoft Edge en voces SAPI5.",
             self.open_nvsa),
            ("Balabolka - P\u00e1gina de voces",
             "Lista de motores TTS gratuitos compatibles con SAPI5.",
             self.open_balabolka_voices),
        ]

        for title, desc, cmd in sources:
            row = tk.Frame(sources_card.body, bg=theme.INPUT,
                           highlightthickness=1, highlightbackground=theme.BORDER)
            row.pack(fill=tk.X, pady=(0, 6))

            info = tk.Frame(row, bg=theme.INPUT)
            info.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10, pady=7)

            tk.Label(info, text=title, font=theme.font(9, "bold"),
                     bg=theme.INPUT, fg=theme.TEXT, anchor=tk.W).pack(fill=tk.X)
            tk.Label(info, text=desc, font=theme.font(8),
                     bg=theme.INPUT, fg=theme.TEXT_MUTED, anchor=tk.W,
                     justify=tk.LEFT, wraplength=520).pack(fill=tk.X, pady=(1, 0))

            theme.button(row, "Abrir", cmd, kind="secondary",
                         small=True).pack(side=tk.RIGHT, padx=9, pady=8)

        self.catalog_voices = self._default_catalog()
        self._refresh_catalog_filters()
        self.render_catalog()
        self.refresh_installed_list()
        # segunda pasada por si el hilo de refresco terminó antes de montar el catálogo
        self.win.after(400, self.render_catalog)
        self.win.after(1200, self.render_catalog)

    def refresh_installed_list(self):
        # Mostrar de inmediato las voces que la app ya detectó (sin esperar al hilo)
        if getattr(self.app, "voices", None):
            self._populate_list([v[0] for v in self.app.voices], rerender=True)
        else:
            self.installed_listbox.delete(0, tk.END)
            self.installed_listbox.insert(tk.END, "Detectando voces...")
        t = threading.Thread(target=self._refresh_thread, daemon=True)
        t.start()

    def _refresh_thread(self):
        voices = []
        if SAPI_AVAILABLE:
            try:
                pythoncom.CoInitialize()
                try:
                    speaker = win32com.client.Dispatch("SAPI.SpVoice")
                    for v in speaker.GetVoices():
                        voices.append(v.GetDescription())
                finally:
                    try:
                        pythoncom.CoUninitialize()
                    except Exception:
                        pass
            except Exception:
                # Si falla la detección en hilo, usar las voces ya conocidas
                voices = [v[0] for v in getattr(self.app, "voices", [])] or ["Error al detectar voces"]
        else:
            voices = ["pywin32 no instalado"]

        try:
            self.win.after(0, lambda: self._populate_list(voices, rerender=True))
        except Exception:
            pass

    def _populate_list(self, voices, rerender=True):
        try:
            self.installed_listbox.delete(0, tk.END)
            if not voices:
                self.installed_listbox.insert(tk.END, "(No hay voces SAPI5 detectadas)")
            else:
                for v in voices:
                    self.installed_listbox.insert(tk.END, v)
        except Exception:
            return
        # refrescar catálogo para marcar voces instaladas
        if rerender:
            try:
                self.render_catalog()
            except Exception:
                pass

    def preview_selected(self):
        sel = self.installed_listbox.curselection()
        if not sel:
            messagebox.showinfo("Selecciona", "Selecciona una voz de la lista.")
            return
        name = self.installed_listbox.get(sel[0])
        if name and SAPI_AVAILABLE:
            t = threading.Thread(target=self._play_selected, args=(name,), daemon=True)
            t.start()

    def _play_selected(self, name):
        pythoncom.CoInitialize()
        try:
            speaker = win32com.client.Dispatch("SAPI.SpVoice")
            voices = speaker.GetVoices()
            for i in range(voices.Count):
                if voices.Item(i).GetDescription() == name:
                    speaker.Voice = voices.Item(i)
                    break
            speaker.Rate = self.app.rate
            speaker.Speak("Hello! This is a voice preview from Voicez Nova.", 1)
            speaker.WaitUntilDone(30000)
            speaker = None
        except Exception:
            pass
        finally:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass

    def open_windows_speech(self):
        try:
            os.startfile("ms-settings:speech")
        except Exception:
            try:
                subprocess.Popen(["control.exe", "/name", "Microsoft.Speech"],
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            except Exception:
                messagebox.showinfo("Abrir manualmente",
                                    "Ve a: Configuracion > Hora e idioma > Voz\nahi puedes agregar voces adicionales.")

    def open_rhvoice(self):
        import webbrowser
        webbrowser.open("https://rhvoice.org/download/")

    def open_nvsa(self):
        import webbrowser
        webbrowser.open("https://github.com/Shthana/NaturalVoiceSAPIAdapter/releases")

    def open_balabolka_voices(self):
        import webbrowser
        webbrowser.open("https://www.cross-plus-a.com/voice.htm")

    # --- Catálogo de voces ---
    def _default_catalog(self):
        # Catálogo local. "download_url" apunta a la fuente oficial (no se alojan instaladores aquí).
        # "preview_url": cuando exista una muestra corta, se pondrá aquí; mientras tanto el botón queda gris.
        arch = "x64" if sys.maxsize > 2**32 else "x86"
        rhvoice_dl = "https://rhvoice.org/download/"
        rhvoice_langs = "https://rhvoice.org/languages/"
        return [
            # ===== Español =====
            {
                "name": "RHVoice - Mateo (Español Latino)",
                "language": "Español (Latinoamérica)",
                "gender": "Hombre",
                "engine": "RHVoice (SAPI5)",
                "arch": "x64/x86",
                "preview_url": "",
                "download_url": "https://github.com/RHVoice/mateo-spa/releases/latest",
                "match": "mateo",
                "notes": "Voz masculina latinoamericana. Paquete SAPI5 para Windows.",
            },
            {
                "name": "Microsoft - Helena (Español España)",
                "language": "Español (España)",
                "gender": "Mujer",
                "engine": "Microsoft SAPI5",
                "arch": arch,
                "preview_url": "",
                "download_url": "ms-settings:speech",
                "match": "helena",
                "notes": "Voz del sistema Windows (si está instalada). También se puede agregar desde Configuración de voz.",
            },
            {
                "name": "Microsoft - Sabina (Español México)",
                "language": "Español (México)",
                "gender": "Mujer",
                "engine": "Microsoft SAPI5",
                "arch": arch,
                "preview_url": "",
                "download_url": "ms-settings:speech",
                "match": "sabina",
                "notes": "Voz del sistema Windows. Se agrega desde Configuración > Hora e idioma > Voz.",
            },
            {
                "name": "RHVoice - Más voces en español",
                "language": "Español",
                "gender": "Hombre/Mujer",
                "engine": "RHVoice (SAPI5)",
                "arch": "x64/x86",
                "preview_url": "",
                "download_url": rhvoice_dl,
                "match": None,
                "notes": "Instalador de RHVoice: elige voces en español durante la instalación.",
            },

            # ===== Inglés =====
            {
                "name": "RHVoice - Alan (English Scotland)",
                "language": "Inglés",
                "gender": "Hombre",
                "engine": "RHVoice (SAPI5)",
                "arch": "x64/x86",
                "preview_url": "",
                "download_url": "https://rhvoice.org/en-voices/",
                "match": "alan",
                "notes": "Voz masculina (escocés). Descarga el instalador SAPI5 para Windows.",
            },
            {
                "name": "RHVoice - BDL (American English)",
                "language": "Inglés (EE. UU.)",
                "gender": "Hombre",
                "engine": "RHVoice (SAPI5)",
                "arch": "x64/x86",
                "preview_url": "",
                "download_url": "https://rhvoice.org/en-voices/",
                "match": "bdl",
                "notes": "Voz masculina estadounidense. Instalador SAPI5 para Windows.",
            },
            {
                "name": "RHVoice - SLT (American English)",
                "language": "Inglés (EE. UU.)",
                "gender": "Mujer",
                "engine": "RHVoice (SAPI5)",
                "arch": "x64/x86",
                "preview_url": "",
                "download_url": "https://rhvoice.org/en-voices/",
                "match": "slt",
                "notes": "Voz femenina estadounidense. Instalador SAPI5 para Windows.",
            },
            {
                "name": "RHVoice - CLB (American English)",
                "language": "Inglés (EE. UU.)",
                "gender": "Mujer",
                "engine": "RHVoice (SAPI5)",
                "arch": "x64/x86",
                "preview_url": "",
                "download_url": "https://rhvoice.org/en-voices/",
                "match": "clb",
                "notes": "Voz femenina estadounidense. Instalador SAPI5 para Windows.",
            },
            {
                "name": "Microsoft - David / Zira / Mark (English)",
                "language": "Inglés (EE. UU.)",
                "gender": "Hombre/Mujer",
                "engine": "Microsoft SAPI5",
                "arch": arch,
                "preview_url": "",
                "download_url": "ms-settings:speech",
                "match": None,
                "notes": "Voces del sistema Windows (David/Zira/Mark). Se agregan desde Configuración de voz.",
            },

            # ===== Portugués =====
            {
                "name": "RHVoice - Letícia (Português Brasil)",
                "language": "Portugués (Brasil)",
                "gender": "Mujer",
                "engine": "RHVoice (SAPI5)",
                "arch": "x64/x86",
                "preview_url": "",
                "download_url": "https://github.com/RHVoice/Leticia-F123/releases/latest",
                "match": "leticia",
                "notes": "Voz femenina portuguesa brasileña. Paquete SAPI5 para Windows.",
            },

            # ===== Francés =====
            {
                "name": "RHVoice - Français (voces RHVoice)",
                "language": "Francés",
                "gender": "Hombre/Mujer",
                "engine": "RHVoice (SAPI5)",
                "arch": "x64/x86",
                "preview_url": "",
                "download_url": rhvoice_dl,
                "match": None,
                "notes": "Voces francesas de RHVoice (SAPI5). Descarga desde la página oficial.",
            },

            # ===== Ruso =====
            {
                "name": "RHVoice - Русский (voces RHVoice)",
                "language": "Ruso",
                "gender": "Hombre/Mujer",
                "engine": "RHVoice (SAPI5)",
                "arch": "x64/x86",
                "preview_url": "",
                "download_url": rhvoice_dl,
                "match": None,
                "notes": "Voces rusas de RHVoice (SAPI5), incluye varias voces masculinas y femeninas.",
            },

            # ===== Polaco =====
            {
                "name": "RHVoice - Polski (voces RHVoice)",
                "language": "Polaco",
                "gender": "Hombre/Mujer",
                "engine": "RHVoice (SAPI5)",
                "arch": "x64/x86",
                "preview_url": "",
                "download_url": rhvoice_dl,
                "match": None,
                "notes": "Voces polacas de RHVoice (SAPI5).",
            },

            # ===== Ucraniano =====
            {
                "name": "RHVoice - Українська (voces RHVoice)",
                "language": "Ucraniano",
                "gender": "Hombre/Mujer",
                "engine": "RHVoice (SAPI5)",
                "arch": "x64/x86",
                "preview_url": "",
                "download_url": rhvoice_dl,
                "match": None,
                "notes": "Voces ucranianas de RHVoice (SAPI5).",
            },

            # ===== Otros / Multilenguaje =====
            {
                "name": "RHVoice - Más idiomas (catálogo completo)",
                "language": "Otros idiomas",
                "gender": "Hombre/Mujer",
                "engine": "RHVoice (SAPI5)",
                "arch": "x64/x86",
                "preview_url": "",
                "download_url": rhvoice_langs,
                "match": None,
                "notes": "RHVoice incluye: albanés, croata, checo, esperanto, georgiano, kirguís, macedonio, eslovaco, tártaro, uzbeko y más.",
            },
            {
                "name": "Microsoft Windows - Voces del sistema",
                "language": "Varios",
                "gender": "Hombre/Mujer",
                "engine": "Microsoft SAPI5",
                "arch": arch,
                "preview_url": "",
                "download_url": "ms-settings:speech",
                "match": None,
                "notes": "Abre Configuración de Windows para agregar voces del sistema (muchos idiomas y géneros).",
            },
            {
                "name": "NaturalVoiceSAPIAdapter (voces neurales)",
                "language": "Varios",
                "gender": "Hombre/Mujer",
                "engine": "SAPI5 (puente)",
                "arch": "x64/x86",
                "preview_url": "",
                "download_url": "https://github.com/gexgd0419/NaturalVoiceSAPIAdapter/releases",
                "match": "natural",
                "notes": "Usa voces neurales de Microsoft (Edge/Natural) como SAPI5. Gran variedad de idiomas y voces.",
            },
        ]

    def _refresh_catalog_filters(self):
        langs = sorted({v["language"] for v in self.catalog_voices})
        menu = self.catalog_lang_menu["menu"]
        menu.delete(0, "end")
        for opt in ["Todos"] + langs:
            menu.add_command(label=opt, command=lambda v=opt: self.catalog_lang_var.set(v))
        if self.catalog_lang_var.get() not in (["Todos"] + langs):
            self.catalog_lang_var.set("Todos")

    def _installed_voice_names(self):
        names = []
        try:
            for i in range(self.installed_listbox.size()):
                names.append(self.installed_listbox.get(i).lower())
        except Exception:
            pass
        return names

    def _is_voice_installed(self, voice, installed_names):
        # Heurística simple: si el nombre clave de la voz aparece en alguna voz SAPI instalada.
        key = (voice.get("match") or voice.get("name") or "").lower()
        # para entradas genéricas no marcar como instaladas por nombre
        if voice.get("match") is None:
            return False
        return any(key in n for n in installed_names)

    def render_catalog(self):
        for w in self.catalog_container.winfo_children():
            w.destroy()
        lang = self.catalog_lang_var.get()
        gender = self.catalog_gender_var.get()
        installed_names = self._installed_voice_names()
        for v in self.catalog_voices:
            if lang != "Todos" and v["language"] != lang:
                continue
            g = v.get("gender", "")
            if gender == "Hombre" and g not in ("Hombre", "Hombre/Mujer"):
                continue
            if gender == "Mujer" and g not in ("Mujer", "Hombre/Mujer"):
                continue
            self._create_catalog_row(v, installed=self._is_voice_installed(v, installed_names))
        if not self.catalog_container.winfo_children():
            tk.Label(self.catalog_container, text="No hay voces para ese filtro.",
                     bg=theme.CARD, fg=theme.TEXT_MUTED, font=theme.font(9)).pack(anchor="w", pady=8)

    def _create_catalog_row(self, voice, installed=False):
        row = tk.Frame(self.catalog_container, bg=theme.INPUT,
                       highlightthickness=1, highlightbackground=theme.BORDER)
        row.pack(fill=tk.X, pady=(0, 6))

        info = tk.Frame(row, bg=theme.INPUT)
        info.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10, pady=7)

        status = "  [Instalada]" if installed else ""
        title = f"{voice['name']}  ·  {voice['gender']}{status}"
        title_color = theme.SUCCESS if installed else theme.TEXT
        tk.Label(info, text=title, font=theme.font(9, "bold"),
                 bg=theme.INPUT, fg=title_color, anchor=tk.W).pack(fill=tk.X)
        meta = f"{voice['language']}  ·  {voice['engine']}  ·  {voice['arch']}"
        tk.Label(info, text=meta, font=theme.font(8),
                 bg=theme.INPUT, fg=theme.TEXT_MUTED, anchor=tk.W).pack(fill=tk.X, pady=(1, 0))
        tk.Label(info, text=voice.get("notes", ""), font=theme.font(8),
                 bg=theme.INPUT, fg=theme.TEXT_FAINT, anchor=tk.W,
                 justify=tk.LEFT, wraplength=460).pack(fill=tk.X, pady=(2, 0))

        actions = tk.Frame(row, bg=theme.INPUT)
        actions.pack(side=tk.RIGHT, padx=9, pady=8)

        has_preview = bool(voice.get("preview_url"))
        if has_preview:
            theme.button(actions, "▶ Previsualizar",
                         lambda v=voice: self.preview_catalog_voice(v),
                         kind="secondary", small=True).pack(side=tk.LEFT, padx=(0, 6))
        else:
            # Botón gris/deshabilitado cuando no hay muestra de previsualización
            disabled = tk.Label(actions, text="▶ Previsualizar", bg=theme.BORDER, fg=theme.TEXT_FAINT,
                                font=theme.font(8, "bold"), padx=10, pady=6, cursor="arrow")
            disabled.pack(side=tk.LEFT, padx=(0, 6))

        theme.button(actions, "Descargar",
                     lambda v=voice: self.download_catalog_voice(v),
                     kind="primary", small=True).pack(side=tk.LEFT)

    def preview_catalog_voice(self, voice):
        url = voice.get("preview_url")
        if not url:
            messagebox.showinfo("Previsualización no disponible",
                                "Esta voz aún no tiene una muestra de previsualización.")
            return
        import webbrowser
        webbrowser.open(url)

    def download_catalog_voice(self, voice):
        url = voice.get("download_url", "")
        if not url:
            return
        if url.startswith("ms-settings:"):
            self.open_windows_speech()
            return
        import webbrowser
        webbrowser.open(url)
        self.catalog_status.config(text=f"Abriendo descarga: {voice['name']}")

    def _scroll_to_catalog(self):
        # Lleva la vista al catálogo cuando se abre desde el botón "Catálogo de voces"
        try:
            if getattr(self, "_catalog_card", None) is not None:
                self._catalog_card.update_idletasks()
                # mover canvas al inicio del widget de catálogo
                canvas = self._scroll.canvas
                bbox = canvas.bbox("all")
                if not bbox:
                    return
                total = max(1, bbox[3] - bbox[1])
                target = self._catalog_card.winfo_y()
                canvas.yview_moveto(max(0.0, min(1.0, target / total)))
        except Exception:
            pass


def set_app_icon(root):
    icon_path = os.path.join(os.path.dirname(__file__), "logo.ico")
    if not os.path.exists(icon_path) and hasattr(sys, '_MEIPASS'):
        icon_path = os.path.join(sys._MEIPASS, "logo.ico")
    if os.path.exists(icon_path):
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "YongllyPM.VoicezNova.1"
            )
            root.iconbitmap(icon_path)
        except Exception:
            try:
                hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
                hicon = ctypes.windll.user32.LoadImageW(
                    None, icon_path, 1, 0, 0, 0x00000010
                )
                if hicon:
                    ctypes.windll.user32.SendMessageW(hwnd, 0x0080, 0, hicon)
                    ctypes.windll.user32.SendMessageW(hwnd, 0x0080, 1, hicon)
            except Exception:
                pass

if __name__ == "__main__":
    updater.cleanup_old_update_files()
    root = tk.Tk()
    set_app_icon(root)
    app = VoicezNova(root)
    root.mainloop()
