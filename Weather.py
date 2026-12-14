"""
Weather App
-----------
Opens a window where you can type a city and see its current weather.
Uses the free Open-Meteo API (no API key needed).

Run with:  python weather_app.py
Requires:  Python 3.8+ (tkinter is included with most Python installs)
"""

import json
import tkinter as tk
from tkinter import messagebox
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


class WeatherApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Weather")
        self.geometry("1100x660")
        self.resizable(False, False)
        self.configure(bg="#1e3a5f")

        # --- Search bar ---
        top = tk.Frame(self, bg="#1e3a5f")
        top.pack(pady=15)

        self.city_entry = tk.Entry(top, font=("Helvetica", 14), width=18)
        self.city_entry.pack(side=tk.LEFT, padx=5)
        self.city_entry.focus()
        self.city_entry.bind("<Return>", lambda event: self.show_weather())

        tk.Button(top, text="Search", command=self.show_weather).pack(side=tk.LEFT)

        # --- Result labels ---
        self.place_label = tk.Label(self, text="Enter City, State", font=("Helvetica", 16, "bold"),
                                    bg="#1e3a5f", fg="white")
        self.place_label.pack(pady=10)

        self.temp_label = tk.Label(self, text="", font=("Helvetica", 40), bg="#1e3a5f", fg="white")
        self.temp_label.pack()

        self.desc_label = tk.Label(self, text="", font=("Helvetica", 14), bg="#1e3a5f", fg="#cfe3ff")
        self.desc_label.pack(pady=5)

        self.details_label = tk.Label(self, text="", font=("Helvetica", 11), bg="#1e3a5f", fg="#cfe3ff")
        self.details_label.pack(pady=10)

    def show_weather(self):
        city = self.city_entry.get().strip()
        if not city:
            messagebox.showwarning("Missing city", "Please type a city name.")
            return

        try:
            name, w = fetch_weather(city)
        except ValueError as error:
            messagebox.showerror("Not found", str(error))
            return
        except (URLError, TimeoutError):
            messagebox.showerror("Network error", "Could not reach the weather service. Check your internet connection.")
            return

        celsius = w["temperature_2m"]
        fahrenheit = celsius * 9 / 5 + 32

        self.place_label.config(text=name)
        self.temp_label.config(text=f"{fahrenheit:.1f}°F")
        self.desc_label.config(text=WEATHER_CODES.get(w["weather_code"], "Unknown conditions"))
        self.details_label.config(
            text=f"{celsius:.1f}°C   |   Humidity: {w['relative_humidity_2m']}%   |   Wind: {w['wind_speed_10m']} mph"
        )


if __name__ == "__main__":
    WeatherApp().mainloop()