import sys
import tkinter as tk
from datetime import datetime

BG = "#0a0a0a"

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


def create_welcome_screen():

    root = tk.Tk()
    root.title("Car Welcome Screen")
    root.geometry("1100x710")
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

    def make_label(parent, text, size, color="white", bold=False, **options):
        font = ("Helvetica", size, "bold" if bold else "normal")
        return tk.Label(parent, text=text, font=font, fg=color, bg=BG, **options)

    # ---------- Frames ----------
    diagnostic_frame = tk.Frame(root, bg=BG)
    welcome_frame = tk.Frame(root, bg=BG)
    diagnostic_frame.pack(fill="both", expand=True)

    # ==================================================
    #                 SENSOR DIAGNOSTICS
    # ==================================================
    make_label(diagnostic_frame, "VEHICLE SYSTEM CHECK", 26, "#00aaff", True).pack(pady=(20, 5))
    make_label(diagnostic_frame, "Checking vehicle systems...", 13, "#aaaaaa").pack(pady=5)

    # Simulated sensor list
    sensors = [
        "Engine Temperature",
        "Oil Pressure",
        "Battery Voltage",
        "Tire Pressure",
        "Brake System",
        "Coolant Level",
    ]
    sensor_labels = {}

    sensor_container = tk.Frame(diagnostic_frame, bg=BG)
    sensor_container.pack(pady=10)

    for sensor in sensors:
        row = tk.Frame(sensor_container, bg=BG)
        row.pack(fill="x", pady=3)
        make_label(row, sensor, 13, width=25, anchor="w").pack(side="left")
        status = make_label(row, "CHECKING...", 12, "#ffaa00", True, width=15)
        status.pack(side="right")
        sensor_labels[sensor] = status

    # ---------- Progress Bar ----------
    progress = tk.Canvas(diagnostic_frame, width=400, height=12,
                         bg="#222222", highlightthickness=0)
    progress.pack(pady=12)
    progress_bar = progress.create_rectangle(0, 0, 0, 12, fill="#00aaff", outline="")

    diagnostic_status = make_label(diagnostic_frame, "Initializing diagnostics...", 12, "#aaaaaa")
    diagnostic_status.pack(pady=5)

    # ---------- Run Sensor Checks ----------
    current_sensor = 0

    def check_sensor():
        nonlocal current_sensor

        if current_sensor < len(sensors):
            # Simulated result only. Not connected to vehicle hardware.
            sensor_labels[sensors[current_sensor]].config(text="Complete", fg="#00ff88")
            current_sensor += 1
            progress.coords(progress_bar, 0, 0, 400 * current_sensor / len(sensors), 12)
            root.after(600, check_sensor)
        else:
            diagnostic_status.config(text="DIAGNOSTICS COMPLETE", fg="#00ff88")
            root.after(2000, show_welcome_screen)

    # ==================================================
    #          OTHER SCREENS (music, weather, fuel)
    # ==================================================
    screens = {}

    def go_back(page):
        page.pack_forget()
        welcome_frame.pack(fill="both", expand=True)

    def open_screen(name):
        welcome_frame.pack_forget()

        # Already built, so just show it again
        if name in screens:
            screens[name].pack(fill="both", expand=True)
            return

        page = tk.Frame(root, bg=BG)
        screens[name] = page
        tk.Button(page, text="< Back",
                  command=lambda: go_back(page)).pack(anchor="w", padx=8, pady=5)
        page.pack(fill="both", expand=True)

        global host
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
        diagnostic_frame.pack_forget()
        welcome_frame.pack(fill="both", expand=True)

        # ---------- Date and Time ----------
        datetime_label = make_label(welcome_frame, "", 14, "#00aaff")
        datetime_label.pack(pady=(15, 5))

        def update_datetime():
            datetime_label.config(
                text=datetime.now().strftime("%A, %B %d  •  %I:%M:%S %p"))
            root.after(1000, update_datetime)

        update_datetime()

        # ---------- Title and Message ----------
        make_label(welcome_frame, "Welcome Aboard", 30, "#888888").pack(pady=(10, 8))

        welcome_label = make_label(welcome_frame, "", 32, bold=True, justify="center")
        welcome_label.pack(expand=True)

        sub_label = make_label(
            welcome_frame,
            "Please Buckle Your Seatbelt\nIt Is Not Safe To Drive Without It",
            15, "#aaaaaa")
        sub_label.pack(pady=(0, 10))

        # ---------- Seatbelt Section ----------
        seatbelt_frame = tk.Frame(welcome_frame, bg=BG)
        seatbelt_frame.pack(pady=10)

        seatbelt_status = tk.BooleanVar(value=False)
        seatbelt_label = make_label(seatbelt_frame, "Seatbelt: OFF", 16, "#ff4444", True)
        seatbelt_label.pack(pady=(0, 8))

        def toggle_seatbelt():
            buckled = not seatbelt_status.get()
            seatbelt_status.set(buckled)

            if buckled:
                seatbelt_label.config(text="Seatbelt: ON", fg="#00ff88")
                seatbelt_btn.config(text="Unbuckle Seatbelt")
                sub_label.config(text="Seatbelt confirmed\nHave a safe journey")
            else:
                seatbelt_label.config(text="Seatbelt: OFF", fg="#ff4444")
                seatbelt_btn.config(text="Buckle Seatbelt")
                sub_label.config(
                    text="Please Buckle Your Seatbelt\nIt Is Not Safe To Drive Without It")

        seatbelt_btn = tk.Button(
            seatbelt_frame, text="Buckle Seatbelt", font=("Helvetica", 12),
            bg="#1a1a1a", fg="white", activebackground="#333333",
            activeforeground="white", relief="flat", padx=18, pady=6,
            command=toggle_seatbelt)
        seatbelt_btn.pack()

        # ---------- Music / Weather / Fuel Buttons ----------
        nav = tk.Frame(welcome_frame, bg=BG)
        nav.pack(pady=(10, 20))

        for name in ("Music", "Weather", "Fuel"):
            tk.Button(nav, text=name, font=("Helvetica", 14), width=12,
                      command=lambda n=name: open_screen(n)).pack(side="left", padx=8)

        # ---------- Typing Animation ----------
        def type_text(label, full_text, index=0, delay=60):
            if index <= len(full_text):
                label.config(text=full_text[:index])
                root.after(delay, type_text, label, full_text, index + 1, delay)

        type_text(welcome_label, f"{get_greeting()},\nDriver!", delay=70)

    # ---------- Start Diagnostics ----------
    root.after(1000, check_sensor)
    root.mainloop()

    # Stop the music when the window is closed
    if "music" in sys.modules:
        sys.modules["music"].stop_sound()


if __name__ == "__main__":
    create_welcome_screen()