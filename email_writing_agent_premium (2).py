"""
EMAIL WRITING AGENT — Premium Desktop Edition
Python 3.9+
Install: pip install requests
Optional voice: pip install pyttsx3 SpeechRecognition PyAudio
Run: python email_writing_agent_premium.py

Gemini API is called through REST. API keys are never written to disk.
The app drafts and copies email text; it does not send mail automatically.
"""

import json
import os
import re
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from pathlib import Path
from datetime import datetime

try:
    import requests
except ImportError:
    requests = None

APP_DIR = Path.home() / "Email_Writing_Agent"
APP_DIR.mkdir(parents=True, exist_ok=True)
DATA_FILE = APP_DIR / "app_data.json"
DRAFT_DIR = APP_DIR / "Drafts"
DRAFT_DIR.mkdir(exist_ok=True)

DEFAULT_MODEL = "gemini-3.8-flash"
MODEL_FALLBACKS = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]

# Light premium palette
BG = "#F3F6FC"
PANEL = "#FFFFFF"
INK = "#17243B"
MUTED = "#718096"
PRIMARY = "#4263EB"
PRIMARY_DARK = "#304FC7"
TEAL = "#16A6A1"
PALE_BLUE = "#EAF0FF"
PALE_TEAL = "#E7F7F5"
BORDER = "#E3E9F2"
DANGER = "#D9485F"
GREEN = "#16865B"

def load_data():
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Invalid settings")
        return data
    except Exception:
        return {"signature": "", "templates": {}, "last_model": DEFAULT_MODEL}

def save_data(data):
    # API key is deliberately not included in this file.
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def gemini_request(api_key, model, prompt, timeout=75):
    if requests is None:
        raise RuntimeError("The requests package is missing. Run: pip install requests")
    url = "https://generativelanguage.googleapis.com/v1beta/models/{0}:generateContent".format(model)
    headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.45, "maxOutputTokens": 1800}
    }
    last_error = None
    for attempt in range(3):
        try:
            response = requests.post(url, headers=headers, json=body, timeout=timeout)
            if response.status_code == 200:
                payload = response.json()
                parts = payload.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                result = "\n".join(p.get("text", "") for p in parts if p.get("text"))
                if not result.strip():
                    raise RuntimeError("Gemini returned an empty response. Try a shorter request.")
                return result.strip()
            try:
                err = response.json().get("error", {})
                detail = err.get("message", response.text)
                status = err.get("status", "")
            except Exception:
                detail, status = response.text, ""
            last_error = "HTTP {0} {1}: {2}".format(response.status_code, status, detail)
            if response.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            if response.status_code == 404:
                raise RuntimeError(
                    "This model is unavailable to your API project (404).\n\n"
                    "Choose a newer model from the Model menu or press Refresh models. "
                    "If the model list is empty, verify the API key in Google AI Studio.\n\n"
                    + detail
                )
            if response.status_code == 400:
                raise RuntimeError("Gemini rejected the request (400). Check the model and prompt.\n\n" + detail)
            if response.status_code == 401 or response.status_code == 403:
                raise RuntimeError("API key or project access problem ({0}). Create/check a Gemini API key in Google AI Studio.\n\n{1}".format(response.status_code, detail))
            if response.status_code == 429:
                raise RuntimeError("Gemini rate limit or quota reached (429). Wait a little, check your quota, or try again.\n\n" + detail)
            raise RuntimeError(last_error)
        except requests.exceptions.Timeout:
            last_error = "The Gemini request timed out. Check your internet connection and try again."
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
        except requests.exceptions.RequestException as exc:
            last_error = "Network connection problem: {0}".format(exc)
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(last_error or "Gemini request failed.")

def fetch_models(api_key):
    if requests is None:
        raise RuntimeError("Install requests first: pip install requests")
    response = requests.get(
        "https://generativelanguage.googleapis.com/v1beta/models",
        headers={"x-goog-api-key": api_key},
        params={"pageSize": 1000},
        timeout=25
    )
    if response.status_code != 200:
        try:
            detail = response.json().get("error", {}).get("message", response.text)
        except Exception:
            detail = response.text
        raise RuntimeError("Could not retrieve model list (HTTP {0}): {1}".format(response.status_code, detail))
    models = []
    for item in response.json().get("models", []):
        name = item.get("name", "").replace("models/", "")
        methods = item.get("supportedGenerationMethods", [])
        if name and "generateContent" in methods:
            models.append(name)
    # Prioritise the intended current defaults without hiding other supported choices.
    preferred = [m for m in MODEL_FALLBACKS if m in models]
    return preferred + sorted(m for m in models if m not in preferred)

class ScrollableFrame(ttk.Frame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0, bd=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=BG)
        self.window_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.inner.bind("<Configure>", self._configure)
        self.canvas.bind("<Configure>", self._resize)
        self.canvas.bind_all("<MouseWheel>", self._wheel)
        self.canvas.bind_all("<Button-4>", self._wheel_linux)
        self.canvas.bind_all("<Button-5>", self._wheel_linux)

    def _configure(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _resize(self, event):
        self.canvas.itemconfigure(self.window_id, width=event.width)

    def _wheel(self, event):
        try:
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        except Exception:
            pass

    def _wheel_linux(self, event):
        self.canvas.yview_scroll(-1 if event.num == 4 else 1, "units")

class EmailWritingAgent:
    def __init__(self, root):
        self.root = root
        self.root.title("MailMate AI  |  Email Writing Agent")
        self.root.geometry("1260x900")
        self.root.minsize(900, 680)
        self.data = load_data()
        self.busy = False
        self.voice_engine = None
        self._setup_style()
        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _setup_style(self):
        self.root.configure(bg=BG)
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=INK, font=("Segoe UI", 10))
        style.configure("Muted.TLabel", foreground=MUTED, font=("Segoe UI", 9))
        style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"), foreground=INK)
        style.configure("Section.TLabel", font=("Segoe UI", 12, "bold"), foreground=INK)
        style.configure("TButton", font=("Segoe UI", 9, "bold"), padding=(11, 8))
        style.configure("Primary.TButton", background=PRIMARY, foreground="#FFFFFF")
        style.map("Primary.TButton", background=[("active", PRIMARY_DARK), ("disabled", "#AAB8E8")])
        style.configure("Soft.TButton", background=PALE_BLUE, foreground=PRIMARY)
        style.configure("Danger.TButton", background="#FFF0F1", foreground=DANGER)
        style.configure("TCombobox", padding=6, fieldbackground="#FFFFFF")
        style.configure("TLabelframe", background=PANEL, bordercolor=BORDER)
        style.configure("TLabelframe.Label", background=PANEL, foreground=INK, font=("Segoe UI", 10, "bold"))

    def card(self, parent, title=None, subtitle=None):
        frame = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, bd=0)
        if title:
            head = tk.Frame(frame, bg=PANEL)
            head.pack(fill="x", padx=16, pady=(13, 2))
            tk.Label(head, text=title, bg=PANEL, fg=INK, font=("Segoe UI", 11, "bold")).pack(anchor="w")
            if subtitle:
                tk.Label(frame, text=subtitle, bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", padx=16, pady=(0, 7))
        return frame

    def text_box(self, parent, height=5, placeholder=None):
        wrap = tk.Frame(parent, bg="#FFFFFF", highlightbackground=BORDER, highlightthickness=1)
        txt = tk.Text(wrap, height=height, wrap="word", font=("Segoe UI", 10), bg="#FFFFFF",
                      fg=INK, insertbackground=PRIMARY, relief="flat", bd=0,
                      padx=10, pady=9, undo=True, selectbackground="#DCE6FF")
        sb = ttk.Scrollbar(wrap, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=sb.set)
        txt.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        if placeholder:
            txt.insert("1.0", placeholder)
        return wrap, txt

    def _build_ui(self):
        header = tk.Frame(self.root, bg=PANEL, height=82, highlightbackground=BORDER, highlightthickness=1)
        header.pack(fill="x")
        header.pack_propagate(False)
        brand = tk.Frame(header, bg=PANEL)
        brand.pack(side="left", padx=22, pady=13)
        tk.Label(brand, text="✉  MAILMATE", bg=PANEL, fg=PRIMARY, font=("Segoe UI", 11, "bold")).pack(anchor="w")
        tk.Label(brand, text="AI EMAIL STUDIO", bg=PANEL, fg=INK, font=("Segoe UI", 18, "bold")).pack(anchor="w")
        right = tk.Frame(header, bg=PANEL)
        right.pack(side="right", padx=22)
        self.connection_label = tk.Label(right, text="●  API not configured", bg=PANEL, fg=MUTED, font=("Segoe UI", 9, "bold"))
        self.connection_label.pack(anchor="e", pady=(8, 4))
        ttk.Button(right, text="⚙ Settings · API & Voice", style="Soft.TButton", command=self.open_settings).pack(anchor="e")

        self.scroller = ScrollableFrame(self.root)
        self.scroller.pack(fill="both", expand=True)
        body = self.scroller.inner
        content = tk.Frame(body, bg=BG)
        content.pack(fill="both", expand=True, padx=22, pady=18)

        welcome = tk.Frame(content, bg=BG)
        welcome.pack(fill="x", pady=(0, 14))
        tk.Label(welcome, text="Your smarter email workspace", bg=BG, fg=INK, font=("Segoe UI", 19, "bold")).pack(anchor="w")
        tk.Label(welcome, text="Write polished emails, understand incoming messages, and turn repetitive replies into reusable workflows.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(3, 0))

        # API configuration is intentionally hidden in the Settings window.
        self.api_key = tk.StringVar(value=os.getenv("GEMINI_API_KEY", ""))
        self.model_var = tk.StringVar(value=self.data.get("last_model", DEFAULT_MODEL))
        # Shared model-values holder used by the Settings dialog and refresh_models().
        self.model_combo = ttk.Combobox(self.root, values=MODEL_FALLBACKS)

        # Controls
        controls = self.card(content, "Compose settings", "Choose the purpose and writing style before generating.")
        controls.pack(fill="x", pady=(0, 12))
        cr = tk.Frame(controls, bg=PANEL); cr.pack(fill="x", padx=16, pady=(4, 14))
        self.task_var = tk.StringVar(value="Write a new email")
        self.tone_var = tk.StringVar(value="Professional")
        self.length_var = tk.StringVar(value="Medium")
        self.language_var = tk.StringVar(value="English")
        self._combo_field(cr, "Email task", self.task_var, ["Write a new email", "Reply to an email", "Follow-up email", "Cold outreach", "Meeting request", "Apology / clarification", "Thank-you email"], 0)
        self._combo_field(cr, "Tone", self.tone_var, ["Professional", "Formal", "Friendly", "Assertive", "Persuasive", "Empathetic", "Confident"], 1)
        self._combo_field(cr, "Length", self.length_var, ["Very concise", "Short", "Medium", "Detailed"], 2)
        self._combo_field(cr, "Language", self.language_var, ["English", "Kannada", "Hindi", "Telugu", "Marathi"], 3)
        for i in range(4): cr.columnconfigure(i, weight=1)

        # Main input cards
        inputs = tk.Frame(content, bg=BG); inputs.pack(fill="x", pady=(0, 12))
        left = self.card(inputs, "Email brief", "Who is it for, what is the purpose, and what should it say?")
        left.pack(side="left", fill="both", expand=True, padx=(0, 6))
        right = self.card(inputs, "Previous email / thread", "Paste the incoming email or conversation for a contextual reply.")
        right.pack(side="left", fill="both", expand=True, padx=(6, 0))
        self.details_wrap, self.details = self.text_box(left, 8, "Example: Write a leave request to the college principal. Mention the dates, reason, and request approval.")
        self.details_wrap.pack(fill="both", expand=True, padx=14, pady=(4, 8))
        self.thread_wrap, self.thread = self.text_box(right, 8, "Paste the received email or previous conversation here...")
        self.thread_wrap.pack(fill="both", expand=True, padx=14, pady=(4, 8))
        self._small_actions(left, self.details, "brief")
        self._small_actions(right, self.thread, "thread")

        # Template / signature row
        extras = tk.Frame(content, bg=BG); extras.pack(fill="x", pady=(0, 12))
        temp = self.card(extras, "Reusable templates", "Save common requests and reuse them with one click.")
        temp.pack(side="left", fill="both", expand=True, padx=(0, 6))
        tr = tk.Frame(temp, bg=PANEL); tr.pack(fill="x", padx=14, pady=(4, 12))
        self.template_var = tk.StringVar()
        self.template_combo = ttk.Combobox(tr, textvariable=self.template_var, values=list(self.data.get("templates", {}).keys()), state="readonly")
        self.template_combo.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ttk.Button(tr, text="Load", style="Soft.TButton", command=self.load_template).pack(side="left", padx=3)
        ttk.Button(tr, text="Save brief", command=self.save_template).pack(side="left", padx=3)
        sig = self.card(extras, "Signature", "Automatically appended to the generated email when appropriate.")
        sig.pack(side="left", fill="both", expand=True, padx=(6, 0))
        self.signature_wrap, self.signature = self.text_box(sig, 3, "Your name\nRole | Organisation\nPhone / contact")
        self.signature_wrap.pack(fill="x", padx=14, pady=(4, 8))
        self.signature.delete("1.0", "end")
        self.signature.insert("1.0", self.data.get("signature", ""))

        # Action strip
        action = tk.Frame(content, bg=BG); action.pack(fill="x", pady=(0, 12))
        self.generate_btn = ttk.Button(action, text="✦  Generate professional email", style="Primary.TButton", command=self.generate)
        self.generate_btn.pack(side="left")
        ttk.Button(action, text="Clear all fields", style="Danger.TButton", command=self.clear_all).pack(side="left", padx=7)
        ttk.Button(action, text="Save draft", style="Soft.TButton", command=self.save_draft).pack(side="left")
        ttk.Button(action, text="Open draft", command=self.open_draft).pack(side="left", padx=7)
        self.status_var = tk.StringVar(value="Ready when you are")
        tk.Label(action, textvariable=self.status_var, bg=BG, fg=MUTED, font=("Segoe UI", 9, "bold")).pack(side="right")

        # Output
        out = self.card(content, "Your email draft", "Review names, dates, attachments and facts before sending.")
        out.pack(fill="both", expand=True, pady=(0, 12))
        out_actions = tk.Frame(out, bg=PANEL); out_actions.pack(fill="x", padx=14, pady=(8, 5))
        ttk.Button(out_actions, text="Copy draft", style="Soft.TButton", command=self.copy_draft).pack(side="left")
        ttk.Button(out_actions, text="Read draft aloud  ▶", command=lambda: self.read_aloud(self.output)).pack(side="left", padx=6)
        ttk.Button(out_actions, text="Stop voice  ■", style="Danger.TButton", command=self.stop_voice).pack(side="left")
        ttk.Button(out_actions, text="Clear draft", command=lambda: self.clear_text(self.output)).pack(side="left", padx=6)
        self.output_wrap, self.output = self.text_box(out, 15)
        self.output_wrap.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        # Share one generated letter with several recipients.
        share = self.card(content, "Share with people or groups",
                          "Prepare one email for To/CC/BCC recipients, or open WhatsApp and choose a person or group.")
        share.pack(fill="x", pady=(0, 12))
        share_grid = tk.Frame(share, bg=PANEL)
        share_grid.pack(fill="x", padx=14, pady=(5, 8))
        self.email_to_var = tk.StringVar()
        self.email_cc_var = tk.StringVar()
        self.email_bcc_var = tk.StringVar()
        self._share_entry(share_grid, "To (separate multiple addresses with commas or semicolons)", self.email_to_var, 0)
        self._share_entry(share_grid, "CC (optional)", self.email_cc_var, 1)
        self._share_entry(share_grid, "BCC (optional)", self.email_bcc_var, 2)
        share_buttons = tk.Frame(share, bg=PANEL)
        share_buttons.pack(fill="x", padx=14, pady=(0, 13))
        ttk.Button(share_buttons, text="Prepare email to recipients", style="Primary.TButton",
                   command=self.share_email).pack(side="left")
        ttk.Button(share_buttons, text="Share through WhatsApp", style="Soft.TButton",
                   command=self.share_whatsapp).pack(side="left", padx=7)
        ttk.Button(share_buttons, text="Copy message for group", command=self.copy_draft).pack(side="left")

        # Voice / reading incoming email
        voice = self.card(content, "Voice tools", "Read a received email or dictate a short email brief. Optional packages are required.")
        voice.pack(fill="x", pady=(0, 12))
        vr = tk.Frame(voice, bg=PANEL); vr.pack(fill="x", padx=14, pady=(4, 12))
        ttk.Button(vr, text="Read incoming email aloud", command=lambda: self.read_aloud(self.thread)).pack(side="left")
        ttk.Button(vr, text="🎙 Dictate into email brief", style="Soft.TButton", command=self.dictate).pack(side="left", padx=7)
        tk.Label(vr, text="Dictation language", bg=PANEL, fg=MUTED, font=("Segoe UI", 9, "bold")).pack(side="left", padx=(12, 5))
        self.dictation_language_var = tk.StringVar(value="Auto detect (Whisper)")
        self.dictation_language_combo = ttk.Combobox(
            vr, textvariable=self.dictation_language_var, state="readonly", width=20,
            values=["Auto detect (Whisper)", "English (India)", "Kannada (India)", "Hindi (India)", "Telugu (India)",
                    "Tamil (India)", "Marathi (India)", "Bengali (India)", "Gujarati (India)",
                    "Malayalam (India)", "Punjabi (India)", "Urdu (India)", "English (US)"])
        self.dictation_language_combo.pack(side="left")
        tk.Label(vr, text="Requires internet + microphone", bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(side="right")

        footer = tk.Frame(content, bg=BG); footer.pack(fill="x", pady=(0, 15))
        tk.Label(footer, text="Privacy note: the email text and brief are sent to Gemini when you generate. Avoid submitting confidential information unless your organisation permits it.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 8), wraplength=1000, justify="left").pack(anchor="w")

    def open_settings(self):
        win = tk.Toplevel(self.root)
        win.title("MailMate Settings")
        win.geometry("560x470")
        win.resizable(False, False)
        win.configure(bg=BG)
        win.transient(self.root)
        win.grab_set()

        tk.Label(win, text="APPLICATION SETTINGS", bg=BG, fg=PRIMARY,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=22, pady=(20, 3))
        tk.Label(win, text="Gemini API & voice preferences", bg=BG, fg=INK,
                 font=("Segoe UI", 19, "bold")).pack(anchor="w", padx=22)
        panel = tk.Frame(win, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        panel.pack(fill="x", padx=22, pady=16)

        tk.Label(panel, text="Gemini API key", bg=PANEL, fg=INK,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=15, pady=(15, 4))
        keyrow = tk.Frame(panel, bg=PANEL); keyrow.pack(fill="x", padx=15)
        key_entry = ttk.Entry(keyrow, textvariable=self.api_key, show="•")
        key_entry.pack(side="left", fill="x", expand=True)
        show_var = tk.BooleanVar(value=False)
        def toggle_key():
            key_entry.configure(show="" if show_var.get() else "•")
        ttk.Checkbutton(keyrow, text="Show", variable=show_var, command=toggle_key).pack(side="left", padx=7)

        tk.Label(panel, text="Gemini model", bg=PANEL, fg=INK,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=15, pady=(14, 4))
        model_combo = ttk.Combobox(panel, textvariable=self.model_var, values=list(self.model_combo["values"]) or MODEL_FALLBACKS)
        model_combo.pack(fill="x", padx=15)

        tk.Label(panel, text="Voice engine: multilingual Whisper dictation + multilingual speech playback",
                 bg=PANEL, fg=MUTED, wraplength=490, justify="left",
                 font=("Segoe UI", 9)).pack(anchor="w", padx=15, pady=(14, 0))

        tk.Label(panel, text="Security: API key stays in this running session and is not written to app_data.json.",
                 bg=PANEL, fg=MUTED, wraplength=490, justify="left",
                 font=("Segoe UI", 9)).pack(anchor="w", padx=15, pady=(13, 15))

        buttons = tk.Frame(win, bg=BG); buttons.pack(fill="x", padx=22)
        def refresh():
            self.refresh_models()
            win.after(400, lambda: model_combo.configure(values=list(self.model_combo["values"])))
        ttk.Button(buttons, text="Test / Refresh models", command=refresh).pack(side="left")
        def save_close():
            self.data["last_model"] = self.model_var.get().strip()
            save_data(self.data)
            if self.api_key.get().strip():
                self.connection_label.config(text="●  API key entered · not yet tested", fg="#C18B22")
            else:
                self.connection_label.config(text="●  API not configured", fg=MUTED)
            win.destroy()
        ttk.Button(buttons, text="Save settings", style="Primary.TButton", command=save_close).pack(side="right")
        ttk.Button(buttons, text="Close", command=win.destroy).pack(side="right", padx=7)

    def _share_entry(self, parent, label, variable, row):
        tk.Label(parent, text=label, bg=PANEL, fg=MUTED, font=("Segoe UI", 9, "bold")).grid(
            row=row * 2, column=0, sticky="w", pady=(5 if row else 0, 2))
        entry = ttk.Entry(parent, textvariable=variable)
        entry.grid(row=row * 2 + 1, column=0, sticky="ew", pady=(0, 3))
        parent.columnconfigure(0, weight=1)

    @staticmethod
    def _split_addresses(value):
        return [item.strip() for item in re.split(r"[,;\s]+", value or "") if item.strip()]

    def _draft_subject_body(self):
        draft = self._get_text(self.output)
        if not draft:
            messagebox.showinfo("No draft", "Generate or open an email draft first.")
            return None, None
        subject = "Email from MailMate AI"
        body = draft
        match = re.search(r"(?im)^subject\\s*:\\s*(.+)$", draft)
        if match:
            subject = match.group(1).strip()
            body = re.sub(r"(?im)^subject\\s*:\\s*.+(?:\\n|$)", "", draft, count=1).lstrip()
        return subject, body

    def share_email(self):
        import webbrowser
        from urllib.parse import quote
        subject, body = self._draft_subject_body()
        if subject is None:
            return
        to = self._split_addresses(self.email_to_var.get())
        cc = self._split_addresses(self.email_cc_var.get())
        bcc = self._split_addresses(self.email_bcc_var.get())
        if not (to or cc or bcc):
            messagebox.showwarning("Recipients required", "Enter at least one email address in To, CC or BCC.")
            return
        # mailto supports multiple addresses. Keep body URL-encoded for special characters.
        from urllib.parse import urlencode
        params = urlencode({"subject": subject, "body": body})
        if cc:
            params += "&" + urlencode({"cc": ",".join(cc)})
        if bcc:
            params += "&" + urlencode({"bcc": ",".join(bcc)})
        url = "mailto:{0}?{1}".format(",".join(to), params)
        try:
            webbrowser.open(url)
            self.status_var.set("Email compose window opened — review and send")
        except Exception as exc:
            messagebox.showerror("Could not open email app", str(exc))

    def share_whatsapp(self):
        import webbrowser
        from urllib.parse import quote
        subject, body = self._draft_subject_body()
        if subject is None:
            return
        message = (subject + "\\n\\n" + body).strip()
        try:
            webbrowser.open("https://wa.me/?text=" + quote(message))
            self.status_var.set("WhatsApp opened — choose the contact or group and confirm")
        except Exception as exc:
            messagebox.showerror("Could not open WhatsApp", str(exc))

    def _combo_field(self, parent, label, variable, values, column):
        box = tk.Frame(parent, bg=PANEL)
        box.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 8, 0))
        tk.Label(box, text=label, bg=PANEL, fg=MUTED, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        ttk.Combobox(box, textvariable=variable, values=values, state="readonly").pack(fill="x", pady=(4, 0))

    def _small_actions(self, parent, widget, label):
        row = tk.Frame(parent, bg=PANEL); row.pack(fill="x", padx=14, pady=(0, 10))
        ttk.Button(row, text="Clear", style="Danger.TButton", command=lambda: self.clear_text(widget)).pack(side="left")
        if label == "thread":
            ttk.Button(row, text="Read aloud", command=lambda: self.read_aloud(widget)).pack(side="left", padx=6)

    def clear_text(self, widget):
        widget.delete("1.0", "end")

    def clear_all(self):
        if messagebox.askyesno("Clear workspace", "Clear the brief, email thread, signature and generated draft?"):
            for widget in (self.details, self.thread, self.output, self.signature):
                widget.delete("1.0", "end")
            self.status_var.set("Workspace cleared")

    def _get_text(self, widget):
        return widget.get("1.0", "end").strip()

    def refresh_models(self):
        key = self.api_key.get().strip()
        if not key:
            messagebox.showinfo("API key required", "Paste your Gemini API key first.")
            return
        self.status_var.set("Checking Gemini connection and models…")
        self.connection_label.config(text="●  Checking connection", fg="#C18B22")
        def work():
            try:
                models = fetch_models(key)
                if not models:
                    raise RuntimeError("The API key returned no models supporting generateContent.")
                def done():
                    self.model_combo["values"] = models
                    current = self.model_var.get().strip()
                    if current not in models:
                        self.model_var.set(models[0])
                    self.connection_label.config(text="●  API key accepted · model list loaded", fg=GREEN)
                    self.status_var.set("{0} compatible models found".format(len(models)))
                self.root.after(0, done)
            except Exception as exc:
                self.root.after(0, lambda: self._show_model_error(str(exc)))
        threading.Thread(target=work, daemon=True).start()

    def _show_model_error(self, error):
        self.connection_label.config(text="●  Connection check failed", fg=DANGER)
        self.status_var.set("Could not load models")
        messagebox.showerror("Gemini connection problem", error)

    def generate(self):
        if self.busy:
            return
        key = self.api_key.get().strip()
        brief = self._get_text(self.details)
        thread = self._get_text(self.thread)
        if not key:
            messagebox.showwarning("API key required", "Enter your Gemini API key first.")
            return
        if not brief:
            messagebox.showwarning("Email brief required", "Describe what the email should communicate.")
            return
        signature = self._get_text(self.signature)
        self.data["signature"] = signature
        self.data["last_model"] = self.model_var.get().strip()
        save_data(self.data)
        prompt = """You are MailMate, a highly capable professional email writing assistant.
Write a polished, natural email using only the facts supplied below.

TASK: {task}
TONE: {tone}
LENGTH: {length}
OUTPUT LANGUAGE: {language}

USER BRIEF:
{brief}

PREVIOUS EMAIL THREAD / RECEIVED MESSAGE:
{thread}

SIGNATURE:
{signature}

Rules:
1. Start with a useful Subject: line, then the email body.
2. For a reply, directly address the sender's actual points and preserve context.
3. Preserve names, dates, amounts, places, and commitments exactly as provided.
4. Never invent facts, approvals, promises, attachments, or events.
5. If an essential fact is missing, insert a short [placeholder] instead of guessing.
6. Use natural, human professional language; avoid generic filler and excessive formality.
7. Respect the requested tone, length and language.
8. Append the supplied signature if it is relevant.
9. Return only the completed email draft, without explaining your process.
""".format(task=self.task_var.get(), tone=self.tone_var.get(), length=self.length_var.get(),
           language=self.language_var.get(), brief=brief, thread=thread or "No thread supplied.",
           signature=signature or "No signature supplied.")
        self.busy = True
        self.generate_btn.config(state="disabled")
        self.status_var.set("Generating securely in the background…")
        self.connection_label.config(text="●  Request in progress", fg="#C18B22")
        model = self.model_var.get().strip() or DEFAULT_MODEL
        def work():
            try:
                result = gemini_request(key, model, prompt)
                self.root.after(0, lambda: self._generation_done(result, None))
            except Exception as exc:
                self.root.after(0, lambda: self._generation_done(None, str(exc)))
        threading.Thread(target=work, daemon=True).start()

    def _generation_done(self, result, error):
        self.busy = False
        self.generate_btn.config(state="normal")
        if error:
            self.status_var.set("Generation failed — see details")
            self.connection_label.config(text="●  Needs attention", fg=DANGER)
            messagebox.showerror("Email generation failed", error)
            return
        self.output.delete("1.0", "end")
        self.output.insert("1.0", result)
        self.status_var.set("Draft generated successfully")
        self.connection_label.config(text="●  Connected · draft ready", fg=GREEN)
        self.output.see("1.0")

    def copy_draft(self):
        draft = self._get_text(self.output)
        if not draft:
            messagebox.showinfo("No draft", "Generate or open a draft first.")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(draft)
        self.status_var.set("Draft copied to clipboard")

    def save_template(self):
        brief = self._get_text(self.details)
        if not brief:
            messagebox.showinfo("No brief", "Enter an email brief before saving it as a template.")
            return
        name = simpledialog.askstring("Save template", "Give this template a name:", parent=self.root)
        if not name:
            return
        self.data.setdefault("templates", {})[name.strip()] = brief
        save_data(self.data)
        self.template_combo["values"] = list(self.data["templates"].keys())
        self.template_var.set(name.strip())
        self.status_var.set("Template saved")

    def load_template(self):
        name = self.template_var.get()
        value = self.data.get("templates", {}).get(name)
        if not value:
            messagebox.showinfo("Template", "Choose a saved template first.")
            return
        self.details.delete("1.0", "end")
        self.details.insert("1.0", value)
        self.status_var.set("Template loaded: " + name)

    def save_draft(self):
        content = self._get_text(self.output)
        if not content:
            messagebox.showinfo("No draft", "Generate an email before saving.")
            return
        default = "Email_Draft_{0}.txt".format(datetime.now().strftime("%Y%m%d_%H%M"))
        path = filedialog.asksaveasfilename(initialdir=str(DRAFT_DIR), initialfile=default,
                                            defaultextension=".txt",
                                            filetypes=[("Text files", "*.txt"), ("Markdown", "*.md")])
        if path:
            Path(path).write_text(content, encoding="utf-8")
            self.status_var.set("Draft saved")

    def open_draft(self):
        path = filedialog.askopenfilename(initialdir=str(DRAFT_DIR),
                                          filetypes=[("Email drafts", "*.txt *.md"), ("All files", "*.*")])
        if path:
            self.output.delete("1.0", "end")
            self.output.insert("1.0", Path(path).read_text(encoding="utf-8", errors="replace"))
            self.status_var.set("Draft opened")

    def read_aloud(self, widget):
        text = self._get_text(widget)
        if not text:
            messagebox.showinfo("Nothing to read", "Paste or generate some email text first.")
            return
        lang_codes = {
            "English (India)": "en", "Kannada (India)": "kn", "Hindi (India)": "hi",
            "Telugu (India)": "te", "Tamil (India)": "ta", "Marathi (India)": "mr",
            "Bengali (India)": "bn", "Gujarati (India)": "gu", "Malayalam (India)": "ml",
            "Punjabi (India)": "pa", "Urdu (India)": "ur", "English (US)": "en"
        }
        selected = self.dictation_language_var.get()
        lang = lang_codes.get(selected, "en")
        def speak():
            # gTTS supports many Indian languages and is used when local voices are unavailable.
            try:
                from gtts import gTTS
                import tempfile, os
                temp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
                temp.close()
                gTTS(text=text, lang=lang, slow=False).save(temp.name)
                try:
                    from playsound import playsound
                    playsound(temp.name)
                except ImportError:
                    import subprocess, sys
                    if sys.platform.startswith("win"):
                        os.startfile(temp.name)
                    else:
                        raise RuntimeError("Install playsound: py -m pip install playsound==1.2.2")
                try: os.unlink(temp.name)
                except Exception: pass
                return
            except ImportError:
                pass
            except Exception as exc:
                self.root.after(0, lambda e=str(exc): messagebox.showwarning(
                    "Online voice unavailable", "Could not use multilingual online speech. Trying local voices.\n" + e))
            try:
                import pyttsx3
                engine = pyttsx3.init()
                self.voice_engine = engine
                voices = engine.getProperty("voices")
                # Try to match local Windows voice metadata to selected language.
                match_terms = {"Kannada": ["kannada", "kn"], "Hindi": ["hindi", "hi"],
                               "Telugu": ["telugu", "te"], "Tamil": ["tamil", "ta"],
                               "Marathi": ["marathi", "mr"], "English": ["english", "en"]}
                term = selected.split(" ")[0]
                for voice in voices:
                    info = (str(getattr(voice, "name", "")) + " " + str(getattr(voice, "id", ""))).lower()
                    if any(t in info for t in match_terms.get(term, ["english"])):
                        engine.setProperty("voice", voice.id); break
                engine.say(text); engine.runAndWait()
                self.voice_engine = None
            except ImportError:
                self.root.after(0, lambda: messagebox.showwarning(
                    "Voice package missing",
                    "Install multilingual reading: py -m pip install gTTS playsound==1.2.2 pyttsx3"))
            except Exception as exc:
                self.root.after(0, lambda e=str(exc): messagebox.showerror("Voice error", e))
        threading.Thread(target=speak, daemon=True).start()
        self.status_var.set("Reading email aloud in " + selected + "…")

    def stop_voice(self):
        try:
            if self.voice_engine:
                self.voice_engine.stop()
        except Exception:
            pass
        self.status_var.set("Voice playback stopped")

    def dictate(self):
        language_codes = {
            "English (India)": "en-IN", "Kannada (India)": "kn-IN", "Hindi (India)": "hi-IN",
            "Telugu (India)": "te-IN", "Tamil (India)": "ta-IN", "Marathi (India)": "mr-IN",
            "Bengali (India)": "bn-IN", "Gujarati (India)": "gu-IN", "Malayalam (India)": "ml-IN",
            "Punjabi (India)": "pa-IN", "Urdu (India)": "ur-IN", "English (US)": "en-US"
        }
        selected = self.dictation_language_var.get()
        language_code = language_codes.get(selected, None)
        self.status_var.set("Starting multilingual dictation…")
        def listen():
            try:
                import sounddevice as sd
                import numpy as np
                from scipy.io.wavfile import write
                import tempfile, os
                seconds = 12
                sample_rate = 16000
                self.root.after(0, lambda: self.status_var.set("Listening — speak now (up to 12 seconds)…"))
                recording = sd.rec(int(seconds * sample_rate), samplerate=sample_rate, channels=1, dtype="int16")
                sd.wait()
                temp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
                temp.close()
                write(temp.name, sample_rate, recording)
                # Whisper can auto-detect multilingual speech. This avoids hardcoding English-US.
                try:
                    from faster_whisper import WhisperModel
                    model = WhisperModel("base", device="cpu", compute_type="int8")
                    whisper_lang = None
                    if language_code:
                        whisper_lang = language_code.split("-")[0]
                    segments, info = model.transcribe(temp.name, language=whisper_lang, beam_size=3)
                    spoken = " ".join(seg.text.strip() for seg in segments).strip()
                    os.unlink(temp.name)
                    if not spoken:
                        raise RuntimeError("No clear speech was detected. Try speaking closer to the microphone.")
                    self.root.after(0, lambda s=spoken: self._insert_dictation(s))
                    return
                except ImportError:
                    pass
                # Online fallback if Whisper is not installed.
                try:
                    import speech_recognition as sr
                    recognizer = sr.Recognizer()
                    with sr.AudioFile(temp.name) as source:
                        audio = recognizer.record(source)
                    spoken = recognizer.recognize_google(audio, language=language_code or "en-IN")
                    os.unlink(temp.name)
                    self.root.after(0, lambda s=spoken: self._insert_dictation(s))
                except ImportError:
                    raise RuntimeError("Install multilingual Whisper dictation:\npy -m pip install faster-whisper sounddevice scipy numpy")
            except Exception as exc:
                message = str(exc)
                if "PortAudio" in message or "device" in message.lower():
                    message = "Microphone device problem. Check Windows Settings > Privacy & security > Microphone and select the correct input device.\n\n" + message
                self.root.after(0, lambda m=message: messagebox.showerror("Dictation unavailable", m))
                self.root.after(0, lambda: self.status_var.set("Dictation stopped"))
        threading.Thread(target=listen, daemon=True).start()

    def _insert_dictation(self, spoken):
        current = self._get_text(self.details)
        if current and "Example:" not in current:
            self.details.insert("end", "\n" + spoken)
        else:
            self.details.delete("1.0", "end")
            self.details.insert("1.0", spoken)
        self.status_var.set("Voice dictation added to brief")

    def on_close(self):
        try:
            self.stop_voice()
            self.data["signature"] = self._get_text(self.signature)
            self.data["last_model"] = self.model_var.get().strip()
            save_data(self.data)
        except Exception:
            pass
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = EmailWritingAgent(root)
    root.mainloop()
