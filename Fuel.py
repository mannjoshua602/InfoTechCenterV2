"""Car fuel screen with built-in GPS map.

Install once:  pip install tkintermapview
The map appears inside this window (no browser). It needs internet for map tiles.
"""
import json
import math
import tkinter as tk
import urllib.request

from tkintermapview import TkinterMapView

# ---------- Simulated car data ----------
FUEL_LEVEL = 76          # percent
MILES_REMAINING = 375
MPG = 24.5
VEHICLE = (41.8807, -87.6742)  # United Center, Chicago

# Simulated stations: name, latitude, longitude, price per gallon
STATIONS = [
    ("Shell - Western Avenue", 41.8812, -87.6861, 2.89),
    ("Shell - Van Buren Street", 41.8767, -87.6558, 2.95),
    ("Shell - Jackson Boulevard", 41.8779, -87.6524, 3.05),
]

BG = "#0f1c26"
PANEL = "#1b2a38"
CARD = "#243647"
BLUE = "#7dd3fc"
GREEN = "#4ade80"
RED = "#f87171"
GRAY = "#a7b4c0"


def miles_between(a, b):
    """Straight-line distance in miles between two (lat, lon) points."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * 3958.8 * math.asin(math.sqrt(h))


def label(parent, text, size=10, color="white", bold=False, pady=0):
    font = ("Helvetica", size, "bold" if bold else "normal")
    tk.Label(parent, text=text, font=font, fg=color,
             bg=parent["bg"]).pack(pady=pady)


def button(parent, text, command, color=BLUE):
    return tk.Button(parent, text=text, command=command, bg=color,
                     fg="#08131c", font=("Helvetica", 9, "bold"),
                     relief="flat", cursor="hand2", padx=12)


def draw_gauge(parent):
    gauge = tk.Canvas(parent, width=230, height=135, bg=PANEL,
                      highlightthickness=0)
    gauge.pack()
    cx, cy, r = 115, 115, 90
    box = (cx - r, cy - r, cx + r, cy + r)

    gauge.create_arc(box, start=0, extent=180, style="arc",
                     outline="#333333", width=12)
    # Fills from E (left) toward F (right)
    gauge.create_arc(box, start=180, extent=-180 * FUEL_LEVEL / 100,
                     style="arc", outline="#00aaff", width=12)

    # Gauge markings, red near empty
    for i in range(11):
        angle = math.radians(180 - i * 18)
        cos, sin = math.cos(angle), math.sin(angle)
        gauge.create_line(cx + 68 * cos, cy - 68 * sin,
                          cx + 80 * cos, cy - 80 * sin,
                          fill="#ff3333" if i < 3 else "white", width=2)

    for x, letter in ((cx - r, "E"), (cx + r, "F")):
        gauge.create_text(x, cy + 11, text=letter, fill="white",
                          font=("Helvetica", 12, "bold"))
    gauge.create_text(cx, 85, text=f"{FUEL_LEVEL}%", fill="white",
                      font=("Helvetica", 24, "bold"))
    gauge.create_text(cx, 113, text="FUEL LEVEL", fill="#888888",
                      font=("Helvetica", 9))


def get_route(start, end):
    """Ask the free OSRM service for a driving route (needs internet)."""
    url = ("https://router.project-osrm.org/route/v1/driving/"
           f"{start[1]},{start[0]};{end[1]},{end[0]}"
           "?overview=full&geometries=geojson")
    request = urllib.request.Request(url, headers={"User-Agent": "CarScreenProject"})
    with urllib.request.urlopen(request, timeout=8) as response:
        route = json.load(response)["routes"][0]
    points = [(lat, lon) for lon, lat in route["geometry"]["coordinates"]]
    return points, route["distance"] / 1609.34, route["duration"] / 60


def main():
    root = tk.Tk()
    root.title("InfoTechCenter Car Screen")
    root.geometry("1100x660")
    root.minsize(900, 660)
    root.configure(bg=BG)

    # ---------- Left panel ----------
    side = tk.Frame(root, bg=PANEL, width=240)
    side.pack(side="left", fill="y", padx=(0, 6))
    side.pack_propagate(False)

    # ---------- Right side: title, buttons, map ----------
    right = tk.Frame(root, bg=PANEL)
    right.pack(side="left", fill="both", expand=True)

    tk.Label(right, text="INFOTECHCENTER GPS NAVIGATION", fg=BLUE, bg=PANEL,
             font=("Helvetica", 13, "bold")).pack(anchor="w", padx=8, pady=8)

    # Packed before the map so the buttons never get cut off
    controls = tk.Frame(right, bg=PANEL)
    controls.pack(side="bottom", fill="x", padx=8, pady=8)

    route_info = tk.Label(right, text="Press a station to see the route",
                          fg="white", bg=PANEL, font=("Helvetica", 11, "bold"))
    route_info.pack(anchor="w", padx=8, pady=(0, 6))

    map_view = TkinterMapView(right, corner_radius=0)
    map_view.pack(fill="both", expand=True, padx=8)

    def center_on(position, zoom=15):
        map_view.set_position(*position)
        map_view.set_zoom(zoom)

    current_path = []  # holds the route line now on the map

    def clear_route():
        while current_path:
            current_path.pop().delete()
        route_info.config(text="Press a station to see the route")

    def show_route(name, spot):
        clear_route()
        route_info.config(text=f"Finding route to {name}...")
        root.update_idletasks()
        try:
            points, miles, minutes = get_route(VEHICLE, spot)
        except (OSError, KeyError, IndexError, ValueError):
            route_info.config(text="Could not get a route. Check your internet and try again.")
            return
        current_path.append(map_view.set_path(points, color="#2563eb", width=6))
        lats = [point[0] for point in points]
        lons = [point[1] for point in points]
        map_view.fit_bounding_box((max(lats) + 0.003, min(lons) - 0.003),
                                  (min(lats) - 0.003, max(lons) + 0.003))
        route_info.config(
            text=f"Route to {name}: {miles:.2f} miles, about {minutes:.0f} min")

    def return_to_vehicle():
        clear_route()
        center_on(VEHICLE)

    center_on(VEHICLE, 14)
    map_view.set_marker(*VEHICLE, text="YOUR VEHICLE - UNITED CENTER")

    button(controls, "RETURN TO VEHICLE",
           return_to_vehicle).pack(side="left", padx=(0, 6))
    button(controls, "ZOOM IN",
           lambda: map_view.set_zoom(map_view.zoom + 1),
           GREEN).pack(side="left", padx=6)
    button(controls, "ZOOM OUT",
           lambda: map_view.set_zoom(map_view.zoom - 1),
           "#facc15").pack(side="left", padx=6)

    # ---------- Fuel information ----------
    label(side, "FUEL STATUS", 14, "#00aaff", True, (10, 2))
    draw_gauge(side)
    label(side, f"{MPG} MPG", 12, "#00aaff", True)
    label(side, f"{MILES_REMAINING} Miles To Empty", 12, bold=True)
    if FUEL_LEVEL <= 20:
        label(side, "LOW FUEL - PLEASE REFUEL", 9, "#ff3333", True)
    else:
        label(side, "FUEL LEVEL NORMAL", 9, "#00cc66", True)
    label(side, "SIMULATED VEHICLE LOCATION", 10, BLUE, True, (10, 2))
    label(side, "United Center\nChicago, Illinois")
    label(side, "NEARBY GAS STATIONS", 11, bold=True, pady=(10, 2))

    # ---------- Stations ----------
    for name, lat, lon, price in STATIONS:
        map_view.set_marker(
            lat, lon, text=f"{name}\n${price:.2f}/gallon",
            command=lambda marker, n=name, spot=(lat, lon): show_route(n, spot))

        card = tk.Frame(side, bg=CARD, padx=8, pady=5)
        card.pack(fill="x", padx=8, pady=3)
        tk.Label(card, text=name, fg="white", bg=CARD,
                 font=("Helvetica", 9, "bold")).pack(anchor="w")
        distance = miles_between(VEHICLE, (lat, lon))
        tk.Label(card, text=f"{distance:.2f} miles away  |  ${price:.2f}/gal",
                 fg=GREEN, bg=CARD, font=("Helvetica", 8)).pack(anchor="w")
        # n and spot remember this station for this button
        button(card, "SHOW ROUTE",
               lambda n=name, spot=(lat, lon): show_route(n, spot)).pack(fill="x", pady=(3, 0))

    root.mainloop()


if __name__ == "__main__":
    main()