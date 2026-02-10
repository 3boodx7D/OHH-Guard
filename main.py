"""
OHH Guard — Drowsiness Detection System
========================================
Premium dark UI with live camera preview and background monitoring.

Usage:  python main.py
"""

import os
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk

import cv2
import numpy as np
from PIL import Image, ImageTk

from detector import DrowsinessDetector
from alarm import AlarmSystem


# ═══════════════════ PATHS ═══════════════════
def res_path(relative):
    """Resolve resource path — works for dev AND PyInstaller exe."""
    if getattr(sys, "_MEIPASS", None):
        return os.path.join(sys._MEIPASS, relative)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative)


# ═══════════════════ THEME ═══════════════════
BG       = "#0a0a14"
BG2      = "#10101e"
BG_CARD  = "#14142a"
BG_INPUT = "#1c1c38"
FG       = "#d4d4e8"
FG_DIM   = "#55557a"
RED      = "#ef4444"
RED2     = "#ff6b6b"
RED_DARK = "#7f1d1d"
GREEN    = "#22c55e"
GREEN_DK = "#14532d"
AMBER    = "#f59e0b"
CYAN     = "#06b6d4"

PW = 580   # preview width
PH = 360   # preview height


# ═══════════════════ ALERT OVERLAY ═══════════════════
class AlertOverlay:
    """Fullscreen transparent overlay — flashing red warning triangle."""

    KEY = "#010101"

    def __init__(self, root):
        self.root = root
        self.visible = False
        self._on = True
        self._job = None

        self.w = tk.Toplevel(root)
        self.w.overrideredirect(True)
        self.w.attributes("-topmost", True)
        self.w.attributes("-transparentcolor", self.KEY)
        sw = self.w.winfo_screenwidth()
        sh = self.w.winfo_screenheight()
        self.w.geometry(f"{sw}x{sh}+0+0")
        self.w.configure(bg=self.KEY)

        c = tk.Canvas(self.w, width=sw, height=sh, bg=self.KEY, highlightthickness=0)
        c.pack()
        self.c = c
        cx, cy = sw // 2, sh // 2

        # screen-edge red bars
        b = 5
        self.brd = [
            c.create_rectangle(0, 0, sw, b, fill=RED, outline=""),
            c.create_rectangle(0, sh - b, sw, sh, fill=RED, outline=""),
            c.create_rectangle(0, 0, b, sh, fill=RED, outline=""),
            c.create_rectangle(sw - b, 0, sw, sh, fill=RED, outline=""),
        ]
        # panel
        pw, ph = 480, 380
        self.pnl = c.create_rectangle(
            cx - pw//2, cy - ph//2, cx + pw//2, cy + ph//2,
            fill="#080818", outline=RED, width=3)
        # glow triangle
        t = 155
        c.create_polygon(cx, cy - t - 15, cx - t - 20, cy + t//2 + 5,
                         cx + t + 20, cy + t//2 + 5,
                         fill="#180808", outline=RED, width=2)
        # main triangle
        t = 135
        self.tri = c.create_polygon(
            cx, cy - t - 5, cx - t - 10, cy + t//2,
            cx + t + 10, cy + t//2, fill=RED, outline="#991b1b", width=3)
        # inner triangle
        t2 = 105
        c.create_polygon(cx, cy - t2 + 5, cx - t2, cy + t2//2 - 10,
                         cx + t2, cy + t2//2 - 10, fill="#dc2626", outline="")
        # !
        c.create_text(cx, cy - 15, text="!", font=("Arial Black", 96, "bold"), fill="white")
        # text
        self.wtxt = c.create_text(
            cx, cy + 115, text="⚠  WAKE UP!  ⚠",
            font=("Arial Black", 34, "bold"), fill=RED)
        c.create_text(cx, cy + 160, text="Drowsiness Detected — Open Your Eyes!",
                      font=("Segoe UI", 15), fill="#888")
        self.w.withdraw()

    def show(self):
        if not self.visible:
            self.w.deiconify()
            self.w.lift()
            self.w.attributes("-topmost", True)
            self.visible = True
            self._flash()

    def hide(self):
        if self.visible:
            self.w.withdraw()
            self.visible = False
            if self._job:
                self.root.after_cancel(self._job)
                self._job = None

    def _flash(self):
        if not self.visible:
            return
        self._on = not self._on
        a = RED if self._on else RED2
        for br in self.brd:
            self.c.itemconfig(br, fill=a)
        self.c.itemconfig(self.tri, fill=a)
        self.c.itemconfig(self.wtxt, fill=a)
        self.c.itemconfig(self.pnl, outline=a)
        self._job = self.root.after(350, self._flash)


# ═══════════════════ CAMERA SCANNER ═══════════════════
def scan_cameras(n=8):
    cams = []
    for i in range(n):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        if cap.isOpened():
            cams.append(i)
            cap.release()
    return cams


# ═══════════════════ MAIN APP ═══════════════════
class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("OHH Guard")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)

        # icon
        ico = res_path("icon.ico")
        if os.path.exists(ico):
            self.root.iconbitmap(ico)

        # center
        ww, wh = 640, 700
        sx = (self.root.winfo_screenwidth() - ww) // 2
        sy = (self.root.winfo_screenheight() - wh) // 2
        self.root.geometry(f"{ww}x{wh}+{sx}+{sy}")

        # style ttk
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("D.TCombobox", fieldbackground=BG_INPUT, background=BG_INPUT,
                     foreground=FG, arrowcolor=FG, borderwidth=0, padding=6)
        s.map("D.TCombobox",
              fieldbackground=[("readonly", BG_INPUT)],
              selectbackground=[("readonly", BG_INPUT)],
              selectforeground=[("readonly", FG)],
              background=[("readonly", BG_INPUT)])

        self.detector = None
        self.alarm = None
        self.alert = AlertOverlay(self.root)
        self.monitoring = False
        self.is_drowsy = False
        self._cap = None
        self._latest_frame = None
        self._latest_result = None
        self._lock = threading.Lock()
        self._cam_indices = []

        self._build_ui()
        self._scan()
        self.root.protocol("WM_DELETE_WINDOW", self._quit)
        self.root.mainloop()

    # ─────────── UI ───────────
    def _build_ui(self):
        r = self.root

        # ── HEADER ──
        hdr = tk.Frame(r, bg=BG2, height=56)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        tk.Label(hdr, text="🛡", font=("Segoe UI Emoji", 22),
                 bg=BG2, fg=RED).pack(side="left", padx=(18, 4), pady=8)
        tk.Label(hdr, text="OHH Guard", font=("Segoe UI", 18, "bold"),
                 bg=BG2, fg=FG).pack(side="left", pady=8)

        # status pill (right side of header)
        self._pill = tk.Frame(hdr, bg=BG_INPUT, padx=10, pady=4)
        self._pill.pack(side="right", padx=16, pady=12)
        self._dot = tk.Label(self._pill, text="●", font=("Arial", 10),
                              bg=BG_INPUT, fg=FG_DIM)
        self._dot.pack(side="left")
        self._stxt = tk.Label(self._pill, text="  Idle", font=("Segoe UI", 9),
                               bg=BG_INPUT, fg=FG_DIM)
        self._stxt.pack(side="left")

        # red accent line
        tk.Frame(r, bg=RED, height=2).pack(fill="x")

        # ── CAMERA PREVIEW ──
        pf = tk.Frame(r, bg=BG, padx=2, pady=2)
        pf.pack(padx=24, pady=(14, 8))

        # border glow effect
        glow = tk.Frame(pf, bg=BG_INPUT, padx=1, pady=1)
        glow.pack()

        self.preview = tk.Label(glow, bg="#000", width=PW, height=PH)
        self.preview.pack()
        self._placeholder("Select a camera and press Start")

        # ── EAR BAR ──
        ear_row = tk.Frame(r, bg=BG)
        ear_row.pack(fill="x", padx=26, pady=(4, 6))

        tk.Label(ear_row, text="EAR", font=("Consolas", 8, "bold"),
                 bg=BG, fg=FG_DIM).pack(side="left")

        bar_bg = tk.Frame(ear_row, bg=BG_INPUT, height=10)
        bar_bg.pack(side="left", fill="x", expand=True, padx=8, pady=4)
        self.ear_bar = tk.Canvas(bar_bg, height=10, bg=BG_INPUT, highlightthickness=0)
        self.ear_bar.pack(fill="x")
        self.ear_fill = self.ear_bar.create_rectangle(0, 0, 0, 10, fill=GREEN, outline="")
        self.ear_line = self.ear_bar.create_line(0, 0, 0, 10, fill=RED, width=2)

        self.ear_lbl = tk.Label(ear_row, text="-.---", font=("Consolas", 9),
                                 bg=BG, fg=FG_DIM, width=5)
        self.ear_lbl.pack(side="right")

        # ── SETTINGS CARD ──
        card = tk.Frame(r, bg=BG_CARD, highlightthickness=1,
                        highlightbackground="#1f1f3a")
        card.pack(fill="x", padx=24, pady=(4, 8))

        # inner padding
        inner = tk.Frame(card, bg=BG_CARD, padx=16, pady=12)
        inner.pack(fill="x")

        # row 1: camera selector
        r1 = tk.Frame(inner, bg=BG_CARD)
        r1.pack(fill="x", pady=(0, 10))

        tk.Label(r1, text="📷", font=("Segoe UI Emoji", 12),
                 bg=BG_CARD, fg=FG).pack(side="left", padx=(0, 6))
        tk.Label(r1, text="Camera", font=("Segoe UI", 10, "bold"),
                 bg=BG_CARD, fg=FG).pack(side="left")

        self.scan_btn = tk.Button(r1, text="⟳ Scan", font=("Segoe UI", 9),
                                   bg=BG_INPUT, fg=FG, bd=0, padx=10, pady=2,
                                   activebackground=RED, activeforeground="white",
                                   cursor="hand2", command=self._scan)
        self.scan_btn.pack(side="right")

        self.cam_var = tk.StringVar()
        self.cam_cb = ttk.Combobox(r1, textvariable=self.cam_var,
                                    state="readonly", width=22,
                                    font=("Segoe UI", 10), style="D.TCombobox")
        self.cam_cb.pack(side="right", padx=8)

        # divider
        tk.Frame(inner, bg="#1f1f3a", height=1).pack(fill="x", pady=4)

        # row 2: sensitivity + delay
        r2 = tk.Frame(inner, bg=BG_CARD)
        r2.pack(fill="x", pady=(6, 0))

        # sensitivity
        sf = tk.Frame(r2, bg=BG_CARD)
        sf.pack(side="left", fill="x", expand=True)
        sh = tk.Frame(sf, bg=BG_CARD)
        sh.pack(anchor="w")
        tk.Label(sh, text="Sensitivity", font=("Segoe UI", 9, "bold"),
                 bg=BG_CARD, fg=FG_DIM).pack(side="left")
        self.sv_lbl = tk.Label(sh, text="0.22", font=("Consolas", 9),
                                bg=BG_CARD, fg=CYAN)
        self.sv_lbl.pack(side="left", padx=6)
        self.sens_var = tk.DoubleVar(value=0.22)
        tk.Scale(sf, from_=0.12, to=0.35, resolution=0.01, orient="horizontal",
                 variable=self.sens_var, bg=BG_CARD, fg=BG_CARD,
                 troughcolor=BG_INPUT, highlightthickness=0, bd=0,
                 sliderrelief="flat", activebackground=RED, length=180,
                 showvalue=False, command=self._on_sens).pack(anchor="w")

        # spacer
        tk.Frame(r2, bg="#1f1f3a", width=1, height=40).pack(side="left", padx=12)

        # delay
        df = tk.Frame(r2, bg=BG_CARD)
        df.pack(side="left", fill="x", expand=True)
        dh = tk.Frame(df, bg=BG_CARD)
        dh.pack(anchor="w")
        tk.Label(dh, text="Delay", font=("Segoe UI", 9, "bold"),
                 bg=BG_CARD, fg=FG_DIM).pack(side="left")
        self.dv_lbl = tk.Label(dh, text="1.5s", font=("Consolas", 9),
                                bg=BG_CARD, fg=CYAN)
        self.dv_lbl.pack(side="left", padx=6)
        self.delay_var = tk.DoubleVar(value=1.5)
        tk.Scale(df, from_=0.5, to=5.0, resolution=0.5, orient="horizontal",
                 variable=self.delay_var, bg=BG_CARD, fg=BG_CARD,
                 troughcolor=BG_INPUT, highlightthickness=0, bd=0,
                 sliderrelief="flat", activebackground=RED, length=160,
                 showvalue=False, command=self._on_delay).pack(anchor="w")

        # ── BUTTON ──
        self.btn = tk.Button(
            r, text="▶   START MONITORING", font=("Segoe UI", 14, "bold"),
            bg=RED, fg="white", bd=0, pady=14, cursor="hand2",
            activebackground=RED2, activeforeground="white",
            command=self._toggle)
        self.btn.pack(fill="x", padx=24, pady=(6, 14))
        self.btn.bind("<Enter>", lambda e: self.btn.config(
            bg=RED2 if not self.monitoring else "#4ade80"))
        self.btn.bind("<Leave>", lambda e: self.btn.config(
            bg=RED if not self.monitoring else GREEN_DK))

        # ── FOOTER ──
        tk.Label(r, text="Minimize this window after starting — monitoring runs in background",
                 font=("Segoe UI", 8), bg=BG, fg=FG_DIM).pack(pady=(0, 8))

    # ─────────── HELPERS ───────────
    def _placeholder(self, text):
        img = np.zeros((PH, PW, 3), dtype=np.uint8)
        img[:] = (10, 10, 20)
        # center text
        (tw, _), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 1)
        x = (PW - tw) // 2
        cv2.putText(img, text, (x, PH // 2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, (80, 80, 120), 1, cv2.LINE_AA)
        self._show(img)

    def _show(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        imgtk = ImageTk.PhotoImage(image=Image.fromarray(rgb))
        self.preview.configure(image=imgtk, width=PW, height=PH)
        self.preview.image = imgtk

    def _status(self, txt, color):
        self._dot.config(fg=color)
        self._stxt.config(text=f"  {txt}", fg=color)
        self._pill.config(bg=BG_INPUT)
        self._dot.config(bg=BG_INPUT)
        self._stxt.config(bg=BG_INPUT)

    def _on_sens(self, v):
        self.sv_lbl.config(text=f"{float(v):.2f}")
        if self.detector:
            self.detector.EAR_THRESHOLD = float(v)
        # update threshold line
        self.root.after_idle(self._update_ear_line)

    def _on_delay(self, v):
        self.dv_lbl.config(text=f"{float(v):.1f}s")
        if self.detector:
            self.detector.CONSECUTIVE_FRAMES = int(float(v) * 30)

    def _update_ear_line(self):
        self.ear_bar.update_idletasks()
        bw = self.ear_bar.winfo_width()
        x = int(self.sens_var.get() / 0.4 * bw)
        self.ear_bar.coords(self.ear_line, x, 0, x, 10)

    def _scan(self):
        self._status("Scanning...", AMBER)
        self.root.update()
        self._cam_indices = scan_cameras()
        if self._cam_indices:
            self.cam_cb["values"] = [f"Camera {i}" for i in self._cam_indices]
            self.cam_cb.current(0)
            self._status(f"{len(self._cam_indices)} camera(s)", GREEN)
        else:
            self.cam_cb["values"] = []
            self._status("No cameras!", RED)

    # ─────────── START / STOP ───────────
    def _toggle(self):
        if self.monitoring:
            self._stop()
        else:
            self._start()

    def _start(self):
        if not self._cam_indices:
            self._status("No camera!", RED)
            return
        idx = self.cam_cb.current()
        if idx < 0:
            self._status("Select camera!", RED)
            return

        cam_id = self._cam_indices[idx]

        self.detector = DrowsinessDetector()
        self.detector.EAR_THRESHOLD = self.sens_var.get()
        self.detector.CONSECUTIVE_FRAMES = int(self.delay_var.get() * 30)
        self.alarm = AlarmSystem()
        self.monitoring = True
        self.is_drowsy = False

        self.btn.config(text="■   STOP MONITORING", bg=GREEN_DK)
        self.cam_cb.config(state="disabled")
        self.scan_btn.config(state="disabled")

        self._cap = cv2.VideoCapture(cam_id, cv2.CAP_DSHOW)
        if not self._cap.isOpened():
            self._status("Camera failed!", RED)
            self.monitoring = False
            self.btn.config(text="▶   START MONITORING", bg=RED)
            self.cam_cb.config(state="readonly")
            self.scan_btn.config(state="normal")
            return

        self._status("Monitoring", GREEN)

        # start capture thread
        threading.Thread(target=self._capture, daemon=True).start()
        self._display()

        # auto-minimize after 1 second so guard can watch cameras
        self.root.after(1000, self._auto_minimize)

    def _auto_minimize(self):
        """Minimize to taskbar so the guard can watch security cameras."""
        if self.monitoring:
            self.root.iconify()

    def _stop(self):
        self.monitoring = False
        self.is_drowsy = False
        self.alert.hide()
        if self.alarm:
            self.alarm.stop()
            self.alarm.release()
            self.alarm = None
        if self.detector:
            self.detector.release()
            self.detector = None
        if self._cap and self._cap.isOpened():
            self._cap.release()
            self._cap = None

        self.btn.config(text="▶   START MONITORING", bg=RED)
        self.cam_cb.config(state="readonly")
        self.scan_btn.config(state="normal")
        self._status("Stopped", FG_DIM)
        self._placeholder("Monitoring stopped")

    # ─────────── CAPTURE THREAD ───────────
    def _capture(self):
        while self.monitoring and self._cap and self._cap.isOpened():
            ret, frame = self._cap.read()
            if not ret:
                time.sleep(0.01)
                continue
            frame = cv2.flip(frame, 1)
            frame = cv2.resize(frame, (PW, PH))
            result = self.detector.process_frame(frame)
            with self._lock:
                self._latest_frame = frame
                self._latest_result = result
            self.is_drowsy = result["is_drowsy"]
            time.sleep(0.005)

    # ─────────── DISPLAY LOOP ───────────
    def _display(self):
        if not self.monitoring:
            return

        frame = result = None
        with self._lock:
            if self._latest_frame is not None:
                frame = self._latest_frame.copy()
                result = self._latest_result.copy()

        if frame is not None and result is not None:
            self._annotate(frame, result)
            self._show(frame)
            self._update_ear(result["ear"])

            if result["is_drowsy"]:
                self.alert.show()
                if self.alarm:
                    self.alarm.start()
                self._status("⚠ DROWSY!", RED)
                # restore window so guard sees the issue
                if self.root.state() == "iconic":
                    self.root.deiconify()
            else:
                self.alert.hide()
                if self.alarm:
                    self.alarm.stop()
                if result["face_detected"]:
                    self._status("Awake ✓", GREEN)
                else:
                    self._status("No face", AMBER)

        self.root.after(33, self._display)

    def _annotate(self, frame, result):
        h, w = frame.shape[:2]
        if result["face_detected"] and result["landmarks"]:
            lms = result["landmarks"]
            drowsy = result["is_drowsy"]
            col = (0, 0, 240) if drowsy else (0, 200, 80)

            # eyes
            for eye in [DrowsinessDetector.LEFT_EYE, DrowsinessDetector.RIGHT_EYE]:
                pts = [(int(lms[i].x * w), int(lms[i].y * h)) for i in eye]
                cv2.polylines(frame, [np.array(pts, np.int32).reshape(-1, 1, 2)],
                              True, col, 2, cv2.LINE_AA)
                for p in pts:
                    cv2.circle(frame, p, 2, (255, 255, 255), -1, cv2.LINE_AA)

            # jawline
            jaw = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
                   397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
                   172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109, 10]
            jpts = [(int(lms[i].x * w), int(lms[i].y * h)) for i in jaw]
            cv2.polylines(frame, [np.array(jpts, np.int32).reshape(-1, 1, 2)],
                          False, (60, 60, 90), 1, cv2.LINE_AA)

            # badge
            badge = "DROWSY" if drowsy else "AWAKE"
            bc = (0, 0, 180) if drowsy else (0, 140, 50)
            tw = cv2.getTextSize(badge, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)[0][0]
            cv2.rectangle(frame, (8, 8), (tw + 22, 32), bc, -1)
            cv2.putText(frame, badge, (14, 26),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)

            # EAR on video
            ear_s = f"EAR {result['ear']:.3f}"
            tw2 = cv2.getTextSize(ear_s, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)[0][0]
            cv2.rectangle(frame, (w - tw2 - 20, 8), (w - 6, 30), (20, 20, 40), -1)
            cv2.putText(frame, ear_s, (w - tw2 - 14, 24),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 180, 210), 1, cv2.LINE_AA)
        else:
            cv2.rectangle(frame, (8, 8), (130, 32), (30, 30, 50), -1)
            cv2.putText(frame, "NO FACE", (14, 26),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 140, 40), 2, cv2.LINE_AA)

    def _update_ear(self, ear):
        self.ear_bar.update_idletasks()
        bw = max(self.ear_bar.winfo_width(), 1)
        fill_w = min(int(ear / 0.4 * bw), bw)
        color = GREEN if ear >= self.sens_var.get() else RED
        self.ear_bar.coords(self.ear_fill, 0, 0, fill_w, 10)
        self.ear_bar.itemconfig(self.ear_fill, fill=color)
        # threshold line
        tx = int(self.sens_var.get() / 0.4 * bw)
        self.ear_bar.coords(self.ear_line, tx, 0, tx, 10)
        self.ear_lbl.config(text=f"{ear:.3f}")

    # ─────────── QUIT ───────────
    def _quit(self):
        self.monitoring = False
        if self.alarm:
            self.alarm.release()
        if self.detector:
            self.detector.release()
        if self._cap and self._cap.isOpened():
            self._cap.release()
        self.root.destroy()


if __name__ == "__main__":
    App()
