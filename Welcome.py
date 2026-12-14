
import tkinter as tk
from datetime import datetime


def create_welcome_screen():

    root = tk.Tk()
    root.title("Car Welcome Screen")
    root.geometry("1100x660")
    root.configure(bg="#0a0a0a")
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
    diagnostic_frame = tk.Frame(root, bg="#0a0a0a")
    welcome_frame = tk.Frame(root, bg="#0a0a0a")

    diagnostic_frame.pack(fill="both", expand=True)

    # ==================================================
    #                 SENSOR DIAGNOSTICS
    # ==================================================

    tk.Label(
        diagnostic_frame,
        text="VEHICLE SYSTEM CHECK",
        font=("Helvetica", 26, "bold"),
        fg="#00aaff",
        bg="#0a0a0a"
    ).pack(pady=(20, 5))

    tk.Label(
        diagnostic_frame,
        text="Checking vehicle systems...",
        font=("Helvetica", 13),
        fg="#aaaaaa",
        bg="#0a0a0a"
    ).pack(pady=5)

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

    sensor_container = tk.Frame(
        diagnostic_frame,
        bg="#0a0a0a"
    )
    sensor_container.pack(pady=10)

    # Create sensor rows
    for sensor in sensors:

        row = tk.Frame(
            sensor_container,
            bg="#0a0a0a"
        )
        row.pack(fill="x", pady=3)

        tk.Label(
            row,
            text=sensor,
            font=("Helvetica", 13),
            fg="white",
            bg="#0a0a0a",
            width=25,
            anchor="w"
        ).pack(side="left")

        status = tk.Label(
            row,
            text="CHECKING...",
            font=("Helvetica", 12, "bold"),
            fg="#ffaa00",
            bg="#0a0a0a",
            width=15
        )
        status.pack(side="right")

        sensor_labels[sensor] = status

    # ---------- Progress Bar ----------
    progress = tk.Canvas(
        diagnostic_frame,
        width=400,
        height=12,
        bg="#222222",
        highlightthickness=0
    )
    progress.pack(pady=12)

    progress_bar = progress.create_rectangle(
        0, 0, 0, 12,
        fill="#00aaff",
        outline=""
    )

    diagnostic_status = tk.Label(
        diagnostic_frame,
        text="Initializing diagnostics...",
        font=("Helvetica", 12),
        fg="#aaaaaa",
        bg="#0a0a0a"
    )
    diagnostic_status.pack(pady=5)

    # ---------- Run Sensor Checks ----------
    current_sensor = 0

    def check_sensor():

        nonlocal current_sensor

        if current_sensor < len(sensors):

            sensor = sensors[current_sensor]

            # Simulated result only.
            # Not connected to actual vehicle hardware.
            result = "Complete"

            sensor_labels[sensor].config(
                text=result,
                fg="#00ff88"
            )

            current_sensor += 1

            progress.coords(
                progress_bar,
                0,
                0,
                400 * current_sensor / len(sensors),
                12
            )

            root.after(600, check_sensor)

        else:

            diagnostic_status.config(
                text="DIAGNOSTICS COMPLETE",
                fg="#00ff88"
            )

            # Automatically switch screens
            root.after(2000, show_welcome_screen)

    # ==================================================
    #                    WELCOME SCREEN
    # ==================================================

    def show_welcome_screen():

        diagnostic_frame.pack_forget()
        welcome_frame.pack(fill="both", expand=True)

        greeting = get_greeting()

        # ---------- Date and Time ----------
        datetime_label = tk.Label(
            welcome_frame,
            text="",
            font=("Helvetica", 14),
            fg="#00aaff",
            bg="#0a0a0a"
        )
        datetime_label.pack(pady=(15, 5))

        def update_datetime():

            now = datetime.now()

            datetime_label.config(
                text=now.strftime(
                    "%A, %B %d  •  %I:%M:%S %p"
                )
            )

            root.after(1000, update_datetime)

        update_datetime()

        # ---------- Title ----------
        title = tk.Label(
            welcome_frame,
            text="Welcome Aboard",
            font=("Helvetica", 30),
            fg="#888888",
            bg="#0a0a0a"
        )
        title.pack(pady=(10, 8))

        # ---------- Welcome Message ----------
        welcome_label = tk.Label(
            welcome_frame,
            text="",
            font=("Helvetica", 32, "bold"),
            fg="#ffffff",
            bg="#0a0a0a",
            justify="center"
        )
        welcome_label.pack(expand=True)

        sub_label = tk.Label(
            welcome_frame,
            text="",
            font=("Helvetica", 15),
            fg="#aaaaaa",
            bg="#0a0a0a"
        )
        sub_label.pack(pady=(0, 10))

        # ---------- Seatbelt Section ----------
        seatbelt_frame = tk.Frame(
            welcome_frame,
            bg="#0a0a0a"
        )
        seatbelt_frame.pack(pady=10)

        seatbelt_status = tk.BooleanVar(value=False)

        seatbelt_label = tk.Label(
            seatbelt_frame,
            text="Seatbelt: OFF",
            font=("Helvetica", 16, "bold"),
            fg="#ff4444",
            bg="#0a0a0a"
        )
        seatbelt_label.pack(pady=(0, 8))

        # ---------- Seatbelt Button ----------
        def toggle_seatbelt():

            if seatbelt_status.get():

                seatbelt_status.set(False)

                seatbelt_label.config(
                    text="Seatbelt: OFF",
                    fg="#ff4444"
                )

                seatbelt_btn.config(
                    text="Buckle Seatbelt"
                )

                sub_label.config(
                    text="Please Bluckle Your Seatbelt\n It Is Not Safe To Drive Without It"
                )

            else:

                seatbelt_status.set(True)

                seatbelt_label.config(
                    text="Seatbelt: ON",
                    fg="#00ff88"
                )

                seatbelt_btn.config(
                    text="Unbuckle Seatbelt"
                )

                sub_label.config(
                    text="Seatbelt confirmed\nHave a safe journey"
                )

        seatbelt_btn = tk.Button(
            seatbelt_frame,
            text="Buckle Seatbelt",
            font=("Helvetica", 12),
            bg="#1a1a1a",
            fg="white",
            activebackground="#333333",
            activeforeground="white",
            relief="flat",
            padx=18,
            pady=6,
            command=toggle_seatbelt
        )
        seatbelt_btn.pack()

        # ---------- Typing Animation ----------
        def type_text(label, full_text, index=0, delay=60):

            if index <= len(full_text):

                label.config(
                    text=full_text[:index]
                )

                root.after(
                    delay,
                    type_text,
                    label,
                    full_text,
                    index + 1,
                    delay
                )

        main_message = f"{greeting},\nDriver!"

        type_text(
            welcome_label,
            main_message,
            delay=70
        )

        sub_label.config(
            text="Please Bluckle Your Seatbelt\n It Is Not Safe To Drive Without It"
        )

    # ---------- Start Diagnostics ----------
    root.after(1000, check_sensor)

    root.mainloop()


if __name__ == "__main__":
    create_welcome_screen()