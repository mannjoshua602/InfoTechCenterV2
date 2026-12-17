import sys
import math
import tkinter as tk
from tkinter import font as tkfont
from datetime import datetime

# ---------- Palette ----------
BG = "#050a14"
PANEL = "#08121f"
PANEL_HOVER = "#0f3556"
CYAN = "#00e5ff"
GLOW = "#064a5c"
MAGENTA = "#ff2bd6"
GREEN = "#00ff9c"
GREEN_GLOW = "#0a4a2f"
AMBER = "#ffb300"
RED = "#ff3355"
RED_GLOW = "#4a0a18"
TEXT = "#d8f6ff"
DIM = "#5b7088"
LINE = "#12486b"

W, H = 1100, 710
FONT = "Courier"  # replaced with the best available font once Tk is running

RealTk = tk.Tk
host = None  # the page the next module will be placed in


class EmbeddedWindow(tk.Frame):
    """Stands in for tk.Tk, so a module draws inside this window."""

    def __init__(self):
        super().__init__(host)
        self.pack(fill="both", expand=True)

    def ignore(self, *args, **kwargs):
        pass

    # Window-only commands that a frame does not need
    title = geometry = resizable = minsize = protocol = mainloop = ignore
    attributes = iconbitmap = overrideredirect = state = ignore


# ==================================================
#                  DRAWING HELPERS
# ==================================================
def pick_font(root):
    available = set(tkfont.families(root))
    for name in ("Bahnschrift", "Consolas", "Menlo", "DejaVu Sans Mono", "Courier New"):
        if name in available:
            return name
    return "Courier"


def fnt(size, bold=False):
    return (FONT, size, "bold" if bold else "normal")


def spaced(text):
    """'WELCOME ABOARD' -> 'W E L C O M E   A B O A R D'"""
    return "   ".join(" ".join(word) for word in text.split())


def lerp_color(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def box(cx, cy, r):
    return cx - r, cy - r, cx + r, cy + r


def draw_grid(cv, step=44, color="#0b1628"):
    for x in range(0, W, step):
        cv.create_line(x, 0, x, H, fill=color)
    for y in range(0, H, step):
        cv.create_line(0, y, W, y, fill=color)


def corners(cv, margin=18, length=36, color=CYAN):
    for sx, x in ((1, margin), (-1, W - margin)):
        for sy, y in ((1, margin), (-1, H - margin)):
            cv.create_line(x, y, x + sx * length, y, fill=color, width=2)
            cv.create_line(x, y, x, y + sy * length, fill=color, width=2)


def glow_text(cv, x, y, text, size, color, glow, bold=True, **options):
    """Text with a soft neon glow. Returns all item ids (main text is last)."""
    ids = []
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        ids.append(cv.create_text(x + dx, y + dy, text=text, fill=glow,
                                  font=fnt(size, bold), **options))
    ids.append(cv.create_text(x, y, text=text, fill=color,
                              font=fnt(size, bold), **options))
    return ids


def set_glow_text(cv, ids, text):
    for i in ids:
        cv.itemconfig(i, text=text)


def recolor_glow(cv, ids, color, glow):
    for i in ids[:-1]:
        cv.itemconfig(i, fill=glow)
    cv.itemconfig(ids[-1], fill=color)


def hud_panel(cv, x0, y0, x1, y1, title, cut=16):
    """Chamfered glass-style panel with a title strip."""
    cv.create_polygon(
        x0 + cut, y0, x1, y0, x1, y1 - cut, x1 - cut, y1, x0, y1, x0, y0 + cut,
        fill=PANEL, outline=LINE, width=2)
    cv.create_text(x0 + 20, y0 + 20, text=spaced(title), anchor="w",
                   fill=CYAN, font=fnt(10, True))
    cv.create_line(x0 + 16, y0 + 38, x1 - 16, y0 + 38, fill=LINE)


class HUDButton(tk.Canvas):
    """A chamfered neon button with a hover glow."""

    def __init__(self, parent, text, command, width=190, height=50,
                 size=13, color=CYAN):
        super().__init__(parent, width=width, height=height, bg=BG,
                         highlightthickness=0, cursor="hand2")
        self.command = command
        self.color = color
        c, w, h = 12, width - 2, height - 2
        self.shape = self.create_polygon(
            c + 1, 1, w, 1, w, h - c, w - c, h, 1, h, 1, c + 1,
            fill=PANEL, outline=color, width=2)
        self.label = self.create_text(width / 2, height / 2, text=text,
                                      fill=TEXT, font=fnt(size, True))
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", self._click)

    def set_text(self, text):
        self.itemconfig(self.label, text=text)

    def _enter(self, _event):
        self.itemconfig(self.shape, fill=PANEL_HOVER, outline=TEXT)

    def _leave(self, _event):
        self.itemconfig(self.shape, fill=PANEL, outline=self.color)

    def _click(self, _event):
        self.command()


def create_welcome_screen():
    global FONT

    root = tk.Tk()
    FONT = pick_font(root)
    root.title("Car Welcome Screen")
    root.geometry(f"{W}x{H}")
    root.configure(bg=BG)
    root.resizable(False, False)

    # ---------- Time Greeting ----------
    def get_greeting():
        hour = datetime.now().hour

        if 5 <= hour < 12:
            return "Good Morning"
        elif 12 <= hour < 18:
            return "Good Afternoon"
        else:
            return "Good Evening"

    # ---------- Frames ----------
    diagnostic_frame = tk.Frame(root, bg=BG)
    welcome_frame = tk.Frame(root, bg=BG)
    diagnostic_frame.pack(fill="both", expand=True)

    sensors = [
        "Engine Temperature",
        "Oil Pressure",
        "Battery Voltage",
        "Tire Pressure",
        "Brake System",
        "Coolant Level",
    ]

    # ==================================================
    #                 SENSOR DIAGNOSTICS
    # ==================================================
    dcv = tk.Canvas(diagnostic_frame, width=W, height=H, bg=BG, highlightthickness=0)
    dcv.pack()
    draw_grid(dcv)
    corners(dcv)
    scan_line = dcv.create_line(0, 0, W, 0, fill="#0c4560", width=2)

    glow_text(dcv, W / 2, 62, "VEHICLE SYSTEM CHECK", 24, CYAN, GLOW)
    dcv.create_text(W / 2, 102, text="Checking vehicle systems...", fill=DIM, font=fnt(12))

    # ---------- Progress ring ----------
    cx, cy, R = 320, 355, 140
    for i in range(72):
        a = math.radians(i * 5)
        r2 = R + (64 if i % 6 == 0 else 58)
        dcv.create_line(cx + (R + 52) * math.cos(a), cy - (R + 52) * math.sin(a),
                        cx + r2 * math.cos(a), cy - r2 * math.sin(a),
                        fill=LINE if i % 6 else CYAN)

    dcv.create_arc(*box(cx, cy, R), start=0, extent=359.9, style="arc",
                   outline="#0d2036", width=14)
    dcv.create_oval(*box(cx, cy, R - 32), outline="#0f3050")
    ring_glow = dcv.create_arc(*box(cx, cy, R), start=90, extent=-0.01, style="arc",
                               outline="#072d3d", width=28)
    ring_prog = dcv.create_arc(*box(cx, cy, R), start=90, extent=-0.01, style="arc",
                               outline=CYAN, width=14)

    spin1 = dcv.create_arc(*box(cx, cy, R + 22), start=0, extent=70, style="arc",
                           outline=CYAN, width=3)
    spin2 = dcv.create_arc(*box(cx, cy, R + 22), start=180, extent=70, style="arc",
                           outline=CYAN, width=3)
    spin3 = dcv.create_arc(*box(cx, cy, R + 36), start=0, extent=120, style="arc",
                           outline=MAGENTA, width=2, dash=(3, 6))
    spin4 = dcv.create_arc(*box(cx, cy, R + 36), start=180, extent=120, style="arc",
                           outline=MAGENTA, width=2, dash=(3, 6))

    pct_text = dcv.create_text(cx, cy - 8, text="0%", fill=TEXT, font=fnt(34, True))
    ring_label = dcv.create_text(cx, cy + 34, text=spaced("SCANNING"),
                                 fill=DIM, font=fnt(10, True))

    # ---------- Sensor panel ----------
    hud_panel(dcv, 600, 170, 1050, 540, "SYSTEM STATUS")
    sensor_dots, sensor_status = {}, {}
    for n, sensor in enumerate(sensors):
        y = 240 + n * 50
        sensor_dots[sensor] = dcv.create_oval(626, y - 5, 636, y + 5, fill=DIM, outline="")
        dcv.create_text(654, y, text=sensor, anchor="w", fill=TEXT, font=fnt(13))
        sensor_status[sensor] = dcv.create_text(
            1022, y, text="STANDBY", anchor="e", fill=DIM, font=fnt(11, True))
        dcv.create_line(620, y + 24, 1030, y + 24, fill="#0d2036")

    diagnostic_status = dcv.create_text(W / 2, 625, text="Initializing diagnostics...",
                                        fill=DIM, font=fnt(12))
    dcv.create_line(50, 655, W - 50, 655, fill=LINE)

    def set_sensor(sensor, text, color):
        dcv.itemconfig(sensor_status[sensor], text=text, fill=color)
        dcv.itemconfig(sensor_dots[sensor], fill=color)

    # ---------- Diagnostics animation ----------
    state = {"spin": 0, "shown": 0.0, "target": 0.0, "run": True}

    def diag_anim():
        if not state["run"]:
            return
        state["spin"] = (state["spin"] + 3) % 360
        s = state["spin"]
        dcv.itemconfig(spin1, start=s)
        dcv.itemconfig(spin2, start=s + 180)
        dcv.itemconfig(spin3, start=-s * 0.7)
        dcv.itemconfig(spin4, start=-s * 0.7 + 180)

        state["shown"] += (state["target"] - state["shown"]) * 0.12
        extent = -max(0.01, 359.9 * state["shown"])
        dcv.itemconfig(ring_prog, extent=extent)
        dcv.itemconfig(ring_glow, extent=extent)
        dcv.itemconfig(pct_text, text=f"{int(round(state['shown'] * 100))}%")

        y = dcv.coords(scan_line)[1] + 4
        if y > H:
            y = 0
        dcv.coords(scan_line, 0, y, W, y)

        root.after(30, diag_anim)

    # ---------- Run Sensor Checks ----------
    current_sensor = 0

    def check_sensor():
        nonlocal current_sensor

        if current_sensor < len(sensors):
            # Simulated result only. Not connected to vehicle hardware.
            set_sensor(sensors[current_sensor], "COMPLETE", GREEN)
            current_sensor += 1
            state["target"] = current_sensor / len(sensors)

            if current_sensor < len(sensors):
                nxt = sensors[current_sensor]
                set_sensor(nxt, "SCANNING...", AMBER)
                dcv.itemconfig(diagnostic_status, text=f"Scanning {nxt}...")
            root.after(600, check_sensor)
        else:
            state["shown"] = 1.0
            dcv.itemconfig(ring_prog, outline=GREEN)
            dcv.itemconfig(ring_glow, outline=GREEN_GLOW)
            dcv.itemconfig(ring_label, text=spaced("ALL CLEAR"), fill=GREEN)
            dcv.itemconfig(diagnostic_status, text="DIAGNOSTICS COMPLETE",
                           fill=GREEN, font=fnt(14, True))
            root.after(2000, show_welcome_screen)

    # ==================================================
    #          OTHER SCREENS (music, weather, fuel)
    # ==================================================
    screens = {}

    def go_back(page):
        page.pack_forget()
        welcome_frame.pack(fill="both", expand=True)

    def open_screen(name):
        global host
        welcome_frame.pack_forget()

        # Already built, so just show it again
        if name in screens:
            screens[name].pack(fill="both", expand=True)
            return

        page = tk.Frame(root, bg=BG)
        screens[name] = page

        header = tk.Frame(page, bg=BG)
        header.pack(fill="x")
        HUDButton(header, "< BACK", lambda: go_back(page),
                  width=120, height=38, size=11).pack(side="left", padx=10, pady=8)
        tk.Label(header, text=spaced(name.upper()), font=fnt(14, True),
                 fg=CYAN, bg=BG).pack(side="left", padx=14)
        tk.Frame(page, bg=CYAN, height=2).pack(fill="x")
        page.pack(fill="both", expand=True)

        host = page
        tk.Tk = EmbeddedWindow  # only while the module builds its screen
        try:
            if name == "Music":
                import Music
            elif name == "Weather":
                import Weather
                Weather.WeatherApp()
            elif name == "Fuel":
                import Fuel
                Fuel.main()
        finally:
            tk.Tk = RealTk

    # ==================================================
    #                    WELCOME SCREEN
    # ==================================================
    def show_welcome_screen():
        state["run"] = False
        diagnostic_frame.pack_forget()
        welcome_frame.pack(fill="both", expand=True)

        cv = tk.Canvas(welcome_frame, width=W, height=H, bg=BG, highlightthickness=0)
        cv.pack()
        draw_grid(cv)
        corners(cv)

        # ---------- Top bar ----------
        cv.create_line(50, 62, W - 50, 62, fill=LINE)
        led = cv.create_oval(52, 36, 62, 46, fill=GREEN, outline="")
        cv.create_text(74, 41, text="SYSTEM ONLINE", anchor="w", fill=GREEN, font=fnt(10, True))
        cv.create_text(W / 2, 41, text=spaced("VEHICLE INTERFACE"), fill=DIM, font=fnt(10))
        datetime_text = cv.create_text(W - 52, 41, text="", anchor="e",
                                       fill=CYAN, font=fnt(12, True))

        def update_datetime():
            cv.itemconfig(datetime_text,
                          text=datetime.now().strftime("%A, %B %d  •  %I:%M:%S %p"))
            root.after(1000, update_datetime)

        update_datetime()

        # ---------- Center rings ----------
        rx, ry = W / 2, 300
        cv.create_oval(*box(rx, ry, 155), outline="#0f3050", width=2)
        ring_a = [cv.create_arc(*box(rx, ry, 195), start=b, extent=80, style="arc",
                                outline=CYAN, width=3) for b in (0, 120, 240)]
        ring_b = cv.create_arc(*box(rx, ry, 175), start=0, extent=300, style="arc",
                               outline=MAGENTA, width=2, dash=(3, 7))
        pulse = cv.create_oval(*box(rx, ry, 155), outline=CYAN, width=1)

        cv.create_text(rx, 232, text=spaced("WELCOME ABOARD"), fill=DIM, font=fnt(11, True))
        welcome_ids = glow_text(cv, rx, 300, "", 22, TEXT, GLOW, justify="center")

        # ---------- Message under the rings ----------
        default_msg = "Please Buckle Your Seatbelt\nIt Is Not Safe To Drive Without It"
        sub_text = cv.create_text(rx, 535, text=default_msg, fill=DIM,
                                  font=fnt(13), justify="center")

        # ---------- Seatbelt panel ----------
        hud_panel(cv, 50, 170, 320, 430, "SEATBELT")
        seatbelt_ids = glow_text(cv, 185, 262, "OFF", 32, RED, RED_GLOW)
        cv.create_text(185, 310, text=spaced("DRIVER SEAT"), fill=DIM, font=fnt(9))
        seatbelt_status = tk.BooleanVar(value=False)

        def toggle_seatbelt():
            buckled = not seatbelt_status.get()
            seatbelt_status.set(buckled)

            if buckled:
                set_glow_text(cv, seatbelt_ids, "ON")
                recolor_glow(cv, seatbelt_ids, GREEN, GREEN_GLOW)
                seatbelt_btn.set_text("UNBUCKLE SEATBELT")
                cv.itemconfig(sub_text, text="Seatbelt confirmed\nHave a safe journey",
                              fill=GREEN)
            else:
                set_glow_text(cv, seatbelt_ids, "OFF")
                recolor_glow(cv, seatbelt_ids, RED, RED_GLOW)
                seatbelt_btn.set_text("BUCKLE SEATBELT")
                cv.itemconfig(sub_text, text=default_msg, fill=DIM)

        seatbelt_btn = HUDButton(cv, "BUCKLE SEATBELT", toggle_seatbelt,
                                 width=230, height=44, size=11)
        cv.create_window(185, 375, window=seatbelt_btn)

        # ---------- Systems panel ----------
        hud_panel(cv, 780, 170, 1050, 430, "SYSTEMS")
        for n, sensor in enumerate(sensors):
            y = 232 + n * 33
            cv.create_oval(804, y - 4, 812, y + 4, fill=GREEN, outline="")
            cv.create_text(824, y, text=sensor, anchor="w", fill=TEXT, font=fnt(10))
            cv.create_text(1028, y, text="OK", anchor="e", fill=GREEN, font=fnt(10, True))

        # ---------- Music / Weather / Fuel Buttons ----------
        for k, name in enumerate(("Music", "Weather", "Fuel")):
            btn = HUDButton(cv, name.upper(), lambda n=name: open_screen(n),
                            width=190, height=52, size=14)
            cv.create_window(rx + (k - 1) * 230, 625, window=btn)
        cv.create_line(50, 685, W - 50, 685, fill=LINE)

        # ---------- Ring animation ----------
        anim = {"angle": 0.0, "phase": 0.0, "tick": 0}

        def welcome_anim():
            if welcome_frame.winfo_ismapped():
                anim["angle"] = (anim["angle"] + 1.6) % 360
                anim["phase"] = (anim["phase"] + 0.012) % 1
                anim["tick"] += 1

                for item, base in zip(ring_a, (0, 120, 240)):
                    cv.itemconfig(item, start=(base - anim["angle"]) % 360)
                cv.itemconfig(ring_b, start=(anim["angle"] * 0.6) % 360)

                p = anim["phase"]
                cv.coords(pulse, *box(rx, ry, 155 + 50 * p))
                cv.itemconfig(pulse, outline=lerp_color(CYAN, BG, p))

                cv.itemconfig(led, fill=GREEN if (anim["tick"] // 15) % 2 == 0 else GREEN_GLOW)
            root.after(33, welcome_anim)

        welcome_anim()

        # ---------- Typing Animation ----------
        def type_text(ids, full_text, index=0, delay=60):
            if index <= len(full_text):
                set_glow_text(cv, ids, full_text[:index])
                root.after(delay, type_text, ids, full_text, index + 1, delay)

        type_text(welcome_ids, f"{get_greeting()},\nDriver!", delay=70)

    # ---------- Start Diagnostics ----------
    set_sensor(sensors[0], "SCANNING...", AMBER)
    dcv.itemconfig(diagnostic_status, text=f"Scanning {sensors[0]}...")
    diag_anim()
    root.after(1000, check_sensor)
    root.mainloop()

    # Stop the music when the window is closed
    for key in ("Music", "music"):
        module = sys.modules.get(key)
        if module is not None and hasattr(module, "stop_sound"):
            module.stop_sound()


if __name__ == "__main__":
    create_welcome_screen()