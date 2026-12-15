
"""
Car Music Screen
----------------
Radio + Instrumental Playlists
Uses only built-in Python modules.

Run: python car_music_screen.py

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
import wave

try:
    import winsound
except ImportError:
    winsound = None


# ---------------- COLORS ----------------

BG = "#172b37"
FG = "#eef3f2"
AMBER = "#ffb547"
BLUE = "#45b9ed"
PANEL = "#203a48"
GREEN = "#58c99a"
GREY = "#a9bcc5"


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


# ---------------- MAIN WINDOW ----------------

root = tk.Tk()

root.title("Car Music System")
root.geometry("1100x660")
root.resizable(False, False)

root.configure(
    bg=BG,
    padx=20,
    pady=20
)


# ---------------- UI HELPERS ----------------

def button(parent, text, command, color=BLUE):

    b = tk.Button(
        parent,
        text=text,
        command=command,
        bg=PANEL,
        fg=FG,
        activebackground="#34576a",
        activeforeground=color,
        font=("Helvetica", 13, "bold"),
        relief="flat",
        padx=12,
        pady=9,
        cursor="hand2"
    )

    b.pack(
        side="left",
        expand=True,
        fill="x",
        padx=4
    )

    return b


def label(parent, size, color=FG):

    l = tk.Label(
        parent,
        bg=BG,
        fg=color,
        font=("Helvetica", size, "bold")
    )

    l.pack(pady=4)

    return l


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

def tune(value):

    global freq

    freq = round(
        min(108.0, max(87.5, float(value))),
        1
    )

    freq_label.config(
        text=f"{freq:.1f} FM"
    )

    station_label.config(
        text=STATIONS.get(
            freq,
            "No station - keep turning"
        )
    )

    a = math.radians(
        (freq - 97.75) * 36 - 90
    )

    dial.coords(
        pointer,
        130,
        130,
        130 + 90 * math.cos(a),
        130 + 90 * math.sin(a)
    )

    refresh()


def drag(event):

    turn = (
        math.degrees(
            math.atan2(
                event.y - 130,
                event.x - 130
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

    playlist_title.config(
        text=playlist_name.upper()
    )

    track_list.delete(0, tk.END)

    for name, seed in songs:
        track_list.insert(tk.END, name)

    if songs:

        track_list.selection_set(track)

        name = songs[track][0]

        song_label.config(text=name)

        if playing:
            status_label.config(
                text="NOW PLAYING  •  INSTRUMENTAL"
            )
        else:
            status_label.config(
                text="READY TO PLAY"
            )

        duration = current_duration()

        time_label.config(
            text=f"{int(seconds // 60):02}:{int(seconds % 60):02}"
            f" / {int(duration // 60):02}:{int(duration % 60):02}"
        )

    play_btn.config(
        text="Pause" if playing else "Play"
    )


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

    radio.pack_forget()
    instrumental.pack_forget()

    screen.pack(
        before=volume,
        fill="both",
        expand=True
    )

    if screen is radio:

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
# TOP NAVIGATION
# =====================================================

tabs = tk.Frame(root, bg=BG)
tabs.pack(fill="x", pady=(0, 15))

button(
    tabs,
    "RADIO",
    lambda: show(radio),
    AMBER
)

button(
    tabs,
    "INSTRUMENTAL MUSIC",
    lambda: show(instrumental),
    BLUE
)


# =====================================================
# RADIO SCREEN
# =====================================================

radio = tk.Frame(root, bg=BG)

left = tk.Frame(radio, bg=BG)
left.pack(
    side="left",
    expand=True,
    fill="both",
    padx=20
)

freq_label = tk.Label(
    left,
    bg=AMBER,
    fg="#20160a",
    font=("Helvetica", 72, "bold"),
    pady=10
)

freq_label.pack(fill="x", pady=(20, 8))

station_label = label(left, 20)

presets = tk.Frame(left, bg=BG)
presets.pack(fill="x", pady=10)

for f in sorted(STATIONS):

    button(
        presets,
        f"{f:.1f}",
        lambda f=f: tune(f),
        AMBER
    )


right = tk.Frame(radio, bg=BG)
right.pack(side="right", padx=20)

dial = tk.Canvas(
    right,
    width=260,
    height=260,
    bg=BG,
    highlightthickness=0,
    cursor="hand2"
)

dial.pack(pady=(10, 6))

dial.create_oval(
    20, 20, 240, 240,
    fill="#2b4250",
    outline="#8fa3ad",
    width=8
)

pointer = dial.create_line(
    130, 130, 130, 40,
    fill=AMBER,
    width=8
)

dial.bind("<Button-1>", drag)
dial.bind("<B1-Motion>", drag)

seek_row = tk.Frame(right, bg=BG)
seek_row.pack(fill="x")

button(
    seek_row,
    "Seek Down",
    lambda: seek(-1)
)

button(
    seek_row,
    "Seek Up",
    lambda: seek(1)
)


# =====================================================
# INSTRUMENTAL MUSIC SCREEN
# =====================================================

instrumental = tk.Frame(root, bg=BG)

# LEFT SIDE - PLAYLIST CATEGORIES

categories = tk.Frame(
    instrumental,
    bg=BG,
    width=300
)

categories.pack(
    side="left",
    fill="y",
    padx=(10, 20)
)

categories.pack_propagate(False)

tk.Label(
    categories,
    text="MUSIC LIBRARY",
    font=("Helvetica", 19, "bold"),
    fg=BLUE,
    bg=BG
).pack(pady=(15, 20))

tk.Label(
    categories,
    text="INSTRUMENTAL PLAYLISTS",
    font=("Helvetica", 10, "bold"),
    fg=GREY,
    bg=BG
).pack(pady=8)


def category_button(name, description):

    frame = tk.Frame(
        categories,
        bg=PANEL,
        padx=10,
        pady=8
    )

    frame.pack(
        fill="x",
        pady=6
    )

    tk.Button(
        frame,
        text=name,
        command=lambda: select_playlist(name),
        font=("Helvetica", 13, "bold"),
        fg=BLUE,
        bg=PANEL,
        activebackground="#34576a",
        activeforeground=FG,
        relief="flat",
        anchor="w"
    ).pack(fill="x")

    tk.Label(
        frame,
        text=description,
        font=("Helvetica", 9),
        fg=GREY,
        bg=PANEL,
        anchor="w"
    ).pack(fill="x")


category_button(
    "Relaxing Piano",
    "Calm and peaceful melodies"
)

category_button(
    "Cinematic",
    "Orchestral-style driving music"
)

category_button(
    "Electronic",
    "Synthwave and electronic sounds"
)

category_button(
    "Focus",
    "Soft background instrumentals"
)


# RIGHT SIDE - SONG PLAYER

music_right = tk.Frame(
    instrumental,
    bg=PANEL
)

music_right.pack(
    side="right",
    expand=True,
    fill="both",
    padx=10
)

playlist_title = tk.Label(
    music_right,
    text="RELAXING PIANO",
    font=("Helvetica", 20, "bold"),
    fg=BLUE,
    bg=PANEL
)

playlist_title.pack(pady=(20, 10))

song_label = tk.Label(
    music_right,
    text="Morning Light",
    font=("Helvetica", 18, "bold"),
    fg=FG,
    bg=PANEL
)

song_label.pack(pady=8)

status_label = tk.Label(
    music_right,
    text="READY TO PLAY",
    font=("Helvetica", 10, "bold"),
    fg=GREEN,
    bg=PANEL
)

status_label.pack(pady=5)


track_list = tk.Listbox(
    music_right,
    bg="#101f28",
    fg=FG,
    selectbackground="#285c77",
    selectforeground=FG,
    font=("Helvetica", 12),
    borderwidth=0,
    highlightthickness=0,
    activestyle="none"
)

track_list.pack(
    fill="both",
    expand=True,
    padx=20,
    pady=15
)

track_list.bind(
    "<<ListboxSelect>>",
    select_track
)


time_label = tk.Label(
    music_right,
    text="00:00 / 00:00",
    font=("Helvetica", 11),
    fg=GREY,
    bg=PANEL
)

time_label.pack(pady=5)


# PLAYBACK CONTROLS

controls = tk.Frame(
    music_right,
    bg=PANEL
)

controls.pack(
    fill="x",
    padx=20,
    pady=15
)

button(
    controls,
    "Previous",
    lambda: skip(-1)
)

play_btn = button(
    controls,
    "Play",
    toggle_play,
    BLUE
)

button(
    controls,
    "Next",
    lambda: skip(1)
)


# ---------------- VOLUME ----------------

volume = tk.Scale(
    root,
    from_=0,
    to=100,
    orient="horizontal",
    label="VOLUME",
    length=900,
    font=("Helvetica", 12),
    bg=BG,
    fg=FG,
    highlightthickness=0,
    troughcolor="#2b4250",
    activebackground=BLUE,
    command=set_volume
)

volume.set(40)

volume.pack(
    fill="x",
    pady=(12, 0)
)


# ---------------- START APP ----------------

tune(freq)

draw_instrumental()

show(radio)

tick()
watch_player()


def close_app():

    stop_sound()

    root.destroy()


root.protocol(
    "WM_DELETE_WINDOW",
    close_app
)

root.mainloop()