"""
CAR FUEL SCREEN WITH BUILT-IN GPS MAP
-------------------------------------
Futuristic neon HUD design with the original working map setup.

Install:
    pip install tkintermapview

The map uses TkinterMapView's default OpenStreetMap tiles, as in the
older working version. Internet access is required for map tiles and routes.
"""

import json
import math
import tkinter as tk
import urllib.error
import urllib.request
from tkinter import font as tkfont

from tkintermapview import TkinterMapView


# ---------- Simulated car data ----------
FUEL_LEVEL = 76
MILES_REMAINING = 375
MPG = 24.5
VEHICLE = (41.8807, -87.6742)  # United Center, Chicago

STATIONS = [
    ("Shell - Western Avenue", 41.8812, -87.6861, 2.89),
    ("Shell - Van Buren Street", 41.8767, -87.6558, 2.95),
    ("Shell - Jackson Boulevard", 41.8779, -87.6524, 3.05),
]


# ---------- HUD style ----------
BG = "#050a14"
PANEL = "#08121f"
CARD = "#0b1b2c"
PANEL_HOVER = "#0f3556"
CYAN = "#00e5ff"
GLOW = "#064a5c"
GREEN = "#00ff9c"
AMBER = "#ffb300"
AMBER_GLOW = "#4a3000"
RED = "#ff3355"
TEXT = "#d8f6ff"
DIM = "#5b7088"
LINE = "#12486b"
TRACK = "#0d2036"

W, H = 1100, 640
FONT = "Courier"


def miles_between(a, b):
    """Straight-line distance in miles between two (lat, lon) points."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * 3958.8 * math.asin(math.sqrt(h))


def get_route(start, end):
    """Get a driving route from the free OSRM routing service."""
    url = (
        "https://router.project-osrm.org/route/v1/driving/"
        f"{start[1]},{start[0]};{end[1]},{end[0]}"
        "?overview=full&geometries=geojson"
    )
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "CarScreenProject/1.0"}
    )

    with urllib.request.urlopen(request, timeout=15) as response:
        data = json.load(response)

    if not data.get("routes"):
        raise ValueError("No route was returned by the routing service.")

    route = data["routes"][0]
    points = [
        (lat, lon)
        for lon, lat in route["geometry"]["coordinates"]
    ]

    if not points:
        raise ValueError("The route did not contain map coordinates.")

    return (
        points,
        route["distance"] / 1609.34,
        route["duration"] / 60
    )


# ---------- Drawing helpers ----------
def pick_font(widget):
    available = set(tkfont.families(widget))
    for name in (
        "Bahnschrift", "Consolas", "Menlo",
        "DejaVu Sans Mono", "Courier New"
    ):
        if name in available:
            return name
    return "Courier"


def fnt(size, bold=False):
    return (FONT, size, "bold" if bold else "normal")


def spaced(text):
    return "   ".join(" ".join(word) for word in text.split())


def box(cx, cy, radius):
    return (
        cx - radius, cy - radius,
        cx + radius, cy + radius
    )


def draw_grid(cv, step=44, color="#0b1628"):
    for x in range(0, W, step):
        cv.create_line(x, 0, x, H, fill=color)
    for y in range(0, H, step):
        cv.create_line(0, y, W, y, fill=color)


def corners(cv, margin=18, length=36, color=CYAN):
    for sx, x in ((1, margin), (-1, W - margin)):
        for sy, y in ((1, margin), (-1, H - margin)):
            cv.create_line(
                x, y, x + sx * length, y,
                fill=color, width=2
            )
            cv.create_line(
                x, y, x, y + sy * length,
                fill=color, width=2
            )


def glow_text(cv, x, y, text, size, color, glow,
              bold=True, **options):
    ids = []
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        ids.append(
            cv.create_text(
                x + dx, y + dy,
                text=text, fill=glow,
                font=fnt(size, bold), **options
            )
        )
    ids.append(
        cv.create_text(
            x, y, text=text, fill=color,
            font=fnt(size, bold), **options
        )
    )
    return ids


def hud_panel(cv, x0, y0, x1, y1, title, cut=16):
    cv.create_polygon(
        x0 + cut, y0,
        x1, y0,
        x1, y1 - cut,
        x1 - cut, y1,
        x0, y1,
        x0, y0 + cut,
        fill=PANEL, outline=LINE, width=2
    )
    cv.create_text(
        x0 + 20, y0 + 20,
        text=spaced(title), anchor="w",
        fill=CYAN, font=fnt(10, True)
    )
    cv.create_line(
        x0 + 16, y0 + 38,
        x1 - 16, y0 + 38,
        fill=LINE
    )


class HUDButton(tk.Canvas):
    """Chamfered neon button with hover styling."""

    def __init__(
        self, parent, text, command,
        width=190, height=50, size=13,
        color=CYAN, bg=PANEL
    ):
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=bg,
            highlightthickness=0,
            cursor="hand2"
        )

        self.command = command
        self.color = color
        self.base_fill = bg

        c = 10
        w = width - 2
        h = height - 2

        self.shape = self.create_polygon(
            c + 1, 1,
            w, 1,
            w, h - c,
            w - c, h,
            1, h,
            1, c + 1,
            fill=bg,
            outline=color,
            width=2
        )

        self.label = self.create_text(
            width / 2, height / 2,
            text=text,
            fill=TEXT,
            font=fnt(size, True)
        )

        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", self._click)

    def set_text(self, text):
        self.itemconfig(self.label, text=text)

    def _enter(self, _event):
        self.itemconfig(
            self.shape,
            fill=PANEL_HOVER,
            outline=TEXT
        )

    def _leave(self, _event):
        self.itemconfig(
            self.shape,
            fill=self.base_fill,
            outline=self.color
        )

    def _click(self, _event):
        self.command()


def draw_gauge(cv, cx, cy, radius=90):
    """Half-circle fuel gauge, filling from E toward F."""
    fill_color = RED if FUEL_LEVEL <= 20 else CYAN
    glow_color = "#4a0a18" if FUEL_LEVEL <= 20 else "#072d3d"

    cv.create_arc(
        box(cx, cy, radius),
        start=0, extent=180,
        style="arc", outline=TRACK, width=14
    )
    cv.create_arc(
        box(cx, cy, radius + 14),
        start=0, extent=180,
        style="arc", outline="#0f3050", width=1
    )
    cv.create_arc(
        box(cx, cy, radius),
        start=180,
        extent=-180 * FUEL_LEVEL / 100,
        style="arc", outline=glow_color, width=28
    )
    cv.create_arc(
        box(cx, cy, radius),
        start=180,
        extent=-180 * FUEL_LEVEL / 100,
        style="arc", outline=fill_color, width=14
    )

    for i in range(11):
        angle = math.radians(180 - i * 18)
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)

        cv.create_line(
            cx + 68 * cos_a,
            cy - 68 * sin_a,
            cx + 80 * cos_a,
            cy - 80 * sin_a,
            fill=RED if i < 3 else "#7aa0b8",
            width=2
        )

    for x, letter in ((cx - radius, "E"), (cx + radius, "F")):
        cv.create_text(
            x, cy + 16,
            text=letter,
            fill=TEXT,
            font=fnt(12, True)
        )

    glow_text(
        cv, cx, cy - 30,
        f"{FUEL_LEVEL}%", 26,
        TEXT, GLOW
    )
    cv.create_text(
        cx, cy - 2,
        text=spaced("FUEL LEVEL"),
        fill=DIM,
        font=fnt(8)
    )

    return cv.create_arc(
        box(cx, cy, radius + 14),
        start=80, extent=20,
        style="arc", outline=CYAN, width=3
    )


def main():
    global FONT

    root = tk.Tk()
    FONT = pick_font(root)

    root.title("InfoTechCenter Car Screen")
    root.geometry("1100x660")
    root.resizable(False, False)
    root.configure(bg=BG)

    # Main HUD canvas.
    cv = tk.Canvas(
        root,
        width=W,
        height=H,
        bg=BG,
        highlightthickness=0
    )
    cv.pack(fill="both", expand=True)

    draw_grid(cv)
    corners(cv)

    # ---------- Left: fuel information ----------
    hud_panel(cv, 40, 30, 340, 335, "FUEL STATUS")

    gx, gy = 190, 190
    scanner = draw_gauge(cv, gx, gy)

    cv.create_text(
        gx, 232,
        text=f"{MPG} MPG",
        fill=CYAN,
        font=fnt(14, True)
    )
    cv.create_text(
        gx, 257,
        text=f"{MILES_REMAINING} Miles To Empty",
        fill=TEXT,
        font=fnt(12, True)
    )

    if FUEL_LEVEL <= 20:
        cv.create_text(
            gx, 281,
            text="LOW FUEL - PLEASE REFUEL",
            fill=RED,
            font=fnt(10, True)
        )
    else:
        cv.create_text(
            gx, 281,
            text="FUEL LEVEL NORMAL",
            fill=GREEN,
            font=fnt(10, True)
        )

    cv.create_text(
        gx, 303,
        text="SIMULATED VEHICLE LOCATION",
        fill=DIM,
        font=fnt(9, True)
    )
    cv.create_text(
        gx, 321,
        text="United Center, Chicago, Illinois",
        fill=TEXT,
        font=fnt(10)
    )

    # ---------- Right: GPS navigation ----------
    hud_panel(
        cv, 360, 30, 1060, 612,
        "INFOTECHCENTER GPS NAVIGATION"
    )

    gps_led = cv.create_oval(
        1026, 45, 1036, 55,
        fill=GREEN, outline=""
    )
    cv.create_text(
        1018, 50,
        text="GPS ACTIVE",
        anchor="e",
        fill=GREEN,
        font=fnt(9, True)
    )

    route_text = cv.create_text(
        380, 88,
        text="Press a station to see the route",
        anchor="w",
        fill=TEXT,
        font=fnt(11, True)
    )

    def set_route_info(message, color=TEXT):
        cv.itemconfig(
            route_text,
            text=message,
            fill=color
        )

    # Map border and corner accents.
    cv.create_rectangle(
        378, 104, 1042, 538,
        outline=LINE,
        width=2
    )

    for sx, x in ((1, 378), (-1, 1042)):
        for sy, y in ((1, 104), (-1, 538)):
            cv.create_line(
                x, y, x + sx * 22, y,
                fill=CYAN, width=3
            )
            cv.create_line(
                x, y, x, y + sy * 22,
                fill=CYAN, width=3
            )

    # IMPORTANT MAP FIX:
    # The old working version used TkinterMapView with its default
    # OpenStreetMap tile server. This version does the same.
    #
    # The map is placed as a direct child of the root window instead
    # of embedding it as a Canvas window item. This avoids Canvas
    # stacking/overlap problems with the map widget.
    map_view = TkinterMapView(
        root,
        width=660,
        height=430,
        corner_radius=0
    )
    map_view.place(
        x=380,
        y=106,
        width=660,
        height=430
    )
    map_view.lift()

    # Keep the map visible above the background HUD canvas.
    # The canvas is behind it; map controls are outside its area.
    cv.tag_raise(route_text)
    cv.tag_raise(gps_led)

    attribution = (
        "Map data: OpenStreetMap contributors"
    )
    cv.create_text(
        1040, 575,
        text=attribution,
        anchor="e",
        fill=DIM,
        font=fnt(8)
    )

    def center_on(position, zoom=15):
        map_view.set_position(*position)
        map_view.set_zoom(zoom)

    current_path = []

    def clear_route():
        while current_path:
            path = current_path.pop()
            try:
                path.delete()
            except (AttributeError, tk.TclError):
                pass

        set_route_info("Press a station to see the route")

    def show_route(name, spot):
        clear_route()
        set_route_info(
            f"Finding route to {name}...",
            AMBER
        )
        root.update_idletasks()

        try:
            points, miles, minutes = get_route(VEHICLE, spot)

        except (
            OSError,
            urllib.error.URLError,
            json.JSONDecodeError,
            KeyError,
            IndexError,
            ValueError,
            TypeError
        ) as error:
            print("Route error:", error)
            set_route_info(
                "Could not get route. Check internet and try again.",
                RED
            )
            return

        try:
            path = map_view.set_path(
                points,
                color=CYAN,
                width=6
            )
            current_path.append(path)

            lats = [point[0] for point in points]
            lons = [point[1] for point in points]

            map_view.fit_bounding_box(
                (
                    max(lats) + 0.003,
                    min(lons) - 0.003
                ),
                (
                    min(lats) - 0.003,
                    max(lons) + 0.003
                )
            )

            set_route_info(
                f"Route to {name}: {miles:.2f} miles, "
                f"about {minutes:.0f} min",
                GREEN
            )

        except (AttributeError, tk.TclError, ValueError) as error:
            print("Map drawing error:", error)
            set_route_info(
                "Route found, but could not draw it on the map.",
                RED
            )

    def return_to_vehicle():
        clear_route()
        center_on(VEHICLE, 14)

    # Initial map position and vehicle marker.
    center_on(VEHICLE, 14)

    map_view.set_marker(
        *VEHICLE,
        text="YOUR VEHICLE - UNITED CENTER",
        text_color=CYAN,
        font=fnt(10, True),
        marker_color_circle=CYAN,
        marker_color_outside="#0f3556"
    )

    # ---------- Map controls ----------
    controls = (
        (
            "RETURN TO VEHICLE",
            return_to_vehicle,
            CYAN,
            220,
            490
        ),
        (
            "ZOOM IN",
            lambda: map_view.set_zoom(map_view.zoom + 1),
            GREEN,
            140,
            690
        ),
        (
            "ZOOM OUT",
            lambda: map_view.set_zoom(map_view.zoom - 1),
            AMBER,
            140,
            850
        ),
    )

    for text, command, color, width, x in controls:
        btn = HUDButton(
            cv,
            text,
            command,
            width=width,
            height=40,
            size=11,
            color=color
        )
        cv.create_window(
            x, 575,
            window=btn
        )

    # ---------- Left: nearby gas stations ----------
    hud_panel(
        cv, 40, 348, 340, 612,
        "NEARBY GAS STATIONS"
    )

    for k, (name, lat, lon, price) in enumerate(STATIONS):
        map_view.set_marker(
            lat,
            lon,
            text=f"{name}\n${price:.2f}/gallon",
            text_color=AMBER,
            font=fnt(9, True),
            marker_color_circle=AMBER,
            marker_color_outside=AMBER_GLOW,
            command=lambda marker, n=name, spot=(lat, lon):
                show_route(n, spot)
        )

        y = 394 + k * 66

        cv.create_polygon(
            66, y,
            326, y,
            326, y + 46,
            312, y + 60,
            54, y + 60,
            54, y + 12,
            fill=CARD,
            outline=LINE,
            width=2
        )

        cv.create_text(
            68, y + 15,
            text=name,
            anchor="w",
            fill=TEXT,
            font=fnt(9, True)
        )

        distance = miles_between(
            VEHICLE,
            (lat, lon)
        )

        cv.create_text(
            68, y + 41,
            text=f"{distance:.2f} mi | ${price:.2f}/gal",
            anchor="w",
            fill=GREEN,
            font=fnt(9)
        )

        route_btn = HUDButton(
            cv,
            "SHOW ROUTE",
            lambda n=name, spot=(lat, lon):
                show_route(n, spot),
            width=104,
            height=30,
            size=9,
            bg=CARD
        )

        cv.create_window(
            266, y + 40,
            window=route_btn
        )

    # Raise the map after creating the HUD elements, so it stays
    # above the canvas background. Buttons are positioned outside it.
    map_view.lift()

    # ---------- HUD animation ----------
    anim = {"t": 0}

    def animate():
        if not root.winfo_exists():
            return

        if root.winfo_ismapped():
            anim["t"] += 1
            t = anim["t"]

            cv.itemconfig(
                scanner,
                start=80 + 80 * math.sin(t * 0.04)
            )
            cv.itemconfig(
                gps_led,
                fill=GREEN if (t // 15) % 2 == 0 else "#0a4a2f"
            )

        root.after(33, animate)

    animate()
    root.mainloop()


if __name__ == "__main__":
    main()
