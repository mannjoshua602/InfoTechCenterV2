"""
CAR DASHBOARD
-------------
One-window Tkinter application containing:
  1. Welcome / vehicle system check
  2. Music (FM radio + generated demo music)
  3. Fuel (simulated fuel data + OpenStreetMap + route lookup)
  4. Weather (Open-Meteo city search)

Uses Python's standard library only. Internet is needed for map tiles,
driving routes, and weather searches.

NOTE: Vehicle sensors, fuel data, vehicle position, and radio/Spotify
content are demonstrations. This program is not connected to a real car.
The fuel map's sample vehicle location is United Center, Chicago.
"""

import base64
import io
import json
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
import queue
from datetime import datetime
from tkinter import messagebox
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from concurrent.futures import ThreadPoolExecutor

# ================================================================
#                         APP SETTINGS
# ================================================================

WINDOW_BG = "#0a0a0a"
WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 660

root = tk.Tk()
root.title("Car Dashboard")
root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
root.resizable(False, False)
root.configure(bg=WINDOW_BG)

screens = {}
current_screen = None
closing = False
map_instances = []
music_cleanup = []


def show_screen(name):
    """Show one screen in the shared application window."""
    global current_screen
    if current_screen == name:
        return
    for frame in screens.values():
        frame.pack_forget()
    screens[name].pack(fill="both", expand=True)
    current_screen = name


def make_back_button(parent, bg, fg="white"):
    return tk.Button(
        parent, text="← WELCOME", command=lambda: show_screen("welcome"),
        font=("Helvetica", 10, "bold"), bg="#263746", fg=fg,
        activebackground="#354b5d", activeforeground="white",
        relief="flat", cursor="hand2", padx=14, pady=7
    )


# ================================================================
#                         WELCOME SCREEN
# ================================================================

def build_welcome(parent):
    diagnostic_frame = tk.Frame(parent, bg=WINDOW_BG)
    welcome_frame = tk.Frame(parent, bg=WINDOW_BG)

    tk.Label(
        diagnostic_frame, text="VEHICLE SYSTEM CHECK",
        font=("Helvetica", 26, "bold"), fg="#00aaff", bg=WINDOW_BG
    ).pack(pady=(20, 5))

    tk.Label(
        diagnostic_frame, text="Checking vehicle systems...",
        font=("Helvetica", 13), fg="#aaaaaa", bg=WINDOW_BG
    ).pack(pady=5)

    sensors = [
        "Engine Temperature", "Oil Pressure", "Battery Voltage",
        "Tire Pressure", "Brake System", "Coolant Level"
    ]
    sensor_labels = {}
    sensor_container = tk.Frame(diagnostic_frame, bg=WINDOW_BG)
    sensor_container.pack(pady=10)

    for sensor in sensors:
        row = tk.Frame(sensor_container, bg=WINDOW_BG)
        row.pack(fill="x", pady=3)
        tk.Label(
            row, text=sensor, font=("Helvetica", 13), fg="white",
            bg=WINDOW_BG, width=25, anchor="w"
        ).pack(side="left")
        status = tk.Label(
            row, text="CHECKING...", font=("Helvetica", 12, "bold"),
            fg="#ffaa00", bg=WINDOW_BG, width=15
        )
        status.pack(side="right")
        sensor_labels[sensor] = status

    progress = tk.Canvas(
        diagnostic_frame, width=400, height=12, bg="#222222",
        highlightthickness=0
    )
    progress.pack(pady=12)
    progress_bar = progress.create_rectangle(
        0, 0, 0, 12, fill="#00aaff", outline=""
    )

    diagnostic_status = tk.Label(
        diagnostic_frame, text="Initializing diagnostics...",
        font=("Helvetica", 12), fg="#aaaaaa", bg=WINDOW_BG
    )
    diagnostic_status.pack(pady=5)

    current_sensor = 0

    def check_sensor():
        nonlocal current_sensor
        if closing:
            return
        if current_sensor < len(sensors):
            sensor = sensors[current_sensor]
            # Demonstration only; this does not read actual vehicle sensors.
            sensor_labels[sensor].config(text="Complete", fg="#00ff88")
            current_sensor += 1
            progress.coords(
                progress_bar, 0, 0,
                400 * current_sensor / len(sensors), 12
            )
            root.after(600, check_sensor)
        else:
            diagnostic_status.config(
                text="DIAGNOSTICS COMPLETE", fg="#00ff88"
            )
            root.after(1500, show_welcome)

    def show_welcome():
        diagnostic_frame.pack_forget()
        welcome_frame.pack(fill="both", expand=True)

    def get_greeting():
        hour = datetime.now().hour
        if 5 <= hour < 12:
            return "Good Morning"
        elif 12 <= hour < 18:
            return "Good Afternoon"
        return "Good Evening"

    datetime_label = tk.Label(
        welcome_frame, text="", font=("Helvetica", 14),
        fg="#00aaff", bg=WINDOW_BG
    )
    datetime_label.pack(pady=(15, 5))

    def update_datetime():
        if closing or not datetime_label.winfo_exists():
            return
        datetime_label.config(
            text=datetime.now().strftime("%A, %B %d  •  %I:%M:%S %p")
        )
        root.after(1000, update_datetime)

    update_datetime()

    tk.Label(
        welcome_frame, text="Welcome Aboard",
        font=("Helvetica", 30), fg="#888888", bg=WINDOW_BG
    ).pack(pady=(10, 8))

    welcome_label = tk.Label(
        welcome_frame, text="", font=("Helvetica", 32, "bold"),
        fg="#ffffff", bg=WINDOW_BG, justify="center"
    )
    welcome_label.pack(pady=(12, 4))

    sub_label = tk.Label(
        welcome_frame, text="", font=("Helvetica", 15),
        fg="#aaaaaa", bg=WINDOW_BG, justify="center"
    )
    sub_label.pack(pady=(0, 8))

    seatbelt_frame = tk.Frame(welcome_frame, bg=WINDOW_BG)
    seatbelt_frame.pack(pady=8)
    seatbelt_status = tk.BooleanVar(value=False)

    seatbelt_label = tk.Label(
        seatbelt_frame, text="Seatbelt: OFF",
        font=("Helvetica", 16, "bold"), fg="#ff4444", bg=WINDOW_BG
    )
    seatbelt_label.pack(pady=(0, 8))

    def toggle_seatbelt():
        if seatbelt_status.get():
            seatbelt_status.set(False)
            seatbelt_label.config(text="Seatbelt: OFF", fg="#ff4444")
            seatbelt_btn.config(text="Buckle Seatbelt")
            sub_label.config(
                text="Please buckle your seatbelt.\nIt is not safe to drive without it."
            )
        else:
            seatbelt_status.set(True)
            seatbelt_label.config(text="Seatbelt: ON", fg="#00ff88")
            seatbelt_btn.config(text="Unbuckle Seatbelt")
            sub_label.config(text="Seatbelt confirmed\nHave a safe journey")

    seatbelt_btn = tk.Button(
        seatbelt_frame, text="Buckle Seatbelt",
        font=("Helvetica", 12), bg="#1a1a1a", fg="white",
        activebackground="#333333", activeforeground="white",
        relief="flat", padx=18, pady=6, command=toggle_seatbelt
    )
    seatbelt_btn.pack()

    def type_text(label, full_text, index=0, delay=70):
        if closing or not label.winfo_exists():
            return
        if index <= len(full_text):
            label.config(text=full_text[:index])
            root.after(delay, type_text, label, full_text, index + 1, delay)

    type_text(welcome_label, f"{get_greeting()},\nDriver!")

    # Navigation buttons on the Welcome screen.
    nav_frame = tk.Frame(welcome_frame, bg=WINDOW_BG)
    nav_frame.pack(pady=18)

    for text, target in (
        ("MUSIC", "music"), ("FUEL", "fuel"), ("WEATHER", "weather")
    ):
        tk.Button(
            nav_frame, text=text, command=lambda n=target: show_screen(n),
            font=("Helvetica", 14, "bold"), bg="#142b3a", fg="#00aaff",
            activebackground="#24465c", activeforeground="white",
            relief="flat", padx=28, pady=13, cursor="hand2"
        ).pack(side="left", padx=10)

    def start_diagnostics():
        diagnostic_frame.pack(fill="both", expand=True)
        root.after(1000, check_sensor)

    start_diagnostics()


# ================================================================
#                            MUSIC SCREEN
# ================================================================

def build_music(parent):
    BG, FG, AMBER, GREEN = "#172b37", "#eef3f2", "#ffb547", "#1ed760"
    RATE = 22050
    SCALE = [0, 2, 4, 7, 9, 12, 14, 16]
    BASS = [0, -3, 5, 7]
    base_cache = {}

    stations = {
        89.3: "Lakeside Public Radio",
        91.3: "Campus Indie",
        94.7: "The Highway Rock",
        99.1: "Sunny Pop",
        103.5: "Night Drive Jazz",
        106.9: "Country Roads"
    }
    tracks = [
        ("Open Road", "The Mile Markers", 214),
        ("Porch Light", "June Harbor", 187),
        ("Blue Hour", "Low Tide Club", 243)
    ]

    try:
        import winsound
    except ImportError:
        winsound = None

    player = shutil.which("afplay") or shutil.which("paplay") or shutil.which("aplay")
    process = None
    temp_path = os.path.join(tempfile.gettempdir(), "car_music_clip.wav")

    freq, track, playing, connected = 99.1, 0, False, False
    mode, level, seconds, current_key = "radio", 0.4, 0, "unset"
    vol_job = None

    container = tk.Frame(parent, bg=BG, padx=20, pady=12)
    header = tk.Frame(container, bg=BG)
    header.pack(fill="x", pady=(0, 8))
    tk.Label(
        header, text="MUSIC", font=("Helvetica", 22, "bold"),
        fg=AMBER, bg=BG
    ).pack(side="left")
    make_back_button(header, BG).pack(side="right")

    def make_tune(seed):
        rng = random.Random(seed)
        step = rng.uniform(0.22, 0.42)
        base = rng.uniform(220, 330)
        n = int(RATE * step)
        samples = []
        for i in range(32):
            hz = base * 2 ** (rng.choice(SCALE) / 12)
            bass = base / 2 * 2 ** (BASS[i // 8] / 12)
            for k in range(n):
                t = k / RATE
                fade = min(1.0, t * 100) * (1 - k / n)
                samples.append(
                    (math.sin(2 * math.pi * hz * t)
                     + 0.6 * math.sin(2 * math.pi * bass * t))
                    * fade * 0.4
                )
        return samples

    def samples_for(key):
        if key not in base_cache:
            if key == "static":
                base_cache[key] = [
                    random.uniform(-0.15, 0.15) for _ in range(RATE * 2)
                ]
            else:
                base_cache[key] = make_tune(key)
        return base_cache[key]

    def wav_bytes(key, volume_level):
        samples = samples_for(key)
        data = struct.pack(
            "<%dh" % len(samples),
            *[
                int(max(-1, min(1, sample * volume_level)) * 32767)
                for sample in samples
            ]
        )
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(RATE)
            wav.writeframes(data)
        return buffer.getvalue()

    def stop_sound():
        nonlocal process
        if winsound:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
        if process and process.poll() is None:
            process.terminate()
        process = None

    def desired_key():
        if mode == "radio":
            return int(round(freq * 10)) if freq in stations else "static"
        return 100 + track if connected and playing else None

    def start_sound(key, volume_level):
        nonlocal process
        stop_sound()
        if key is None or not (winsound or player):
            return
        try:
            with open(temp_path, "wb") as file:
                file.write(wav_bytes(key, volume_level))
            if winsound:
                winsound.PlaySound(
                    temp_path,
                    winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP
                )
            else:
                process = subprocess.Popen(
                    [player, temp_path],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
        except Exception:
            pass

    def refresh(force=False):
        nonlocal current_key
        key = desired_key()
        if key != current_key or force:
            current_key = key
            start_sound(key, level)

    def watch_player():
        if closing:
            return
        if process is not None and process.poll() is not None and current_key is not None:
            refresh(force=True)
        root.after(300, watch_player)

    def label(p, size, color=FG):
        widget = tk.Label(
            p, bg=BG, fg=color, font=("Helvetica", size, "bold")
        )
        widget.pack(pady=4)
        return widget

    def button(p, text, command, color="#dfe7ea"):
        return tk.Button(
            p, text=text, command=command, highlightbackground=color,
            font=("Helvetica", 12, "bold"), padx=10, pady=7,
            cursor="hand2"
        )

    tabs = tk.Frame(container, bg=BG)
    tabs.pack(fill="x", pady=(0, 8))

    radio = tk.Frame(container, bg=BG)
    left = tk.Frame(radio, bg=BG)
    left.pack(side="left", expand=True, fill="both", padx=20)
    freq_label = tk.Label(
        left, bg=AMBER, fg="#20160a",
        font=("Helvetica", 64, "bold"), pady=7
    )
    freq_label.pack(fill="x", pady=(10, 8))
    station_label = label(left, 18)
    presets = tk.Frame(left, bg=BG)
    presets.pack(fill="x", pady=10)

    right = tk.Frame(radio, bg=BG)
    right.pack(side="right", padx=20)
    dial = tk.Canvas(
        right, width=250, height=250, bg=BG,
        highlightthickness=0, cursor="hand2"
    )
    dial.pack(pady=(5, 6))
    dial.create_oval(
        20, 20, 230, 230, fill="#2b4250", outline="#8fa3ad", width=8
    )
    pointer = dial.create_line(
        125, 125, 125, 40, fill=AMBER, width=8
    )

    def tune(value):
        nonlocal freq
        freq = round(min(108.0, max(87.5, value)), 1)
        freq_label.config(text=f"{freq:.1f} FM")
        station_label.config(
            text=stations.get(freq, "No station, keep turning")
        )
        angle = math.radians((freq - 97.75) * 36 - 90)
        dial.coords(
            pointer, 125, 125,
            125 + 86 * math.cos(angle), 125 + 86 * math.sin(angle)
        )
        refresh()

    def drag(event):
        turn = (
            math.degrees(math.atan2(event.y - 125, event.x - 125)) + 90
        ) % 360
        if turn > 180:
            turn -= 360
        target = 97.75 + turn / 36
        target += 10 * round((freq - target) / 10)
        tune(target)

    dial.bind("<Button-1>", drag)
    dial.bind("<B1-Motion>", drag)

    def seek(direction):
        ordered = sorted(stations, reverse=direction < 0)
        tune(next(
            (station for station in ordered
             if (station - freq) * direction > 0),
            ordered[0]
        ))

    seek_row = tk.Frame(right, bg=BG)
    seek_row.pack(fill="x")
    button(seek_row, "Seek down", lambda: seek(-1)).pack(
        side="left", expand=True, fill="x", padx=3
    )
    button(seek_row, "Seek up", lambda: seek(1)).pack(
        side="left", expand=True, fill="x", padx=3
    )

    for station in sorted(stations):
        button(
            presets, f"{station:.1f}",
            lambda value=station: tune(value)
        ).pack(side="left", expand=True, fill="x", padx=2)

    spotify = tk.Frame(container, bg=BG)
    song_label = label(spotify, 23)
    time_label = label(spotify, 14, "#a9bcc5")
    controls = tk.Frame(spotify, bg=BG)
    controls.pack(pady=15)

    def draw_spotify():
        name, artist, length = tracks[track]
        if connected:
            song_label.config(text=f"{name} - {artist}")
            time_label.config(
                text=f"{seconds // 60}:{seconds % 60:02d} / "
                     f"{length // 60}:{length % 60:02d}"
            )
        else:
            song_label.config(
                text="Spotify demo (sample tunes, no real account)"
            )
            time_label.config(text="")
        connect_btn.config(
            text="Disconnect" if connected else "Connect demo account"
        )
        play_btn.config(
            text="Pause" if playing else "Play",
            state="normal" if connected else "disabled"
        )

    def toggle_connect():
        nonlocal connected, playing
        connected, playing = not connected, False
        draw_spotify()
        refresh()

    def toggle_play():
        nonlocal playing
        playing = not playing
        draw_spotify()
        refresh()

    def skip(step):
        nonlocal track, seconds
        if connected:
            track = (track + step) % len(tracks)
            seconds = 0
            draw_spotify()
            refresh()

    button(controls, "Previous", lambda: skip(-1)).pack(side="left", padx=4)
    play_btn = button(controls, "Play", toggle_play, GREEN)
    play_btn.pack(side="left", padx=4)
    button(controls, "Next", lambda: skip(1)).pack(side="left", padx=4)
    connect_btn = tk.Button(
        spotify, text="", command=toggle_connect,
        highlightbackground=GREEN, font=("Helvetica", 13, "bold"),
        padx=10, pady=7, cursor="hand2"
    )
    connect_btn.pack()

    def show_music_tab(screen):
        nonlocal mode, playing
        mode = "radio" if screen == radio else "spotify"
        radio.pack_forget()
        spotify.pack_forget()
        screen.pack(fill="both", expand=True)
        if screen == radio:
            playing = False
        draw_spotify()
        refresh()

    button(tabs, "RADIO", lambda: show_music_tab(radio), AMBER).pack(
        side="left", expand=True, fill="x", padx=5
    )
    button(tabs, "SPOTIFY DEMO", lambda: show_music_tab(spotify), GREEN).pack(
        side="left", expand=True, fill="x", padx=5
    )

    volume = tk.Scale(
        container, from_=0, to=100, orient="horizontal", label="Volume",
        length=850, font=("Helvetica", 11), bg=BG, fg=FG,
        highlightthickness=0, troughcolor="#2b4250",
        command=lambda value: set_volume(value)
    )
    volume.set(40)
    volume.pack(fill="x", pady=(8, 0))

    def set_volume(value):
        nonlocal level, vol_job
        level = (float(value) / 100) ** 2
        if vol_job:
            root.after_cancel(vol_job)
        vol_job = root.after(150, lambda: refresh(force=True))

    tune(freq)
    show_music_tab(radio)

    def tick():
        nonlocal seconds
        if closing:
            return
        if playing:
            seconds += 1
            if seconds >= tracks[track][2]:
                skip(1)
            draw_spotify()
        root.after(1000, tick)

    tick()
    watch_player()
    music_cleanup.append(stop_sound)
    return container


# ================================================================
#                             FUEL SCREEN
# ================================================================

def build_fuel(parent):
    BG, PANEL, CARD = "#0f1c26", "#1b2a38", "#243647"
    BLUE, GREEN = "#7dd3fc", "#4ade80"

    # Simulated data from the supplied Fuel module.
    FUEL_LEVEL = 75
    MILES_REMAINING = 327
    MPG = 24.5
    VEHICLE = (41.8807, -87.6742)  # United Center, Chicago (sample location)
    STATIONS = [
        ("Shell - Western Avenue", 41.8812, -87.6861, 2.89),
        ("Shell - Van Buren Street", 41.8767, -87.6558, 2.95),
        ("Shell - Jackson Boulevard", 41.8779, -87.6524, 3.05),
    ]

    container = tk.Frame(parent, bg=BG)
    header = tk.Frame(container, bg=BG)
    header.pack(fill="x", padx=10, pady=6)
    tk.Label(
        header, text="FUEL & GPS NAVIGATION",
        fg=BLUE, bg=BG, font=("Helvetica", 18, "bold")
    ).pack(side="left")
    make_back_button(header, BG).pack(side="right")

    class SimpleMap(tk.Canvas):
        """Basic OpenStreetMap tile viewer."""
        def __init__(self, master):
            super().__init__(master, bg="#dfe6ea", highlightthickness=0)
            self.zoom = 14
            self.cx, self.cy = 0.5, 0.5
            self.markers = []
            self.path = []
            self.tiles = {}
            self.pending = set()
            self.failed = set()
            self.arrived = queue.Queue()
            self.pool = ThreadPoolExecutor(max_workers=6)
            self.drag_position = None
            self.bind("<Configure>", lambda event: self.redraw())
            self.bind("<ButtonPress-1>", self.start_drag)
            self.bind("<B1-Motion>", self.do_drag)
            self.bind(
                "<MouseWheel>",
                lambda event: self.set_zoom(
                    self.zoom + (1 if event.delta > 0 else -1)
                )
            )
            self.bind("<Button-4>", lambda event: self.set_zoom(self.zoom + 1))
            self.bind("<Button-5>", lambda event: self.set_zoom(self.zoom - 1))
            self.after(100, self.collect_tiles)
            map_instances.append(self)

        @staticmethod
        def to_world(lat, lon):
            sine = math.sin(math.radians(lat))
            sine = max(-0.9999, min(0.9999, sine))
            return (
                (lon + 180) / 360,
                0.5 - math.log((1 + sine) / (1 - sine)) / (4 * math.pi)
            )

        def screen_xy(self, wx, wy):
            size = 256 * 2 ** self.zoom
            return (
                self.winfo_width() / 2 + (wx - self.cx) * size,
                self.winfo_height() / 2 + (wy - self.cy) * size
            )

        def set_position(self, lat, lon):
            self.cx, self.cy = self.to_world(lat, lon)
            self.redraw()

        def set_zoom(self, zoom):
            self.zoom = max(3, min(18, int(round(zoom))))
            self.redraw()

        def add_marker(self, lat, lon, text, color="#c0392b", command=None):
            self.markers.append(
                (*self.to_world(lat, lon), text, color, command)
            )
            self.redraw()

        def set_path(self, points):
            self.path = [self.to_world(lat, lon) for lat, lon in points]
            self.redraw()

        def clear_path(self):
            self.path = []
            self.redraw()

        def fit(self, points):
            pts = [self.to_world(lat, lon) for lat, lon in points]
            xs = [point[0] for point in pts]
            ys = [point[1] for point in pts]
            self.cx = (min(xs) + max(xs)) / 2
            self.cy = (min(ys) + max(ys)) / 2
            width = max(self.winfo_width(), 1)
            height = max(self.winfo_height(), 1)
            zoom = 3
            for candidate in range(18, 2, -1):
                size = 256 * 2 ** candidate
                if (
                    (max(xs) - min(xs)) * size <= width - 120
                    and (max(ys) - min(ys)) * size <= height - 120
                ):
                    zoom = candidate
                    break
            self.set_zoom(zoom)

        def start_drag(self, event):
            self.drag_position = (event.x, event.y)

        def do_drag(self, event):
            if not self.drag_position:
                return
            size = 256 * 2 ** self.zoom
            self.cx -= (event.x - self.drag_position[0]) / size
            self.cy = min(
                max(self.cy - (event.y - self.drag_position[1]) / size, 0), 1
            )
            self.drag_position = (event.x, event.y)
            self.redraw()

        def fetch_tile(self, key):
            z, x, y = key
            url = f"https://tile.openstreetmap.org/{z}/{x}/{y}.png"
            try:
                request = Request(url, headers={"User-Agent": "CarDashboardDemo"})
                with urlopen(request, timeout=8) as response:
                    self.arrived.put((key, response.read()))
            except Exception:
                self.arrived.put((key, None))

        def collect_tiles(self):
            if closing or not self.winfo_exists():
                return
            changed = False
            while not self.arrived.empty():
                key, data = self.arrived.get()
                self.pending.discard(key)
                if data:
                    try:
                        self.tiles[key] = tk.PhotoImage(
                            data=base64.b64encode(data)
                        )
                    except tk.TclError:
                        self.failed.add(key)
                else:
                    self.failed.add(key)
                changed = True
            if changed:
                self.redraw()
            self.after(150, self.collect_tiles)

        def redraw(self):
            if not self.winfo_exists():
                return
            self.delete("all")
            width, height = self.winfo_width(), self.winfo_height()
            if width < 2 or height < 2:
                return
            n = 2 ** self.zoom
            left = self.cx * 256 * n - width / 2
            top = self.cy * 256 * n - height / 2
            drawn = 0
            for tx in range(int(left // 256), int((left + width) // 256) + 1):
                for ty in range(int(top // 256), int((top + height) // 256) + 1):
                    if not 0 <= ty < n:
                        continue
                    key = (self.zoom, tx % n, ty)
                    if key in self.tiles:
                        self.create_image(
                            tx * 256 - left, ty * 256 - top,
                            image=self.tiles[key], anchor="nw"
                        )
                        drawn += 1
                    elif key not in self.pending and key not in self.failed:
                        self.pending.add(key)
                        self.pool.submit(self.fetch_tile, key)

            if len(self.path) > 1:
                flat = []
                for wx, wy in self.path:
                    flat.extend(self.screen_xy(wx, wy))
                self.create_line(
                    *flat, fill="#2563eb", width=6,
                    capstyle="round", joinstyle="round"
                )

            for index, (wx, wy, text, color, command) in enumerate(self.markers):
                x, y = self.screen_xy(wx, wy)
                tag = f"marker{index}"
                self.create_polygon(
                    x, y, x - 8, y - 16, x + 8, y - 16,
                    fill=color, outline="", tags=tag
                )
                self.create_oval(
                    x - 10, y - 34, x + 10, y - 14,
                    fill=color, outline="white", width=2, tags=tag
                )
                self.create_oval(
                    x - 4, y - 28, x + 4, y - 20,
                    fill="white", outline="", tags=tag
                )
                label_id = self.create_text(
                    x, y - 40, text=text, anchor="s",
                    font=("Helvetica", 9, "bold"), fill="#222", tags=tag
                )
                box = self.bbox(label_id)
                if box:
                    box_id = self.create_rectangle(
                        box[0] - 3, box[1] - 1, box[2] + 3, box[3] + 1,
                        fill="white", outline="#999", tags=tag
                    )
                    self.tag_raise(label_id, box_id)
                if command:
                    self.tag_bind(
                        tag, "<Button-1>",
                        lambda event, callback=command: callback()
                    )

            if drawn == 0 and self.failed:
                self.create_text(
                    width / 2, height / 2, fill="#8b1a1a",
                    font=("Helvetica", 12, "bold"),
                    text="Map pictures could not load.\n"
                         "Check your internet connection."
                )
            self.create_text(
                width - 4, height - 4, anchor="se", fill="#333",
                font=("Helvetica", 8), text="© OpenStreetMap contributors"
            )

        def shutdown(self):
            self.pool.shutdown(wait=False, cancel_futures=True)

    def miles_between(a, b):
        lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
        h = (
            math.sin((lat2 - lat1) / 2) ** 2
            + math.cos(lat1) * math.cos(lat2)
            * math.sin((lon2 - lon1) / 2) ** 2
        )
        return 2 * 3958.8 * math.asin(math.sqrt(h))

    def get_route(start, end):
        url = (
            "https://router.project-osrm.org/route/v1/driving/"
            f"{start[1]},{start[0]};{end[1]},{end[0]}"
            "?overview=full&geometries=geojson"
        )
        request = Request(url, headers={"User-Agent": "CarDashboardDemo"})
        with urlopen(request, timeout=10) as response:
            route = json.load(response)["routes"][0]
        points = [
            (lat, lon)
            for lon, lat in route["geometry"]["coordinates"]
        ]
        return points, route["distance"] / 1609.34, route["duration"] / 60

    side = tk.Frame(container, bg=PANEL, width=255)
    side.pack(side="left", fill="y", padx=(6, 5), pady=4)
    side.pack_propagate(False)
    right = tk.Frame(container, bg=PANEL)
    right.pack(side="left", fill="both", expand=True, padx=(0, 6), pady=4)

    tk.Label(
        right, text="GPS NAVIGATION", fg=BLUE, bg=PANEL,
        font=("Helvetica", 13, "bold")
    ).pack(anchor="w", padx=8, pady=8)

    route_info = tk.Label(
        right, text="Press a station to see the route",
        fg="white", bg=PANEL, font=("Helvetica", 10, "bold")
    )
    route_info.pack(anchor="w", padx=8, pady=(0, 6))

    controls = tk.Frame(right, bg=PANEL)
    controls.pack(side="bottom", fill="x", padx=8, pady=8)
    map_view = SimpleMap(right)
    map_view.pack(fill="both", expand=True, padx=8)

    def center_on(position, zoom=15):
        map_view.set_position(*position)
        map_view.set_zoom(zoom)

    def clear_route():
        map_view.clear_path()
        route_info.config(text="Press a station to see the route")

    def show_route(name, spot):
        route_info.config(text=f"Finding route to {name}...")
        root.update_idletasks()
        try:
            points, miles, minutes = get_route(VEHICLE, spot)
        except (OSError, KeyError, IndexError, ValueError, URLError):
            route_info.config(
                text="Could not get a route. Check internet and try again."
            )
            return
        map_view.set_path(points)
        map_view.fit(points)
        route_info.config(
            text=f"Route to {name}: {miles:.2f} miles, about {minutes:.0f} min"
        )

    def return_to_vehicle():
        clear_route()
        center_on(VEHICLE)

    center_on(VEHICLE, 14)
    map_view.add_marker(
        *VEHICLE, text="YOUR VEHICLE - SAMPLE LOCATION", color="#16a34a"
    )

    def fuel_button(parent_widget, text, command, color=BLUE):
        return tk.Button(
            parent_widget, text=text, command=command, bg=color,
            fg="#08131c", font=("Helvetica", 8, "bold"),
            relief="flat", cursor="hand2", padx=8, pady=5
        )

    fuel_button(controls, "RETURN TO VEHICLE", return_to_vehicle).pack(
        side="left", padx=(0, 6)
    )
    fuel_button(
        controls, "ZOOM IN", lambda: map_view.set_zoom(map_view.zoom + 1),
        GREEN
    ).pack(side="left", padx=6)
    fuel_button(
        controls, "ZOOM OUT", lambda: map_view.set_zoom(map_view.zoom - 1),
        "#facc15"
    ).pack(side="left", padx=6)

    def side_label(text, size=10, color="white", bold=False, pady=0):
        tk.Label(
            side, text=text, font=("Helvetica", size, "bold" if bold else "normal"),
            fg=color, bg=PANEL
        ).pack(pady=pady)

    side_label("FUEL STATUS", 14, "#00aaff", True, (8, 2))

    gauge = tk.Canvas(
        side, width=230, height=135, bg=PANEL, highlightthickness=0
    )
    gauge.pack()
    cx, cy, radius = 115, 115, 90
    gauge.create_arc(
        (cx-radius, cy-radius, cx+radius, cy+radius),
        start=0, extent=180, style="arc", outline="#333333", width=12
    )
    gauge.create_arc(
        (cx-radius, cy-radius, cx+radius, cy+radius),
        start=180, extent=-180 * FUEL_LEVEL / 100,
        style="arc", outline="#00aaff", width=12
    )
    for i in range(11):
        angle = math.radians(180 - i * 18)
        gauge.create_line(
            cx + 68 * math.cos(angle), cy - 68 * math.sin(angle),
            cx + 80 * math.cos(angle), cy - 80 * math.sin(angle),
            fill="#ff3333" if i < 3 else "white", width=2
        )
    gauge.create_text(cx-radius, cy+11, text="E", fill="white")
    gauge.create_text(cx+radius, cy+11, text="F", fill="white")
    gauge.create_text(
        cx, 85, text=f"{FUEL_LEVEL}%",
        fill="white", font=("Helvetica", 24, "bold")
    )
    gauge.create_text(cx, 113, text="FUEL LEVEL", fill="#888888")

    side_label(f"{MPG} MPG", 12, "#00aaff", True)
    side_label(f"{MILES_REMAINING} Miles To Empty", 11, "white", True)
    side_label(
        "FUEL LEVEL NORMAL" if FUEL_LEVEL > 20 else "LOW FUEL - PLEASE REFUEL",
        9, "#00cc66" if FUEL_LEVEL > 20 else "#ff3333", True
    )
    side_label("SAMPLE VEHICLE LOCATION", 9, BLUE, True, (8, 2))
    side_label("United Center\nChicago, Illinois", 9)
    side_label("NEARBY GAS STATIONS", 10, "white", True, (8, 2))

    for name, lat, lon, price in STATIONS:
        map_view.add_marker(
            lat, lon, text=f"{name}\n${price:.2f}/gallon",
            command=lambda n=name, spot=(lat, lon): show_route(n, spot)
        )
        card = tk.Frame(side, bg=CARD, padx=6, pady=4)
        card.pack(fill="x", padx=7, pady=3)
        tk.Label(
            card, text=name, fg="white", bg=CARD,
            font=("Helvetica", 8, "bold")
        ).pack(anchor="w")
        distance = miles_between(VEHICLE, (lat, lon))
        tk.Label(
            card, text=f"{distance:.2f} miles | ${price:.2f}/gal",
            fg=GREEN, bg=CARD, font=("Helvetica", 8)
        ).pack(anchor="w")
        fuel_button(
            card, "SHOW ROUTE",
            lambda n=name, spot=(lat, lon): show_route(n, spot)
        ).pack(fill="x", pady=(3, 0))

    return container


# ================================================================
#                           WEATHER SCREEN
# ================================================================

def build_weather(parent):
    BG = "#1e3a5f"
    GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
    FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

    weather_codes = {
        0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy",
        3: "Overcast", 45: "Fog", 48: "Rime fog",
        51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle",
        61: "Light rain", 63: "Rain", 65: "Heavy rain",
        71: "Light snow", 73: "Snow", 75: "Heavy snow",
        80: "Rain showers", 81: "Heavy rain showers",
        82: "Violent rain showers", 95: "Thunderstorm",
        96: "Thunderstorm with hail", 99: "Severe thunderstorm with hail"
    }
    us_states = {
        "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas",
        "CA": "California", "CO": "Colorado", "CT": "Connecticut",
        "DE": "Delaware", "FL": "Florida", "GA": "Georgia", "HI": "Hawaii",
        "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa",
        "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine",
        "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan",
        "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri",
        "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
        "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico",
        "NY": "New York", "NC": "North Carolina", "ND": "North Dakota",
        "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
        "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
        "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont",
        "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
        "WI": "Wisconsin", "WY": "Wyoming"
    }

    container = tk.Frame(parent, bg=BG)
    header = tk.Frame(container, bg=BG)
    header.pack(fill="x", padx=20, pady=(12, 4))
    tk.Label(
        header, text="WEATHER", font=("Helvetica", 22, "bold"),
        bg=BG, fg="white"
    ).pack(side="left")
    make_back_button(header, BG).pack(side="right")

    top = tk.Frame(container, bg=BG)
    top.pack(pady=18)
    city_entry = tk.Entry(top, font=("Helvetica", 14), width=24)
    city_entry.pack(side="left", padx=5)
    city_entry.insert(0, "Grand Rapids, MI")
    city_entry.bind("<Return>", lambda event: show_weather())

    place_label = tk.Label(
        container, text="Enter City, State",
        font=("Helvetica", 16, "bold"), bg=BG, fg="white"
    )
    place_label.pack(pady=10)
    temp_label = tk.Label(
        container, text="", font=("Helvetica", 48),
        bg=BG, fg="white"
    )
    temp_label.pack(pady=4)
    desc_label = tk.Label(
        container, text="", font=("Helvetica", 16),
        bg=BG, fg="#cfe3ff"
    )
    desc_label.pack(pady=5)
    details_label = tk.Label(
        container, text="", font=("Helvetica", 13),
        bg=BG, fg="#cfe3ff"
    )
    details_label.pack(pady=10)
    status_label = tk.Label(
        container, text="Weather data provided by Open-Meteo",
        font=("Helvetica", 10), bg=BG, fg="#a9c7e8"
    )
    status_label.pack(pady=10)

    def get_json(url, params):
        with urlopen(
            f"{url}?{urlencode(params)}", timeout=10
        ) as response:
            return json.loads(response.read().decode())

    def fetch_weather(query):
        parts = [part.strip() for part in query.split(",")]
        if len(parts) == 1:
            words = parts[0].split()
            full_names = {
                name.lower(): abbreviation
                for abbreviation, name in us_states.items()
            }
            if len(words) > 1 and words[-1].upper() in us_states:
                parts = [" ".join(words[:-1]), words[-1]]
            elif (
                len(words) > 2
                and " ".join(words[-2:]).lower() in full_names
            ):
                parts = [" ".join(words[:-2]), " ".join(words[-2:])]
            elif len(words) > 1 and words[-1].lower() in full_names:
                parts = [" ".join(words[:-1]), words[-1]]

        city = parts[0]
        region = parts[1] if len(parts) > 1 else ""
        region = us_states.get(region.upper(), region).lower()

        geo = get_json(GEOCODE_URL, {"name": city, "count": 20})
        results = geo.get("results", [])
        if region:
            results = [
                result for result in results
                if region in (
                    result.get("admin1", "") + " " +
                    result.get("country", "")
                ).lower()
            ]
        if not results:
            raise ValueError(
                f"Could not find '{query}'. Try 'City, State'."
            )

        place = results[0]
        weather = get_json(FORECAST_URL, {
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": (
                "temperature_2m,relative_humidity_2m,"
                "wind_speed_10m,weather_code"
            ),
            "wind_speed_unit": "mph"
        })["current"]

        name = ", ".join(
            value for value in (
                place["name"], place.get("admin1"), place.get("country_code")
            ) if value
        )
        return name, weather

    def show_weather():
        city = city_entry.get().strip()
        if not city:
            messagebox.showwarning(
                "Missing city", "Please type a city name.", parent=root
            )
            return
        search_button.config(state="disabled")
        status_label.config(text="Loading weather...")
        root.update_idletasks()
        try:
            name, weather = fetch_weather(city)
        except ValueError as error:
            messagebox.showerror("Not found", str(error), parent=root)
            status_label.config(text="Weather search failed.")
            search_button.config(state="normal")
            return
        except (URLError, TimeoutError, OSError, json.JSONDecodeError):
            messagebox.showerror(
                "Network error",
                "Could not reach the weather service. Check your internet.",
                parent=root
            )
            status_label.config(text="Weather service unavailable.")
            search_button.config(state="normal")
            return

        celsius = weather["temperature_2m"]
        fahrenheit = celsius * 9 / 5 + 32
        place_label.config(text=name)
        temp_label.config(text=f"{fahrenheit:.1f}°F")
        desc_label.config(
            text=weather_codes.get(
                weather["weather_code"], "Unknown conditions"
            )
        )
        details_label.config(
            text=f"{celsius:.1f}°C   |   "
                 f"Humidity: {weather['relative_humidity_2m']}%   |   "
                 f"Wind: {weather['wind_speed_10m']} mph"
        )
        status_label.config(text="Current conditions • Open-Meteo")
        search_button.config(state="normal")

    search_button = tk.Button(
        top, text="SEARCH", command=show_weather,
        font=("Helvetica", 11, "bold"), bg="#d7e8fa",
        fg="#102b49", relief="flat", padx=12, pady=5,
        cursor="hand2"
    )
    search_button.pack(side="left", padx=5)

    return container


# ================================================================
#                       BUILD ALL FOUR SCREENS
# ================================================================

screens["welcome"] = tk.Frame(root, bg=WINDOW_BG)
screens["music"] = build_music(root)
screens["fuel"] = build_fuel(root)
screens["weather"] = build_weather(root)

# Welcome is built after the other frames so all screen navigation exists.
build_welcome(screens["welcome"])

for frame in screens.values():
    frame.pack_forget()

# Start with the welcome diagnostics.
show_screen("welcome")


def close_app():
    global closing
    closing = True
    for stop in music_cleanup:
        try:
            stop()
        except Exception:
            pass
    for map_view in map_instances:
        try:
            map_view.shutdown()
        except Exception:
            pass
    root.destroy()


root.protocol("WM_DELETE_WINDOW", close_app)
root.mainloop()
