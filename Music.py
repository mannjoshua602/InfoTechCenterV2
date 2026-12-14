"""Car music screen (demo).

Install once: pip install numpy sounddevice
Run: python car_music_screen.py
"""
import math
import tkinter as tk

import numpy as np
import sounddevice as sd

STATIONS = {89.3: "Lakeside Public Radio", 91.3: "Campus Indie", 94.7: "The Highway Rock",
            99.1: "Sunny Pop", 103.5: "Night Drive Jazz", 106.9: "Country Roads"}
TRACKS = ["Open Road - The Mile Markers", "Porch Light - June Harbor", "Blue Hour - Low Tide Club"]
BG, FG, AMBER, GREEN = "#172b37", "#eef3f2", "#ffb547", "#1ed760"

root = tk.Tk()
root.title("Car Music Screen")
root.geometry("1100x660")
root.resizable(False, False)
root.configure(bg=BG, padx=20, pady=20)
freq, track, playing, connected = 99.1, 0, False, False
mode, level, clock = "radio", 0.4, 0
RATE = 44100
SCALE = np.array([0, 2, 4, 7, 9, 12, 14, 16])  # pentatonic notes


def make_tune(seed):
    """Build a short looping melody with a bass line."""
    rng = np.random.default_rng(seed)
    length = int(RATE * rng.uniform(0.22, 0.42))  # tempo
    root_note = rng.uniform(220, 330)
    t = np.arange(length) / RATE
    fade = np.minimum(1, t * 100) * np.linspace(1, 0, length)
    notes = []
    for i, step in enumerate(rng.choice(SCALE, 32)):
        hz = root_note * 2 ** (step / 12)
        bass = root_note / 2 * 2 ** ([0, -3, 5, 7][i // 8] / 12)
        notes.append((np.sin(2 * np.pi * hz * t) + 0.6 * np.sin(2 * np.pi * bass * t)) * fade * 0.4)
    return np.concatenate(notes).astype(np.float32)


station_tunes = {f: make_tune(int(f * 10)) for f in STATIONS}
track_tunes = [make_tune(i + 1) for i in range(len(TRACKS))]


def audio(out, frames, time_info, status):
    """Called by the sound card whenever it needs more audio."""
    global clock
    tune_now = None
    if mode == "radio":
        tune_now = station_tunes.get(freq)
        if tune_now is None:  # static between stations
            tune_now = np.random.uniform(-0.15, 0.15, RATE).astype(np.float32)
    elif playing:
        tune_now = track_tunes[track]
    if tune_now is None:
        out.fill(0)
        return
    index = np.arange(clock, clock + frames) % len(tune_now)
    out[:, 0] = tune_now[index] * level
    clock += frames


def set_volume(value):
    global level
    level = float(value) / 100


def button(parent, text, command, color="#dfe7ea"):
    b = tk.Button(parent, text=text, command=command, highlightbackground=color, padx=8, pady=6)
    b.pack(side="left", expand=True, fill="x", padx=3)
    return b


def label(parent, size, color=FG):
    l = tk.Label(parent, bg=BG, fg=color, font=("Helvetica", size, "bold"))
    l.pack(pady=4)
    return l


def tune(value):
    global freq
    freq = round(min(108.0, max(87.5, value)), 1)
    freq_label.config(text=f"{freq:.1f} FM")
    station_label.config(text=STATIONS.get(freq, "No station, keep turning"))
    angle = math.radians((freq - 97.75) * 36 - 90)
    dial.coords(pointer, 100, 100, 100 + 70 * math.cos(angle), 100 + 70 * math.sin(angle))


def drag(event):
    # The top of the dial is 97.75; a full turn covers 10 MHz.
    turn = (math.degrees(math.atan2(event.y - 100, event.x - 100)) + 90) % 360
    if turn > 180:
        turn -= 360
    target = 97.75 + turn / 36
    target += 10 * round((freq - target) / 10)  # stay on the current turn
    tune(target)


def seek(direction):
    stations = sorted(STATIONS, reverse=direction < 0)
    tune(next((s for s in stations if (s - freq) * direction > 0), stations[0]))


def show(screen):
    global playing, mode
    mode = "radio" if screen is radio else "spotify"
    radio.pack_forget()
    spotify.pack_forget()
    screen.pack(before=volume, fill="both")
    if screen is radio:
        playing = False
        draw_spotify()


def draw_spotify():
    song_label.config(text=TRACKS[track] if connected else "Spotify demo (sample tunes, no real account)")
    connect_btn.config(text="Disconnect" if connected else "Connect demo account")
    play_btn.config(text="Pause" if playing else "Play", state="normal" if connected else "disabled")


def toggle_connect():
    global connected, playing
    connected, playing = not connected, False
    draw_spotify()


def toggle_play():
    global playing
    playing = not playing
    draw_spotify()


def skip(step):
    global track
    if connected:
        track = (track + step) % len(TRACKS)
        draw_spotify()


tabs = tk.Frame(root, bg=BG)
tabs.pack(fill="x")
button(tabs, "Radio", lambda: show(radio), AMBER)
button(tabs, "Spotify", lambda: show(spotify), GREEN)

radio = tk.Frame(root, bg=BG)
freq_label = label(radio, 40, AMBER)
station_label = label(radio, 14)
dial = tk.Canvas(radio, width=200, height=200, bg=BG, highlightthickness=0, cursor="hand2")
dial.pack()
dial.create_oval(15, 15, 185, 185, fill="#2b4250", outline="#8fa3ad", width=6)
pointer = dial.create_line(100, 100, 100, 30, fill=AMBER, width=6)
dial.bind("<Button-1>", drag)
dial.bind("<B1-Motion>", drag)
seek_row = tk.Frame(radio, bg=BG)
seek_row.pack(fill="x", pady=6)
button(seek_row, "Seek down", lambda: seek(-1))
button(seek_row, "Seek up", lambda: seek(1))
presets = tk.Frame(radio, bg=BG)
presets.pack(fill="x")
for f in sorted(STATIONS):
    button(presets, f"{f:.1f}", lambda f=f: tune(f))

spotify = tk.Frame(root, bg=BG)
song_label = label(spotify, 16)
controls = tk.Frame(spotify, bg=BG)
controls.pack(fill="x", pady=20)
button(controls, "Previous", lambda: skip(-1))
play_btn = button(controls, "Play", toggle_play, GREEN)
button(controls, "Next", lambda: skip(1))
connect_row = tk.Frame(spotify, bg=BG)
connect_row.pack(fill="x")
connect_btn = button(connect_row, "", toggle_connect, GREEN)

volume = tk.Scale(root, from_=0, to=100, orient="horizontal", label="Volume",
                  bg=BG, fg=FG, highlightthickness=0, troughcolor="#2b4250", command=set_volume)
volume.set(40)
volume.pack(fill="x", pady=(16, 0))

tune(freq)
draw_spotify()
show(radio)
with sd.OutputStream(samplerate=RATE, channels=1, dtype="float32", callback=audio):
    root.mainloop()