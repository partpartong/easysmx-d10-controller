#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EasySMX D10 Controller Tester v1.1
===================================
Software sederhana untuk test controller EasySMX D10 di PC (Windows).

Fitur:
  - Baca baterai (via XInput, untuk mode wireless)
  - Test tombol (button test) — semua tombol menyala saat ditekan
  - Test analog stick & trigger — visual posisi stick + nilai axis
  - Cek error — deteksi stick drift, tombol macet, dan status koneksi
    (durasi bisa dipilih 3/5/10/30 detik, hasil menampilkan Avg Error %)
  - Test getar — getar motor kiri / kanan / keduanya selama 1 detik
  - Metode 1 klik — colok controller, buka aplikasi, klik MULAI TEST

Cara pakai:
  1. Install Python 3.10+ dan jalankan:  pip install pygame
  2. Colok EasySMX D10 (USB / dongle 2.4GHz / Bluetooth)
     - Disarankan pakai mode XInput (biasanya tombol Home + X, cek manual)
  3. Jalankan:  python main.py
     atau build jadi .exe dengan build.bat (butuh PyInstaller)

Dibuat untuk papatong — 2 Des 2026.
"""

import math
import os
import sys
import time
import tkinter as tk
from tkinter import ttk

# ---------------------------------------------------------------------------
# pygame (baca input joystick) — jangan buka window video sendiri
# ---------------------------------------------------------------------------
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
try:
    import pygame
    HAS_PYGAME = True
except ImportError:
    pygame = None
    HAS_PYGAME = False

# ---------------------------------------------------------------------------
# Baterai via XInput (Windows saja)
# ---------------------------------------------------------------------------
import ctypes


def get_battery_xinput(user_index=0):
    """Baca baterai controller XInput.

    Return (persen, keterangan) atau (None, alasan).
    XInputGetBatteryInformation hanya jalan untuk controller wireless
    dalam mode XInput. Kalau pakai kabel / mode DInput -> tidak tersedia.
    """
    if sys.platform != "win32":
        return None, "Hanya tersedia di Windows"
    try:
        try:
            xinput = ctypes.windll.xinput1_4
        except Exception:
            xinput = ctypes.windll.xinput1_3

        class XINPUT_BATTERY_INFORMATION(ctypes.Structure):
            _fields_ = [("BatteryType", ctypes.c_ubyte),
                        ("BatteryLevel", ctypes.c_ubyte)]

        info = XINPUT_BATTERY_INFORMATION()
        # devType 0 = gamepad
        res = xinput.XInputGetBatteryInformation(
            user_index, 0, ctypes.byref(info))
        if res != 0:
            return None, "Tidak terdeteksi (mode XInput?)"
        tipe = {0: "Terputus", 1: "Kabel (Wired)", 2: "Alkaline",
                3: "NiMH", 4: "Tidak diketahui"}.get(info.BatteryType, "?")
        if info.BatteryType == 1:
            return 100, "Kabel (Wired) — tidak pakai baterai"
        persen = {0: 0, 1: 25, 2: 50, 3: 100}.get(info.BatteryLevel, None)
        return persen, tipe
    except Exception as e:  # noqa: BLE001 - tampilkan apa adanya
        return None, "Tidak tersedia (%s)" % e


# ---------------------------------------------------------------------------
# Pemetaan tombol/axis standar XInput (via SDL/pygame)
# ---------------------------------------------------------------------------
BUTTONS = [
    (0, "A"), (1, "B"), (2, "X"), (3, "Y"),
    (4, "LB"), (5, "RB"), (6, "Back"), (7, "Start"),
    (8, "L3"), (9, "R3"),
]
# axis: 0 LX, 1 LY, 2 RX, 3 RY, 4 LT, 5 RT
DPAD = [(0, "D-Up"), (1, "D-Down"), (2, "D-Left"), (3, "D-Right")]


def clamp(v, lo=-1.0, hi=1.0):
    return max(lo, min(hi, v))


class Controller:
    """Pembungkus pygame joystick + auto reconnect."""

    def __init__(self):
        self.joy = None
        self.name = ""
        self.index = 0
        self.last_error = ""
        if HAS_PYGAME:
            try:
                pygame.init()
                pygame.joystick.init()
            except Exception as e:  # noqa: BLE001
                self.last_error = str(e)

    def refresh(self):
        """Cari controller pertama yang tersedia. Return True kalau ketemu."""
        if not HAS_PYGAME:
            self.last_error = "pygame belum terinstall (pip install pygame)"
            return False
        try:
            pygame.joystick.quit()
            pygame.joystick.init()
            count = pygame.joystick.get_count()
            if count == 0:
                self.joy = None
                self.name = ""
                self.last_error = "Tidak ada controller terdeteksi"
                return False
            self.joy = pygame.joystick.Joystick(0)
            self.joy.init()
            self.name = self.joy.get_name()
            self.last_error = ""
            return True
        except Exception as e:  # noqa: BLE001
            self.joy = None
            self.last_error = str(e)
            return False

    def read(self):
        """Baca state controller. Return dict atau None kalau tidak ada."""
        if not HAS_PYGAME or self.joy is None:
            return None
        try:
            pygame.event.pump()
            n_btn = self.joy.get_numbuttons()
            n_axis = self.joy.get_numaxes()
            buttons = {}
            for idx, label in BUTTONS:
                buttons[label] = bool(self.joy.get_button(idx)) if idx < n_btn else False
            axes = {}
            for i in range(min(n_axis, 6)):
                axes[i] = clamp(self.joy.get_axis(i))
            # D-pad dari hat 0: (x, y) -> x: -1 kiri / 1 kanan, y: 1 atas / -1 bawah
            dpad = {"D-Up": False, "D-Down": False,
                    "D-Left": False, "D-Right": False}
            try:
                hx, hy = self.joy.get_hat(0)
                dpad["D-Up"] = hy > 0
                dpad["D-Down"] = hy < 0
                dpad["D-Left"] = hx < 0
                dpad["D-Right"] = hx > 0
            except Exception:
                pass
            # Trigger: SDL XInput biasanya -1 (lepas) .. 1 (tekan penuh)
            lt = axes.get(4, -1.0)
            rt = axes.get(5, -1.0)
            lt_n = clamp((lt + 1.0) / 2.0, 0.0, 1.0)
            rt_n = clamp((rt + 1.0) / 2.0, 0.0, 1.0)
            return {
                "buttons": buttons,
                "dpad": dpad,
                "lx": axes.get(0, 0.0), "ly": axes.get(1, 0.0),
                "rx": axes.get(2, 0.0), "ry": axes.get(3, 0.0),
                "lt": lt_n, "rt": rt_n,
                "n_buttons": n_btn, "n_axes": n_axis,
            }
        except Exception as e:  # noqa: BLE001 - controller mungkin dicabut
            self.last_error = str(e)
            self.joy = None
            return None


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("EasySMX D10 — Controller Tester")
        self.geometry("640x810")
        self.resizable(False, False)

        self.ctrl = Controller()
        self.testing = False
        self.batt_percent = None
        self.batt_info = ""
        self.diag_samples = []      # untuk cek drift
        self.diag_running = False
        self.diag_start = 0.0
        self.diag_duration_var = tk.StringVar(value="5")

        self._build_ui()
        self._detect_controller()
        self.after(100, self._tick)

    # -- UI ---------------------------------------------------------------
    def _build_ui(self):
        pad = {"padx": 8, "pady": 4}

        # Judul + status
        top = ttk.Frame(self)
        top.pack(fill="x", **pad)
        ttk.Label(top, text="EasySMX D10 Controller Tester",
                  font=("Segoe UI", 14, "bold")).pack(side="left")
        self.status_var = tk.StringVar(value="Mencari controller...")
        ttk.Label(top, textvariable=self.status_var,
                  font=("Segoe UI", 10)).pack(side="right")

        # Baterai
        batt = ttk.LabelFrame(self, text="Baterai")
        batt.pack(fill="x", **pad)
        self.batt_bar = ttk.Progressbar(batt, length=400, maximum=100)
        self.batt_bar.pack(side="left", padx=8, pady=6)
        self.batt_var = tk.StringVar(value="-")
        ttk.Label(batt, textvariable=self.batt_var,
                  font=("Segoe UI", 11, "bold")).pack(side="left", padx=6)
        ttk.Button(batt, text="Cek Baterai",
                   command=self._check_battery).pack(side="right", padx=8)

        # Tombol aksi (1 klik)
        act = ttk.Frame(self)
        act.pack(fill="x", **pad)
        self.btn_start = ttk.Button(act, text="▶  MULAI TEST",
                                    command=self._start_test)
        self.btn_start.pack(side="left", expand=True, fill="x", padx=4)
        ttk.Button(act, text="■  STOP",
                   command=self._stop_test).pack(side="left", expand=True,
                                                fill="x", padx=4)
        ttk.Button(act, text="🔍  CEK ERROR",
                   command=self._run_diagnostics).pack(side="left", expand=True,
                                                      fill="x", padx=4)
        ttk.Button(act, text="↻  Refresh",
                   command=self._detect_controller).pack(side="left", padx=4)

        # Pengaturan cek error + test getar
        opt = ttk.Frame(self)
        opt.pack(fill="x", **pad)
        ttk.Label(opt, text="Durasi Cek Error:").pack(side="left", padx=4)
        self.diag_duration = ttk.Combobox(
            opt, textvariable=self.diag_duration_var,
            values=["3", "5", "10", "30"], width=4, state="readonly")
        self.diag_duration.pack(side="left")
        ttk.Label(opt, text="detik").pack(side="left", padx=2)
        ttk.Separator(opt, orient="vertical").pack(side="left", fill="y",
                                                   padx=10)
        ttk.Label(opt, text="Getar (1 detik):").pack(side="left", padx=4)
        ttk.Button(opt, text="Kiri",
                   command=lambda: self._test_rumble(1.0, 0.0)).pack(
                       side="left", padx=2)
        ttk.Button(opt, text="Kanan",
                   command=lambda: self._test_rumble(0.0, 1.0)).pack(
                       side="left", padx=2)
        ttk.Button(opt, text="Keduanya",
                   command=lambda: self._test_rumble(1.0, 1.0)).pack(
                       side="left", padx=2)

        # Tombol-tombol
        bf = ttk.LabelFrame(self, text="Tombol  (menyala saat ditekan)")
        bf.pack(fill="x", **pad)
        self.btn_widgets = {}
        row1 = ["A", "B", "X", "Y", "LB", "RB", "LT", "RT"]
        row2 = ["Back", "Start", "L3", "R3",
                "D-Up", "D-Down", "D-Left", "D-Right"]
        for r, labels in enumerate((row1, row2)):
            for c, label in enumerate(labels):
                w = tk.Label(bf, text=label, width=7, height=2,
                             relief="raised", bg="#e8e8e8",
                             font=("Segoe UI", 10, "bold"))
                w.grid(row=r, column=c, padx=3, pady=3)
                self.btn_widgets[label] = w

        # Analog stick
        af = ttk.LabelFrame(self, text="Analog Stick & Trigger")
        af.pack(fill="x", **pad)
        left = ttk.Frame(af)
        left.pack(side="left", padx=10, pady=6)
        ttk.Label(left, text="Stick Kiri (L)").pack()
        self.cv_l = tk.Canvas(left, width=130, height=130, bg="white",
                              highlightthickness=1, highlightbackground="#999")
        self.cv_l.pack()
        self.lx_var = tk.StringVar(value="X: 0.00   Y: 0.00")
        ttk.Label(left, textvariable=self.lx_var).pack()

        right = ttk.Frame(af)
        right.pack(side="left", padx=10, pady=6)
        ttk.Label(right, text="Stick Kanan (R)").pack()
        self.cv_r = tk.Canvas(right, width=130, height=130, bg="white",
                              highlightthickness=1, highlightbackground="#999")
        self.cv_r.pack()
        self.rx_var = tk.StringVar(value="X: 0.00   Y: 0.00")
        ttk.Label(right, textvariable=self.rx_var).pack()

        trig = ttk.Frame(af)
        trig.pack(side="left", padx=10, pady=6, fill="y")
        ttk.Label(trig, text="Trigger").pack()
        ttk.Label(trig, text="LT").pack(anchor="w")
        self.lt_bar = ttk.Progressbar(trig, length=120, maximum=100)
        self.lt_bar.pack()
        self.lt_var = tk.StringVar(value="0%")
        ttk.Label(trig, textvariable=self.lt_var).pack(anchor="w")
        ttk.Label(trig, text="RT").pack(anchor="w")
        self.rt_bar = ttk.Progressbar(trig, length=120, maximum=100)
        self.rt_bar.pack()
        self.rt_var = tk.StringVar(value="0%")
        ttk.Label(trig, textvariable=self.rt_var).pack(anchor="w")

        # Hasil cek error
        rf = ttk.LabelFrame(self, text="Hasil Cek Error")
        rf.pack(fill="both", expand=True, **pad)
        self.result = tk.Text(rf, height=9, wrap="word",
                              font=("Consolas", 10))
        self.result.pack(fill="both", expand=True, padx=6, pady=6)
        self.result.insert("end",
                           "Klik MULAI TEST untuk memantau tombol & analog "
                           "secara live.\n"
                           "Klik CEK ERROR untuk tes drift stick & tombol "
                           "macet (lepas semua tombol & stick dulu).\n"
                           "Durasi cek error bisa diubah di atas "
                           "(3/5/10/30 detik) — makin lama makin akurat "
                           "Avg Error-nya.\n")
        self.result.config(state="disabled")

        # Footer
        ttk.Label(self, text="Tips: pakai mode XInput untuk hasil terbaik. "
                  "Baterai hanya terbaca di mode wireless + XInput.",
                  font=("Segoe UI", 9), foreground="#555").pack(pady=4)

    # -- Logika -------------------------------------------------------------
    def _log(self, text):
        self.result.config(state="normal")
        self.result.insert("end", text + "\n")
        self.result.see("end")
        self.result.config(state="disabled")

    def _detect_controller(self):
        if not HAS_PYGAME:
            self.status_var.set("pygame belum terinstall — pip install pygame")
            self._log("[!] pygame belum terinstall. Jalankan: pip install pygame")
            return
        if self.ctrl.refresh():
            self.status_var.set("Terhubung: %s" % self.ctrl.name)
            self._log("[OK] Controller terdeteksi: %s" % self.ctrl.name)
            self._check_battery()
        else:
            self.status_var.set("Tidak ada controller — %s" % self.ctrl.last_error)
            self._log("[!] %s" % self.ctrl.last_error)

    def _check_battery(self):
        persen, info = get_battery_xinput(0)
        self.batt_percent = persen
        self.batt_info = info
        if persen is None:
            self.batt_bar["value"] = 0
            self.batt_var.set("Tidak tersedia — %s" % info)
        else:
            self.batt_bar["value"] = persen
            self.batt_var.set("%d%%  (%s)" % (persen, info))

    def _start_test(self):
        if not HAS_PYGAME:
            self._log("[!] Install pygame dulu: pip install pygame")
            return
        if self.ctrl.joy is None:
            self._detect_controller()
            if self.ctrl.joy is None:
                return
        self.testing = True
        self.btn_start.config(state="disabled")
        self._log("[>] Test live dimulai — tekan tombol / gerakkan stick.")

    def _stop_test(self):
        self.testing = False
        self.btn_start.config(state="normal")
        self._log("[■] Test dihentikan.")

    def _run_diagnostics(self):
        """Cek drift stick + tombol macet selama durasi yang dipilih."""
        if self.ctrl.joy is None:
            self._detect_controller()
            if self.ctrl.joy is None:
                return
        try:
            dur = int(self.diag_duration_var.get())
        except ValueError:
            dur = 5
        self._log("[🔍] Cek error dimulai — LEPAS semua tombol & stick, "
                  "tunggu %d detik..." % dur)
        self.diag_samples = []
        self.diag_running = True
        self.diag_start = time.time()
        self.after(dur * 1000 + 100, self._finish_diagnostics)

    def _finish_diagnostics(self):
        self.diag_running = False
        s = self.diag_samples
        if not s:
            self._log("[!] Tidak ada sampel — controller terputus?")
            return
        max_lx = max(abs(x["lx"]) for x in s)
        max_ly = max(abs(x["ly"]) for x in s)
        max_rx = max(abs(x["rx"]) for x in s)
        max_ry = max(abs(x["ry"]) for x in s)
        drift_l = max(max_lx, max_ly)
        drift_r = max(max_rx, max_ry)
        # Avg Error % = rata-rata jarak stick dari titik tengah (0,0),
        # dalam persen dari jangkauan penuh. 0% = diam sempurna.
        avg_l = sum(math.hypot(x["lx"], x["ly"]) for x in s) / len(s) * 100
        avg_r = sum(math.hypot(x["rx"], x["ry"]) for x in s) / len(s) * 100
        stuck = [k for k in s[0]["buttons"]
                 if all(x["buttons"][k] for x in s)]
        self._log("--- Hasil Cek Error (%d sampel, %.1f detik) ---"
                  % (len(s), time.time() - self.diag_start))
        self._log("Stick kiri  avg error: %.2f%%  |  max offset: %.2f  %s"
                  % (avg_l, drift_l, "DRIFT!" if drift_l > 0.15 else "OK"))
        self._log("Stick kanan avg error: %.2f%%  |  max offset: %.2f  %s"
                  % (avg_r, drift_r, "DRIFT!" if drift_r > 0.15 else "OK"))
        self._log("Tombol macet: %s"
                  % (", ".join(stuck) if stuck else "tidak ada"))
        if drift_l > 0.15 or drift_r > 0.15:
            self._log("Saran: coba kalibrasi ulang di Windows "
                      "(joy.cpl) atau bersihkan stick.")
        else:
            self._log("Semua OK — tidak ada drift / tombol macet.")

    def _test_rumble(self, low, high):
        """Getar motor kiri (low) / kanan (high) selama 1 detik."""
        if self.ctrl.joy is None:
            self._detect_controller()
            if self.ctrl.joy is None:
                return
        try:
            ok = self.ctrl.joy.rumble(low, high, 1000)
        except Exception as e:  # noqa: BLE001 - tampilkan apa adanya
            self._log("[!] Getar gagal: %s" % e)
            return
        if ok:
            if low and not high:
                nama = "kiri"
            elif high and not low:
                nama = "kanan"
            else:
                nama = "keduanya"
            self._log("[🔊] Getar %s 1 detik..." % nama)
        else:
            self._log("[!] Controller ini tidak mendukung getar via pygame "
                      "(coba mode XInput).")

    # -- Loop update ----------------------------------------------------------
    def _draw_stick(self, cv, x, y):
        cv.delete("all")
        cx, cy, r = 65, 65, 58
        cv.create_oval(cx - r, cy - r, cx + r, cy + r,
                       outline="#999", width=2)
        cv.create_line(cx - r, cy, cx + r, cy, fill="#ddd")
        cv.create_line(cx, cy - r, cx, cy + r, fill="#ddd")
        dx = clamp(x) * (r - 10)
        dy = clamp(y) * (r - 10)
        cv.create_oval(cx + dx - 9, cy + dy - 9, cx + dx + 9, cy + dy + 9,
                       fill="#2e7d32", outline="#1b5e20")

    def _tick(self):
        if self.testing or self.diag_running:
            state = self.ctrl.read()
            if state is None:
                if self.ctrl.joy is None:
                    self.status_var.set("Controller terputus — "
                                        "klik Refresh untuk sambung lagi")
                    self.testing = False
                    self.btn_start.config(state="normal")
            else:
                if self.diag_running:
                    self.diag_samples.append(state)
                # tombol
                for label, w in self.btn_widgets.items():
                    if label in state["buttons"]:
                        pressed = state["buttons"][label]
                    else:
                        pressed = state["dpad"].get(label, False)
                    w.config(bg="#4caf50" if pressed else "#e8e8e8",
                             fg="white" if pressed else "black")
                # trigger sebagai tombol juga
                self.btn_widgets["LT"].config(
                    bg="#4caf50" if state["lt"] > 0.3 else "#e8e8e8",
                    fg="white" if state["lt"] > 0.3 else "black")
                self.btn_widgets["RT"].config(
                    bg="#4caf50" if state["rt"] > 0.3 else "#e8e8e8",
                    fg="white" if state["rt"] > 0.3 else "black")
                # stick
                self._draw_stick(self.cv_l, state["lx"], state["ly"])
                self._draw_stick(self.cv_r, state["rx"], state["ry"])
                self.lx_var.set("X: %.2f   Y: %.2f"
                                % (state["lx"], state["ly"]))
                self.rx_var.set("X: %.2f   Y: %.2f"
                                % (state["rx"], state["ry"]))
                # trigger bar
                self.lt_bar["value"] = state["lt"] * 100
                self.rt_bar["value"] = state["rt"] * 100
                self.lt_var.set("%d%%" % int(state["lt"] * 100))
                self.rt_var.set("%d%%" % int(state["rt"] * 100))
        self.after(50, self._tick)


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
