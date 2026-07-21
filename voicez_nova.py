import tkinter as tk
from tkinter import scrolledtext, messagebox, ttk, filedialog
import re
import threading
import os
import sys
import urllib.request
import subprocess
import ctypes
from collections import OrderedDict

try:
    import win32com.client
    import pythoncom
    SAPI_AVAILABLE = True
except ImportError:
    SAPI_AVAILABLE = False


class VoicezNova:
    def __init__(self, root):
        self.root = root
        self.root.title("Voicez Nova - Conversaciones multipersonaje")
        self.root.geometry("880x780")
        self.root.resizable(True, True)
        self.root.configure(bg="#1e1e1e")

        self.voices = []
        self.characters = []
        self.voice_assignments = {}
        self.character_vars = {}
        self.rate = 0
        self.playback_stop = False
        self.skip_requested = False
        self.detect_voices()

        self.build_gui()
        if self.voices:
            self.populate_reference()
        self.show_splash()

    def show_splash(self):
        splash = tk.Toplevel(self.root)
        splash.title("")
        splash.geometry("400x220")
        splash.configure(bg="#1a1a2e")
        splash.resizable(False, False)
        splash.overrideredirect(True)
        splash.attributes("-topmost", True)
        splash.transient(self.root)

        self.root.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - 400) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - 220) // 2
        splash.geometry(f"+{x}+{y}")

        tk.Label(splash, text="Voicez Nova", font=("Segoe UI", 22, "bold"),
                 bg="#1a1a2e", fg="#569cd6").pack(pady=(30, 5))

        tk.Label(splash, text="Version Beta", font=("Segoe UI", 11),
                 bg="#1a1a2e", fg="#e67e22").pack()

        tk.Frame(splash, bg="#2ecc71", height=2, width=200).pack(pady=(10, 10))

        tk.Label(splash, text="Creado por", font=("Segoe UI", 10),
                 bg="#1a1a2e", fg="#808080").pack()

        tk.Label(splash, text="YongllyPM", font=("Segoe UI", 16, "bold"),
                 bg="#1a1a2e", fg="#f1c40f").pack()

        tk.Label(splash, text="\u00a9 2026 Yonglly. Todos los derechos reservados.",
                 font=("Segoe UI", 8), bg="#1a1a2e", fg="#505050").pack(side=tk.BOTTOM, pady=(0, 8))

        btn_close = tk.Button(splash, text="Cerrar", command=splash.destroy,
                              bg="#569cd6", fg="white", font=("Segoe UI", 9, "bold"),
                              relief=tk.FLAT, padx=20, pady=2, cursor="hand2")
        btn_close.pack(side=tk.BOTTOM, pady=(0, 12))

        splash.bind("<Button-1>", lambda e: splash.destroy())
        for child in splash.winfo_children():
            child.bind("<Button-1>", lambda e: splash.destroy())

        splash.after(30000, splash.destroy)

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
        style = {"bg": "#1e1e1e", "fg": "#d4d4d4", "font": ("Segoe UI", 10)}
        entry_style = {"bg": "#2d2d2d", "fg": "#d4d4d4", "insertbackground": "#d4d4d4",
                       "font": ("Consolas", 10), "relief": tk.FLAT, "border": 0}

        header = tk.Label(self.root, text="Voicez Nova", font=("Segoe UI", 16, "bold"),
                          bg="#1e1e1e", fg="#569cd6")
        header.pack(pady=(10, 2))

        sub = tk.Label(self.root, text="Pega tu conversacion y genera audio multipersonaje",
                       font=("Segoe UI", 9), bg="#1e1e1e", fg="#808080")
        sub.pack(pady=(0, 10))

        main_frame = tk.Frame(self.root, bg="#1e1e1e")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 10))

        input_frame = tk.LabelFrame(main_frame, text=" Conversacion (Nombre: texto por linea) ",
                                    font=("Segoe UI", 10), bg="#1e1e1e", fg="#569cd6",
                                    padx=8, pady=8, bd=1, relief=tk.SOLID)
        input_frame.pack(fill=tk.BOTH, expand=True)

        self.txt_input = scrolledtext.ScrolledText(input_frame, height=10, wrap=tk.WORD,
                                                   **entry_style, padx=6, pady=6)
        self.txt_input.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        self.txt_input.insert("1.0", "Pedro: Hi, how are you?\n"
                                     "Juana: I'm good, thanks!\n"
                                     "Pedro: What's your name?\n"
                                     "Juana: My name is Juana, nice to meet you.")

        btn_frame = tk.Frame(main_frame, bg="#1e1e1e")
        btn_frame.pack(fill=tk.X, pady=6)

        self.btn_parse = tk.Button(btn_frame, text="Detectar personajes",
                                   command=self.parse_conversation,
                                   bg="#0d7377", fg="white", font=("Segoe UI", 10, "bold"),
                                   relief=tk.FLAT, padx=14, pady=4, cursor="hand2")
        self.btn_parse.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_audio = tk.Button(btn_frame, text="Generar audio",
                                   command=self.start_generate_audio,
                                   bg="#2d7d2d", fg="white", font=("Segoe UI", 10, "bold"),
                                   relief=tk.FLAT, padx=14, pady=4, cursor="hand2")
        self.btn_audio.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_copy = tk.Button(btn_frame, text="Copiar texto formateado",
                                  command=self.copy_formatted,
                                  bg="#505050", fg="white", font=("Segoe UI", 10, "bold"),
                                  relief=tk.FLAT, padx=14, pady=4, cursor="hand2")
        self.btn_copy.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_manager = tk.Button(btn_frame, text="Gestionar voces",
                                     command=self.open_voice_manager,
                                     bg="#6c3483", fg="white", font=("Segoe UI", 10, "bold"),
                                     relief=tk.FLAT, padx=14, pady=4, cursor="hand2")
        self.btn_manager.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_play = tk.Button(btn_frame, text="Reproducir",
                                  command=self.play_conversation,
                                  bg="#1a6b8a", fg="white", font=("Segoe UI", 10, "bold"),
                                  relief=tk.FLAT, padx=14, pady=4, cursor="hand2")
        self.btn_play.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_stop = tk.Button(btn_frame, text="Detener",
                                  command=self.stop_playback,
                                  bg="#8b0000", fg="white", font=("Segoe UI", 10, "bold"),
                                  relief=tk.FLAT, padx=14, pady=4, cursor="hand2",
                                  state=tk.DISABLED)
        self.btn_stop.pack(side=tk.LEFT, padx=(0, 6))

        speed_frame = tk.Frame(main_frame, bg="#1e1e1e")
        speed_frame.pack(fill=tk.X, pady=(0, 6))

        tk.Label(speed_frame, text="Velocidad:", font=("Segoe UI", 9, "bold"),
                 bg="#1e1e1e", fg="#808080").pack(side=tk.LEFT, padx=(0, 6))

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
        self.speed_combo = ttk.Combobox(speed_frame, textvariable=self.rate_var,
                                         values=[l for _, l in self.speed_entries],
                                         state="readonly", font=("Segoe UI", 9), width=22)
        self.speed_combo.current(10)
        self.speed_combo.pack(side=tk.LEFT, padx=(0, 10))
        self.speed_combo.bind("<<ComboboxSelected>>", self.on_rate_change)

        self.lbl_speed_rec = tk.Label(speed_frame, text="\u2605 Recomendada",
                                       font=("Segoe UI", 7), bg="#1e1e1e", fg="#2ecc71")
        self.lbl_speed_rec.pack(side=tk.LEFT)

        progress_frame = tk.Frame(main_frame, bg="#1e1e1e")
        progress_frame.pack(fill=tk.X, pady=(0, 6))

        tk.Label(progress_frame, text="Progreso:", font=("Segoe UI", 9, "bold"),
                 bg="#1e1e1e", fg="#808080").pack(side=tk.LEFT, padx=(0, 6))

        self.progress_bar = ttk.Progressbar(progress_frame, length=200, mode='determinate')
        self.progress_bar.pack(side=tk.LEFT, padx=(0, 6))

        self.lbl_progress = tk.Label(progress_frame, text="0 / 0", font=("Segoe UI", 9),
                                      bg="#1e1e1e", fg="#808080", width=10)
        self.lbl_progress.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_prev_line = tk.Button(progress_frame, text="\u25C0 Anterior", width=10,
                                        command=self.skip_prev,
                                        bg="#3a3a3a", fg="#d4d4d4", font=("Segoe UI", 9),
                                        relief=tk.FLAT, cursor="hand2", padx=0, pady=0,
                                        state=tk.DISABLED)
        self.btn_prev_line.pack(side=tk.LEFT, padx=(0, 4))

        self.btn_next_line = tk.Button(progress_frame, text="Siguiente \u25B6", width=10,
                                        command=self.skip_next,
                                        bg="#3a3a3a", fg="#d4d4d4", font=("Segoe UI", 9),
                                        relief=tk.FLAT, cursor="hand2", padx=0, pady=0,
                                        state=tk.DISABLED)
        self.btn_next_line.pack(side=tk.LEFT)

        assign_frame = tk.LabelFrame(main_frame, text=" Asignar voces a personajes ",
                                     font=("Segoe UI", 10), bg="#1e1e1e", fg="#569cd6",
                                     padx=8, pady=8, bd=1, relief=tk.SOLID)
        assign_frame.pack(fill=tk.BOTH, pady=(0, 6))

        self.voice_container = tk.Frame(assign_frame, bg="#1e1e1e")
        self.voice_container.pack(fill=tk.BOTH, padx=4, pady=4)

        output_frame = tk.LabelFrame(main_frame, text=" Vista previa (texto formateado) ",
                                     font=("Segoe UI", 10), bg="#1e1e1e", fg="#569cd6",
                                     padx=8, pady=8, bd=1, relief=tk.SOLID)
        output_frame.pack(fill=tk.BOTH, expand=True)

        self.txt_output = scrolledtext.ScrolledText(output_frame, height=5, wrap=tk.WORD,
                                                     state=tk.DISABLED, **entry_style,
                                                     padx=6, pady=6)
        self.txt_output.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        status_frame = tk.Frame(self.root, bg="#252526", height=28)
        status_frame.pack(fill=tk.X)
        self.lbl_status = tk.Label(status_frame, text="Listo",
                                   bg="#252526", fg="#808080", font=("Segoe UI", 9),
                                   anchor=tk.W, padx=10)
        self.lbl_status.pack(fill=tk.X)

    def populate_reference(self):
        for widget in self.voice_container.winfo_children():
            widget.destroy()

        header_row = tk.Frame(self.voice_container, bg="#1e1e1e")
        header_row.pack(fill=tk.X, pady=(0, 4))
        tk.Label(header_row, text="Voces disponibles:", font=("Segoe UI", 9, "bold"),
                 bg="#1e1e1e", fg="#808080").pack(side=tk.LEFT)

        self.voice_listbox = tk.Listbox(self.voice_container, height=4,
                                         bg="#2d2d2d", fg="#d4d4d4",
                                         font=("Consolas", 9), relief=tk.FLAT,
                                         selectbackground="#094771", border=0)
        self.voice_listbox.pack(fill=tk.X, pady=(0, 4))
        for desc, _ in self.voices:
            self.voice_listbox.insert(tk.END, desc)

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

        header_row = tk.Frame(self.voice_container, bg="#1e1e1e")
        header_row.pack(fill=tk.X, pady=(0, 4))
        tk.Label(header_row, text="Asignar voces:", font=("Segoe UI", 9, "bold"),
                 bg="#1e1e1e", fg="#808080").pack(side=tk.LEFT)

        if not self.voices:
            tk.Label(header_row, text=" (sin voces SAPI5 detectadas. Usa Gestionar voces)",
                     font=("Segoe UI", 9), bg="#1e1e1e", fg="#ff6b6b").pack(side=tk.LEFT)
            return

        for char in self.characters:
            row = tk.Frame(self.voice_container, bg="#252526", pady=2, padx=4)
            row.pack(fill=tk.X, pady=1)

            lbl = tk.Label(row, text=f"{char}:", width=16, anchor=tk.W,
                           font=("Segoe UI", 10, "bold"), bg="#252526", fg="#d4d4d4")
            lbl.pack(side=tk.LEFT)

            var = tk.StringVar()
            self.character_vars[char] = var

            names = [v[0] for v in self.voices]
            cmb = ttk.Combobox(row, textvariable=var, values=names, state="readonly",
                               font=("Segoe UI", 9), width=50)
            cmb.pack(side=tk.LEFT, padx=(4, 0))
            cmb.bind("<<ComboboxSelected>>", lambda e, c=char: self.on_voice_change())

            btn_play = tk.Button(row, text=">", width=3,
                                 command=lambda c=char, v=var: self.preview_voice(v.get()),
                                 bg="#3a3a3a", fg="#4ec9b0", font=("Segoe UI", 9, "bold"),
                                 relief=tk.FLAT, cursor="hand2", padx=0, pady=0)
            btn_play.pack(side=tk.LEFT, padx=(4, 0))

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

    def open_voice_manager(self):
        VoiceManagerWindow(self.root, self)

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


class VoiceManagerWindow:
    def __init__(self, parent, app):
        self.app = app
        self.win = tk.Toplevel(parent)
        self.win.title("Gestion de voces - Voicez Nova")
        self.win.geometry("750x600")
        self.win.configure(bg="#1e1e1e")
        self.win.resizable(True, True)
        self.win.transient(parent)
        self.win.grab_set()

        self.voice_rows = []
        self.build_gui()

    def build_gui(self):
        header = tk.Label(self.win, text="Gestion de voces", font=("Segoe UI", 14, "bold"),
                          bg="#1e1e1e", fg="#569cd6")
        header.pack(pady=(10, 4))

        sub = tk.Label(self.win,
                       text="Estas son las voces SAPI5 instaladas en tu sistema. Usa las fuentes de abajo para instalar mas.",
                       font=("Segoe UI", 9), bg="#1e1e1e", fg="#808080", wraplength=680)
        sub.pack(pady=(0, 8))

        # --- Installed voices section ---
        installed_frame = tk.LabelFrame(self.win, text=" Voces instaladas actualmente ",
                                        font=("Segoe UI", 10), bg="#1e1e1e", fg="#2ecc71",
                                        padx=8, pady=8, bd=1, relief=tk.SOLID)
        installed_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 6))

        self.installed_container = tk.Frame(installed_frame, bg="#1e1e1e")
        self.installed_container.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        btn_refresh = tk.Button(self.installed_container, text="Actualizar lista",
                                command=self.refresh_installed_list,
                                bg="#505050", fg="white", font=("Segoe UI", 9),
                                relief=tk.FLAT, padx=10, pady=2, cursor="hand2")
        btn_refresh.pack(anchor=tk.SE, pady=(0, 4))

        self.installed_listbox = tk.Listbox(self.installed_container, height=6,
                                             bg="#2d2d2d", fg="#d4d4d4",
                                             font=("Consolas", 9), relief=tk.FLAT,
                                             selectbackground="#094771", border=0)
        self.installed_listbox.pack(fill=tk.BOTH, expand=True)

        btn_preview = tk.Button(self.installed_container, text="Probar seleccionada",
                                command=self.preview_selected,
                                bg="#3a3a3a", fg="#4ec9b0", font=("Segoe UI", 9, "bold"),
                                relief=tk.FLAT, padx=10, pady=2, cursor="hand2")
        btn_preview.pack(anchor=tk.SE, pady=(4, 0))

        # --- Sources section ---
        sources_frame = tk.LabelFrame(self.win, text=" Fuentes para instalar voces ",
                                      font=("Segoe UI", 10), bg="#1e1e1e", fg="#e67e22",
                                      padx=8, pady=8, bd=1, relief=tk.SOLID)
        sources_frame.pack(fill=tk.X, padx=12, pady=(0, 6))

        sources = [
            ("Voces de Windows (Settings)",
             "Instala voces directamente desde Configuracion de Windows.",
             self.open_windows_speech),
            ("RHVoice - Gratuito y open source",
             "Voces naturales en varios idiomas. Descarga el instalador y ejecutalo.",
             self.open_rhvoice),
            ("NaturalVoiceSAPIAdapter",
             "Convierte las voces modernas de Microsoft Edge en voces SAPI5.",
             self.open_nvsa),
            ("Balabolka - Pagina de voces",
             "Lista de motores TTS gratuitos compatibles con SAPI5.",
             self.open_balabolka_voices),
        ]

        for title, desc, cmd in sources:
            row = tk.Frame(sources_frame, bg="#252526", pady=3, padx=6)
            row.pack(fill=tk.X, pady=1)

            info = tk.Frame(row, bg="#252526")
            info.pack(side=tk.LEFT, fill=tk.X, expand=True)

            tk.Label(info, text=title, font=("Segoe UI", 10, "bold"),
                     bg="#252526", fg="#d4d4d4", anchor=tk.W).pack(fill=tk.X)

            tk.Label(info, text=desc, font=("Segoe UI", 8),
                     bg="#252526", fg="#808080", anchor=tk.W, wraplength=450).pack(fill=tk.X)

            tk.Button(row, text="Abrir", command=cmd,
                      bg="#e67e22", fg="white", font=("Segoe UI", 9, "bold"),
                      relief=tk.FLAT, padx=12, pady=2, cursor="hand2").pack(side=tk.RIGHT, padx=(4, 0))

        self.refresh_installed_list()

    def refresh_installed_list(self):
        self.installed_listbox.delete(0, tk.END)
        t = threading.Thread(target=self._refresh_thread, daemon=True)
        t.start()

    def _refresh_thread(self):
        voices = []
        if SAPI_AVAILABLE:
            try:
                pythoncom.CoInitialize()
                speaker = win32com.client.Dispatch("SAPI.SpVoice")
                for v in speaker.GetVoices():
                    voices.append(v.GetDescription())
                speaker = None
                pythoncom.CoUninitialize()
            except Exception:
                voices = ["Error al detectar voces"]
        else:
            voices = ["pywin32 no instalado"]

        self.win.after(0, lambda: self._populate_list(voices))

    def _populate_list(self, voices):
        self.installed_listbox.delete(0, tk.END)
        if not voices:
            self.installed_listbox.insert(tk.END, "(No hay voces SAPI5 detectadas)")
        else:
            for v in voices:
                self.installed_listbox.insert(tk.END, v)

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
        import subprocess
        try:
            subprocess.run("start ms-settings:speech", shell=True, creationflags=subprocess.CREATE_NO_WINDOW)
        except Exception:
            try:
                subprocess.run("control.exe /name Microsoft.Speech", shell=True, creationflags=subprocess.CREATE_NO_WINDOW)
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
    root = tk.Tk()
    set_app_icon(root)
    app = VoicezNova(root)
    root.mainloop()
