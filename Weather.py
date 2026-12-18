"""
Weather App
-----------
Opens a window where you can type a city and see its current weather.
Uses the free Open-Meteo API (no API key needed).
Styled to match the car welcome screen (neon HUD look).

Run with:  python Weather.py
Requires:  Python 3.8+ (tkinter is included with most Python installs)
"""

import json
import math
import tkinter as tk
from tkinter import font as tkfont
from datetime import datetime
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# Open-Meteo weather codes -> readable descriptions
WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Rime fog",
    51: "Light drizzle",
    53: "Drizzle",
    55: "Heavy drizzle",
    61: "Light rain",
    63: "Rain",
    65: "Heavy rain",
    71: "Light snow",
    73: "Snow",
    75: "Heavy snow",
    80: "Rain showers",
    81: "Heavy rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with hail",
    99: "Severe thunderstorm with hail",
}


def get_json(url, params):
    """Fetch JSON from a URL with query parameters."""
    with urlopen(f"{url}?{urlencode(params)}", timeout=10) as response:
        return json.loads(response.read().decode())


US_STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California",
    "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "FL": "Florida", "GA": "Georgia",
    "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa",
    "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
    "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi",
    "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire",
    "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina",
    "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
    "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee",
    "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
    "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}


def fetch_weather(query):
    """Look up a city (optionally 'City, State'), then return (place_name, weather_dict)."""
    parts = [part.strip() for part in query.split(",")]
    if len(parts) == 1:
        # No comma: check whether the input ends with a state, e.g. "richland mi"
        words = parts[0].split()
        full_names = {name.lower(): abbr for abbr, name in US_STATES.items()}
        if len(words) > 1 and words[-1].upper() in US_STATES:
            parts = [" ".join(words[:-1]), words[-1]]
        elif len(words) > 2 and " ".join(words[-2:]).lower() in full_names:
            parts = [" ".join(words[:-2]), " ".join(words[-2:])]
        elif len(words) > 1 and words[-1].lower() in full_names:
            parts = [" ".join(words[:-1]), words[-1]]
    city = parts[0]
    region = parts[1] if len(parts) > 1 else ""
    region = US_STATES.get(region.upper(), region).lower()  # "CT" -> "connecticut"

    # Ask for several matches so towns with common names (like Orange) can be told apart
    geo = get_json(GEOCODE_URL, {"name": city, "count": 20})
    results = geo.get("results", [])

    if region:
        results = [
            r for r in results
            if region in (r.get("admin1", "") + " " + r.get("country", "")).lower()
        ]
    if not results:
        raise ValueError(f"Could not find '{query}'. Try the format 'City, State' (e.g. Orange, CT).")

    place = results[0]
    weather = get_json(FORECAST_URL, {
        "latitude": place["latitude"],
        "longitude": place["longitude"],
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
        "wind_speed_unit": "mph",
    })["current"]

    name = ", ".join(x for x in (place["name"], place.get("admin1"), place.get("country_code")) if x)
    return name, weather


# ==================================================
#                   STYLE / HELPERS
# ==================================================
BG = "#050a14"
PANEL = "#08121f"
PANEL_HOVER = "#0f3556"
CYAN = "#00e5ff"
GLOW = "#064a5c"
MAGENTA = "#ff2bd6"
GREEN = "#00ff9c"
AMBER = "#ffb300"
RED = "#ff3355"
TEXT = "#d8f6ff"
DIM = "#5b7088"
LINE = "#12486b"
TRACK = "#0d2036"

W, H = 1100, 640
FONT = "Courier"  # replaced with the best available font once Tk is running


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


# ==================================================
#                     WEATHER APP
# ==================================================
class WeatherApp(tk.Tk):
    def __init__(self):
        super().__init__()
        global FONT
        self.title("Weather")
        self.geometry("1100x660")
        self.resizable(False, False)
        self.configure(bg=BG)
        FONT = pick_font(self)

        cv = self.cv = tk.Canvas(self, width=W, height=H, bg=BG, highlightthickness=0)
        cv.pack(fill="both", expand=True)
        draw_grid(cv)
        corners(cv)

        # --- Search bar ---
        self.city_entry = tk.Entry(
            cv, font=fnt(14), width=26, bg=PANEL, fg=TEXT, insertbackground=CYAN,
            relief="flat", highlightthickness=2, highlightbackground=LINE,
            highlightcolor=CYAN)
        cv.create_window(420, 62, window=self.city_entry)
        self.city_entry.focus()
        self.city_entry.bind("<Return>", lambda event: self.show_weather())

        search_btn = HUDButton(cv, "SEARCH", self.show_weather, width=150, height=40, size=12)
        cv.create_window(700, 62, window=search_btn)

        self.status = cv.create_text(W / 2, 112, text="", fill=DIM, font=fnt(11))

        # --- Place name ---
        self.place_ids = glow_text(cv, W / 2, 158, "ENTER CITY, STATE", 18, CYAN, GLOW)

        # --- Center rings ---
        self.rx, self.ry = W / 2, 365
        cv.create_oval(*box(self.rx, self.ry, 150), outline="#0f3050", width=2)
        self.ring_a = [cv.create_arc(*box(self.rx, self.ry, 185), start=b, extent=80,
                                     style="arc", outline=CYAN, width=3)
                       for b in (0, 120, 240)]
        self.ring_b = cv.create_arc(*box(self.rx, self.ry, 167), start=0, extent=300,
                                    style="arc", outline=MAGENTA, width=2, dash=(3, 7))
        self.pulse = cv.create_oval(*box(self.rx, self.ry, 150), outline=CYAN, width=1)

        cv.create_text(self.rx, 305, text=spaced("FAHRENHEIT"), fill=DIM, font=fnt(9, True))
        self.temp_ids = glow_text(cv, self.rx, 355, "--.-°F", 40, TEXT, GLOW)
        self.desc_label = cv.create_text(self.rx, 428, text="", fill=CYAN, font=fnt(13, True),
                                         width=240, justify="center")

        # --- Left panel: temperature ---
        hud_panel(cv, 50, 215, 320, 495, "TEMPERATURE")
        cv.create_text(185, 270, text=spaced("CELSIUS"), fill=DIM, font=fnt(9))
        self.celsius_ids = glow_text(cv, 185, 315, "--.-°C", 30, TEXT, GLOW)
        cv.create_text(70, 385, text=spaced("SCALE"), anchor="w", fill=DIM, font=fnt(9))
        cv.create_text(70, 430, text="-20°", anchor="w", fill=DIM, font=fnt(9))
        cv.create_text(300, 430, text="45°", anchor="e", fill=DIM, font=fnt(9))

        # --- Right panel: atmosphere ---
        hud_panel(cv, 780, 215, 1050, 495, "ATMOSPHERE")
        cv.create_text(800, 275, text=spaced("HUMIDITY"), anchor="w", fill=DIM, font=fnt(9))
        self.humidity_label = cv.create_text(1030, 275, text="--", anchor="e",
                                             fill=TEXT, font=fnt(14, True))
        cv.create_text(800, 365, text=spaced("WIND"), anchor="w", fill=DIM, font=fnt(9))
        self.wind_label = cv.create_text(1030, 365, text="--", anchor="e",
                                         fill=TEXT, font=fnt(14, True))
        cv.create_text(800, 440, text="0 mph", anchor="w", fill=DIM, font=fnt(9))
        cv.create_text(1030, 440, text="60 mph", anchor="e", fill=DIM, font=fnt(9))

        # Animated bars: name -> [fill item, x0, x1, y, shown, target]
        self.bars = {
            "temp": self._make_bar(70, 300, 405, AMBER),
            "humidity": self._make_bar(800, 1030, 305, CYAN),
            "wind": self._make_bar(800, 1030, 395, MAGENTA),
        }

        # --- Footer ---
        cv.create_line(50, 565, W - 50, 565, fill=LINE)

        self.anim = {"angle": 0.0, "phase": 0.0}
        self.animate()

    # ---------- Bars ----------
    def _make_bar(self, x0, x1, y, color):
        self.cv.create_rectangle(x0, y, x1, y + 10, fill=TRACK, outline="")
        fill = self.cv.create_rectangle(x0, y, x0, y + 10, fill=color, outline="")
        return [fill, x0, x1, y, 0.0, 0.0]

    def set_bar(self, name, fraction, color=None):
        bar = self.bars[name]
        bar[5] = max(0.0, min(1.0, fraction))
        if color:
            self.cv.itemconfig(bar[0], fill=color)

    # ---------- Animation ----------
    def animate(self):
        if self.winfo_ismapped():
            cv, a = self.cv, self.anim
            a["angle"] = (a["angle"] + 1.6) % 360
            a["phase"] = (a["phase"] + 0.012) % 1

            for item, base in zip(self.ring_a, (0, 120, 240)):
                cv.itemconfig(item, start=(base - a["angle"]) % 360)
            cv.itemconfig(self.ring_b, start=(a["angle"] * 0.6) % 360)

            p = a["phase"]
            cv.coords(self.pulse, *box(self.rx, self.ry, 150 + 40 * p))
            cv.itemconfig(self.pulse, outline=lerp_color(CYAN, BG, p))

            for bar in self.bars.values():
                bar[4] += (bar[5] - bar[4]) * 0.12
                cv.coords(bar[0], bar[1], bar[3], bar[1] + (bar[2] - bar[1]) * bar[4],
                          bar[3] + 10)
        self.after(33, self.animate)

    # ---------- Status line ----------
    def set_status(self, text, color=DIM):
        self.cv.itemconfig(self.status, text=text, fill=color)

    # ---------- Search ----------
    def show_weather(self):
        city = self.city_entry.get().strip()
        if not city:
            self.set_status("Please type a city name.", AMBER)
            return

        self.set_status("Searching...", AMBER)
        self.update_idletasks()

        try:
            name, w = fetch_weather(city)
        except ValueError as error:
            self.set_status(str(error), RED)
            return
        except (URLError, TimeoutError):
            self.set_status(
                "Could not reach the weather service. Check your internet connection.", RED)
            return

        celsius = w["temperature_2m"]
        fahrenheit = celsius * 9 / 5 + 32
        humidity = w["relative_humidity_2m"]
        wind = w["wind_speed_10m"]

        set_glow_text(self.cv, self.place_ids, name)
        set_glow_text(self.cv, self.temp_ids, f"{fahrenheit:.1f}°F")
        set_glow_text(self.cv, self.celsius_ids, f"{celsius:.1f}°C")
        self.cv.itemconfig(self.desc_label,
                           text=WEATHER_CODES.get(w["weather_code"], "Unknown conditions"))
        self.cv.itemconfig(self.humidity_label, text=f"{humidity}%")
        self.cv.itemconfig(self.wind_label, text=f"{wind} mph")

        temp_fraction = (celsius + 20) / 65  # -20°C .. 45°C
        self.set_bar("temp", temp_fraction, lerp_color("#00aaff", RED, temp_fraction))
        self.set_bar("humidity", humidity / 100)
        self.set_bar("wind", wind / 60)

        self.set_status(f"Updated {datetime.now().strftime('%I:%M %p')}", GREEN)


if __name__ == "__main__":
    WeatherApp().mainloop()