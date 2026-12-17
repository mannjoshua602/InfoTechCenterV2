"""
Car Music Screen
----------------
Radio + Instrumental Playlists
Uses only built-in Python modules.
Styled to match the car welcome screen (neon HUD look).

Run: python Music.py

Audio:
Windows: winsound
Mac: afplay
Linux: paplay or aplay
"""

import io
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import font as tkfont
import wave

try:
    import winsound
except ImportError:
    winsound = None


# ---------------- COLORS ----------------

BG = "#050a14"
PANEL = "#08121f"
PANEL_HOVER = "#0f3556"
CYAN = "#00e5ff"
GLOW = "#064a5c"
AMBER = "#ffb300"
AMBER_GLOW = "#4a3000"
MAGENTA = "#ff2bd6"
GREEN = "#00ff9c"
TEXT = "#d8f6ff"
DIM = "#5b7088"
LINE = "#12486b"
TRACK = "#0d2036"

W, H = 1100, 640
FONT = "Courier"  # replaced with the best available font once Tk is running


# ---------------- RADIO STATIONS ----------------

STATIONS = {
    89.3: "Lakeside Public Radio",
    91.3: "Campus Indie",
    94.7: "The Highway Rock",
    99.1: "Sunny Pop",
    103.5: "Night Drive Jazz",
    106.9: "Country Roads"
}


# ---------------- INSTRUMENTAL PLAYLISTS ----------------

PLAYLISTS = {
    "Relaxing Piano": [
        ("Morning Light", 101),
        ("Quiet Moments", 102),
        ("Peaceful Journey", 103),
        ("Soft Horizons", 104)
    ],

    "Cinematic": [
        ("Epic Journey", 201),
        ("The Adventure", 202),
        ("Beyond the Mountains", 203),
        ("Final Destination", 204)
    ],

    "Electronic": [
        ("Neon Highway", 301),
        ("Midnight Drive", 302),
        ("Electric Dreams", 303),
        ("Future Nights", 304)
    ],

    "Focus": [
        ("Deep Focus", 401),
        ("Clear Mind", 402),
        ("Quiet Reflection", 403),
        ("Steady Motion", 404)
    ]
}

CATEGORIES = [
    ("Relaxing Piano", "Calm and peaceful melodies"),
    ("Cinematic", "Orchestral-style driving music"),
    ("Electronic", "Synthwave and electronic sounds"),
    ("Focus", "Soft background instrumentals"),
]


# ---------------- SOUND ENGINE ----------------

RATE = 22050

SCALE = [0, 2, 4, 7, 9, 12, 14, 16]
BASS = [0, -3, 5, 7]

base_cache = {}


def make_tune(seed):
    rng = random.Random(seed)

    step = rng.uniform(0.25, 0.38)
    root = rng.uniform(220, 330)

    n = int(RATE * step)
    samples = []

    for i in range(128):

        hz = root * 2 ** (rng.choice(SCALE) / 12)

        bass = root / 2 * 2 ** (
            BASS[(i // 32) % len(BASS)] / 12
        )

        for k in range(n):

            t = k / RATE

            fade = min(1.0, t * 100) * (1 - k / n)

            sound = (
                math.sin(2 * math.pi * hz * t)
                + 0.6 * math.sin(2 * math.pi * bass * t)
            )

            samples.append(sound * fade * 0.4)

    return samples


def base_samples(key):

    if key not in base_cache:

        if key == "static":
            base_cache[key] = [
                random.uniform(-0.15, 0.15)
                for _ in range(RATE * 2)
            ]

        else:
            base_cache[key] = make_tune(key)

    return base_cache[key]


def wav_bytes(key, level):

    samples = base_samples(key)

    data = struct.pack(
        "<%dh" % len(samples),
        *[
            int(max(-1, min(1, s * level)) * 32767)
            for s in samples
        ]
    )

    buf = io.BytesIO()

    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data)

    return buf.getvalue()


proc = None

tmp_path = os.path.join(
    tempfile.gettempdir(),
    "car_music_clip.wav"
)

PLAYER = (
    shutil.which("afplay")
    or shutil.which("paplay")
    or shutil.which("aplay")
)


def stop_sound():

    global proc

    if winsound:
        winsound.PlaySound(
            None,
            winsound.SND_PURGE
        )

    if proc and proc.poll() is None:
        proc.terminate()

    proc = None


def start_sound(key, level):

    global proc

    stop_sound()

    if key is None:
        return

    if not (winsound or PLAYER):
        return

    data = wav_bytes(key, level)

    with open(tmp_path, "wb") as f:
        f.write(data)

    if winsound:

        winsound.PlaySound(
            tmp_path,
            winsound.SND_FILENAME
            | winsound.SND_ASYNC
            | winsound.SND_LOOP
        )

    else:

        proc = subprocess.Popen(
            [PLAYER, tmp_path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )


# ---------------- APP STATE ----------------

freq = 99.1

track = 0
playing = False
mode = "radio"

level = 0.4
seconds = 0

current_key = "unset"

playlist_name = "Relaxing Piano"

vol_job = None


# ---------------- STYLE HELPERS ----------------

def pick_font(widget):
    available = set(tkfont.families(widget))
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
    t = max(0.0, min(1.0, t))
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


def hud_panel(cv, x0, y0, x1, y1, title, cut=16):
    """Chamfered glass-style panel with a title strip."""
    cv.create_polygon(
        x0 + cut, y0, x1, y0, x1, y1 - cut, x1 - cut, y1, x0, y1, x0, y0 + cut,
        fill=PANEL, outline=LINE, width=2)
    cv.create_text(x0 + 20, y0 + 20, text=spaced(title), anchor="w",
                   fill=CYAN, font=fnt(10, True))
    cv.create_line(x0 + 16, y0 + 38, x1 - 16, y0 + 38, fill=LINE)


class HUDButton(tk.Canvas):
    """A chamfered neon button with a hover glow and an optional 'selected' look."""

    def __init__(self, parent, text, command, width=190, height=50,
                 size=13, color=CYAN):
        super().__init__(parent, width=width, height=height, bg=PANEL,
                         highlightthickness=0, cursor="hand2")
        self.command = command
        self.color = color
        self.active = False
        self.hover = False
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

    def set_active(self, active):
        self.active = active
        self._apply()

    def _apply(self):
        lit = self.hover or self.active
        self.itemconfig(self.shape, fill=PANEL_HOVER if lit else PANEL,
                        outline=TEXT if self.hover else self.color)
        self.itemconfig(self.label, fill=self.color if self.active else TEXT)

    def _enter(self, _event):
        self.hover = True
        self._apply()

    def _leave(self, _event):
        self.hover = False
        self._apply()

    def _click(self, _event):
        self.command()


# ---------------- MAIN WINDOW ----------------

root = tk.Tk()
FONT = pick_font(root)

root.title("Car Music System")
root.geometry("1100x660")
root.resizable(False, False)
root.configure(bg=BG)

cv = tk.Canvas(root, width=W, height=H, bg=BG, highlightthickness=0)
cv.pack(fill="both", expand=True)


def tag_new(tag, before):
    """Give every canvas item created since `before` a tag (used to show/hide screens)."""
    for item in set(cv.find_all()) - before:
        cv.addtag_withtag(tag, item)


# ---------------- MUSIC FUNCTIONS ----------------

def current_duration():

    if mode == "instrumental":

        song = PLAYLISTS[playlist_name][track]

        return len(base_samples(song[1])) / RATE

    return 0


def desired_key():

    if mode == "radio":

        if freq in STATIONS:
            return int(round(freq * 10))

        return "static"

    if mode == "instrumental" and playing:

        return PLAYLISTS[playlist_name][track][1]

    return None


def refresh(force=False):

    global current_key

    key = desired_key()

    if key != current_key or force:

        current_key = key

        start_sound(key, level)


# ---------------- RADIO FUNCTIONS ----------------

DX, DY = 865, 300  # center of the tuning dial


def scale_x(f):
    """Position of a frequency on the tuning strip."""
    return 90 + (f - 87.5) / (108.0 - 87.5) * 510


def tune(value):

    global freq

    freq = round(
        min(108.0, max(87.5, float(value))),
        1
    )

    known = freq in STATIONS

    set_glow_text(cv, freq_ids, f"{freq:.1f} FM")

    cv.itemconfig(
        station_text,
        text=STATIONS.get(freq, "No station - keep turning"),
        fill=CYAN if known else AMBER
    )

    cv.itemconfig(
        signal_text,
        text=spaced("SIGNAL LOCKED") if known else spaced("SEARCHING"),
        fill=GREEN if known else DIM
    )

    a = math.radians(
        (freq - 97.75) * 36 - 90
    )

    cv.coords(
        pointer,
        DX,
        DY,
        DX + 85 * math.cos(a),
        DY + 85 * math.sin(a)
    )

    x = scale_x(freq)
    cv.coords(needle, x, 350, x, 400)

    refresh()


def drag(event):

    turn = (
        math.degrees(
            math.atan2(
                event.y - DY,
                event.x - DX
            )
        ) + 90
    ) % 360

    if turn > 180:
        turn -= 360

    target = 97.75 + turn / 36

    target += 10 * round(
        (freq - target) / 10
    )

    tune(target)


def seek(direction):

    ordered = sorted(
        STATIONS,
        reverse=direction < 0
    )

    tune(
        next(
            (
                s for s in ordered
                if (s - freq) * direction > 0
            ),
            ordered[0]
        )
    )


# ---------------- INSTRUMENTAL FUNCTIONS ----------------

def draw_instrumental():

    songs = PLAYLISTS[playlist_name]

    set_glow_text(cv, playlist_ids, playlist_name.upper())

    for name, button_ in category_buttons.items():
        button_.set_active(name == playlist_name)

    track_list.delete(0, tk.END)

    for name, seed in songs:
        track_list.insert(tk.END, name)

    if songs:

        track_list.selection_set(track)

        name = songs[track][0]

        set_glow_text(cv, song_ids, name)

        if playing:
            cv.itemconfig(
                status_text,
                text="NOW PLAYING  •  INSTRUMENTAL",
                fill=GREEN
            )
        else:
            cv.itemconfig(
                status_text,
                text="READY TO PLAY",
                fill=DIM
            )

        duration = current_duration()

        cv.itemconfig(
            time_text,
            text=f"{int(seconds // 60):02}:{int(seconds % 60):02}"
            f" / {int(duration // 60):02}:{int(duration % 60):02}"
        )

    play_btn.set_text("PAUSE" if playing else "PLAY")


def select_playlist(name):

    global playlist_name, track, seconds, playing

    playlist_name = name
    track = 0
    seconds = 0
    playing = False

    draw_instrumental()
    refresh()


def select_track(event=None):

    global track, seconds, playing

    selection = track_list.curselection()

    if selection:

        track = selection[0]
        seconds = 0
        playing = True

        draw_instrumental()
        refresh()


def toggle_play():

    global playing

    playing = not playing

    draw_instrumental()
    refresh()


def skip(step):

    global track, seconds, playing

    songs = PLAYLISTS[playlist_name]

    track = (track + step) % len(songs)

    seconds = 0
    playing = True

    draw_instrumental()
    refresh()


# ---------------- SCREEN NAVIGATION ----------------

def show(screen):

    global mode, playing

    is_radio = screen == "radio"

    cv.itemconfig("radio", state="normal" if is_radio else "hidden")
    cv.itemconfig("inst", state="hidden" if is_radio else "normal")

    tab_radio.set_active(is_radio)
    tab_inst.set_active(not is_radio)

    if is_radio:

        mode = "radio"
        playing = False

        refresh()

    else:

        mode = "instrumental"

        draw_instrumental()
        refresh()


# ---------------- TIMER ----------------

def tick():

    global seconds

    if mode == "instrumental" and playing:

        seconds += 1

        if seconds >= current_duration():

            skip(1)

        else:

            draw_instrumental()

    root.after(1000, tick)


def watch_player():

    if (
        proc is not None
        and proc.poll() is not None
        and current_key is not None
    ):
        refresh(force=True)

    root.after(300, watch_player)


# ---------------- VOLUME ----------------

def set_volume(value):

    global level, vol_job

    level = (float(value) / 100) ** 2

    if vol_job:
        root.after_cancel(vol_job)

    vol_job = root.after(
        150,
        lambda: refresh(force=True)
    )


# =====================================================
# BACKGROUND + TOP NAVIGATION
# =====================================================

draw_grid(cv)
corners(cv)

cv.create_text(54, 55, text=spaced("CAR AUDIO"), anchor="w", fill=DIM, font=fnt(10, True))

tab_radio = HUDButton(cv, "RADIO", lambda: show("radio"),
                      width=220, height=46, size=13, color=AMBER)
cv.create_window(420, 55, window=tab_radio)

tab_inst = HUDButton(cv, "INSTRUMENTAL MUSIC", lambda: show("instrumental"),
                     width=300, height=46, size=13, color=CYAN)
cv.create_window(700, 55, window=tab_inst)


# =====================================================
# RADIO SCREEN
# =====================================================

_before = set(cv.find_all())

# ---------- Frequency display + tuning strip ----------
hud_panel(cv, 50, 110, 640, 570, "FM RADIO")

freq_ids = glow_text(cv, 345, 220, "", 64, AMBER, AMBER_GLOW)
station_text = cv.create_text(345, 292, text="", fill=CYAN, font=fnt(18, True))
signal_text = cv.create_text(345, 326, text="", fill=DIM, font=fnt(10, True))

cv.create_line(90, 392, 600, 392, fill=LINE, width=2)

for mhz in range(88, 109):
    x = scale_x(mhz)
    major = mhz % 4 == 0
    cv.create_line(x, 392, x, 392 - (16 if major else 8), fill=CYAN if major else LINE)
    if major:
        cv.create_text(x, 412, text=str(mhz), fill=DIM, font=fnt(9))

for f in STATIONS:
    x = scale_x(f)
    cv.create_polygon(x - 5, 358, x + 5, 358, x, 370, fill=AMBER, outline="")

needle = cv.create_line(0, 350, 0, 400, fill=MAGENTA, width=3)

# ---------- Presets ----------
cv.create_text(74, 452, text=spaced("PRESETS"), anchor="w", fill=DIM, font=fnt(9, True))

for k, f in enumerate(sorted(STATIONS)):
    preset = HUDButton(cv, f"{f:.1f}", lambda f=f: tune(f),
                       width=82, height=42, size=12, color=AMBER)
    cv.create_window(115 + k * 92, 500, window=preset)

# ---------- Tuning dial ----------
hud_panel(cv, 680, 110, 1050, 570, "TUNER")

cv.create_oval(*box(DX, DY, 118), outline="#0f3050", width=2)

for i in range(36):
    a = math.radians(i * 10)
    cv.create_line(DX + 108 * math.cos(a), DY + 108 * math.sin(a),
                   DX + 116 * math.cos(a), DY + 116 * math.sin(a),
                   fill=CYAN if i % 3 == 0 else LINE)

dial_arcs = [
    cv.create_arc(*box(DX, DY, 130), start=b, extent=60, style="arc",
                  outline=AMBER, width=3)
    for b in (0, 180)
]
dial_arc2 = cv.create_arc(*box(DX, DY, 130), start=90, extent=100, style="arc",
                          outline=MAGENTA, width=2, dash=(3, 6))

cv.create_oval(*box(DX, DY, 100), fill="#0b1b2c", outline=CYAN, width=3, tags="dial")
pointer = cv.create_line(DX, DY, DX, DY - 85, fill=AMBER, width=6,
                         capstyle="round", tags="dial")
cv.create_oval(*box(DX, DY, 10), fill=AMBER, outline="", tags="dial")

cv.tag_bind("dial", "<Button-1>", drag)
cv.tag_bind("dial", "<B1-Motion>", drag)

cv.create_text(DX, 452, text=spaced("DRAG TO TUNE"), fill=DIM, font=fnt(9))

seek_down = HUDButton(cv, "SEEK DOWN", lambda: seek(-1),
                      width=160, height=44, size=11)
cv.create_window(775, 515, window=seek_down)

seek_up = HUDButton(cv, "SEEK UP", lambda: seek(1),
                    width=160, height=44, size=11)
cv.create_window(955, 515, window=seek_up)

tag_new("radio", _before)


# =====================================================
# INSTRUMENTAL MUSIC SCREEN
# =====================================================

_before = set(cv.find_all())

# ---------- Left side: playlist categories ----------
hud_panel(cv, 50, 110, 350, 570, "MUSIC LIBRARY")
cv.create_text(200, 168, text=spaced("PLAYLISTS"), fill=DIM, font=fnt(9, True))

category_buttons = {}

for k, (name, description) in enumerate(CATEGORIES):

    y = 220 + k * 92

    cat_btn = HUDButton(cv, name.upper(), lambda n=name: select_playlist(n),
                        width=250, height=44, size=12)
    cv.create_window(200, y, window=cat_btn)
    cv.create_text(200, y + 33, text=description, fill=DIM, font=fnt(9))

    category_buttons[name] = cat_btn

# ---------- Right side: song player ----------
hud_panel(cv, 390, 110, 1050, 570, "PLAYER")

playlist_ids = glow_text(cv, 720, 180, "RELAXING PIANO", 16, CYAN, GLOW)
song_ids = glow_text(cv, 720, 218, "Morning Light", 22, TEXT, GLOW)
status_text = cv.create_text(720, 250, text="READY TO PLAY", fill=DIM, font=fnt(10, True))

# Equalizer bars (animated while a song is playing)
EQ_N = 28
EQ_BASE = 328
eq = []

for i in range(EQ_N):
    x0 = 430 + i * 21
    bar = cv.create_rectangle(x0, EQ_BASE - 2, x0 + 14, EQ_BASE,
                              fill=lerp_color(CYAN, MAGENTA, i / (EQ_N - 1)), outline="")
    eq.append([bar, 0.04])

track_list = tk.Listbox(
    cv,
    bg="#06101c",
    fg=TEXT,
    selectbackground=PANEL_HOVER,
    selectforeground=CYAN,
    font=fnt(12),
    borderwidth=0,
    highlightthickness=1,
    highlightbackground=LINE,
    highlightcolor=CYAN,
    activestyle="none"
)
cv.create_window(720, 402, window=track_list, width=600, height=100)

track_list.bind(
    "<<ListboxSelect>>",
    select_track
)

time_text = cv.create_text(720, 478, text="00:00 / 00:00", fill=DIM, font=fnt(11))

# Playback controls
prev_btn = HUDButton(cv, "PREVIOUS", lambda: skip(-1), width=150, height=46, size=12)
cv.create_window(560, 527, window=prev_btn)

play_btn = HUDButton(cv, "PLAY", toggle_play, width=170, height=50, size=14)
cv.create_window(720, 527, window=play_btn)

next_btn = HUDButton(cv, "NEXT", lambda: skip(1), width=150, height=46, size=12)
cv.create_window(880, 527, window=next_btn)

tag_new("inst", _before)


# =====================================================
# VOLUME (always visible)
# =====================================================

VOL_X0, VOL_X1, VOL_Y = 170, 930, 598

cv.create_text(54, VOL_Y, text=spaced("VOLUME"), anchor="w", fill=CYAN, font=fnt(10, True))

cv.create_rectangle(VOL_X0 - 10, VOL_Y - 13, VOL_X1 + 10, VOL_Y + 13,
                    fill=PANEL, outline=LINE, width=2, tags="vol")
cv.create_rectangle(VOL_X0, VOL_Y - 4, VOL_X1, VOL_Y + 4,
                    fill=TRACK, outline="", tags="vol")
vol_fill = cv.create_rectangle(VOL_X0, VOL_Y - 4, VOL_X0, VOL_Y + 4,
                               fill=CYAN, outline="", tags="vol")
vol_knob = cv.create_rectangle(0, VOL_Y - 11, 0, VOL_Y + 11,
                               fill=TEXT, outline=CYAN, tags="vol")
vol_text = cv.create_text(1040, VOL_Y, text="", anchor="e", fill=TEXT, font=fnt(12, True))


def draw_volume(pct):

    x = VOL_X0 + (VOL_X1 - VOL_X0) * pct / 100

    cv.coords(vol_fill, VOL_X0, VOL_Y - 4, x, VOL_Y + 4)
    cv.coords(vol_knob, x - 6, VOL_Y - 11, x + 6, VOL_Y + 11)
    cv.itemconfig(vol_text, text=f"{int(round(pct))}%")


def volume_drag(event):

    pct = max(0, min(100, (event.x - VOL_X0) / (VOL_X1 - VOL_X0) * 100))

    draw_volume(pct)
    set_volume(pct)


cv.tag_bind("vol", "<Button-1>", volume_drag)
cv.tag_bind("vol", "<B1-Motion>", volume_drag)


# =====================================================
# ANIMATION
# =====================================================

anim = {"angle": 0.0, "t": 0}


def animate():

    if root.winfo_ismapped():

        anim["angle"] = (anim["angle"] + 1.6) % 360
        a = anim["angle"]

        if mode == "radio":

            for item, base in zip(dial_arcs, (0, 180)):
                cv.itemconfig(item, start=(base - a) % 360)

            cv.itemconfig(dial_arc2, start=(a * 0.6) % 360)

        else:

            anim["t"] += 1
            t = anim["t"]

            for i, bar in enumerate(eq):

                if playing:
                    target = 0.15 + 0.85 * abs(math.sin(t * 0.09 + i * 0.5)) \
                        * (0.55 + 0.45 * random.random())
                else:
                    target = 0.04

                bar[1] += (target - bar[1]) * 0.3

                x0 = 430 + i * 21
                cv.coords(bar[0], x0, EQ_BASE - (55 * bar[1] + 2), x0 + 14, EQ_BASE)

    root.after(33, animate)


# ---------------- START APP ----------------

draw_volume(40)
set_volume(40)

tune(freq)

draw_instrumental()

show("radio")

tick()
watch_player()
animate()


def close_app():

    stop_sound()

    root.destroy()


root.protocol(
    "WM_DELETE_WINDOW",
    close_app
)

root.mainloop()