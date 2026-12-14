
import tkinter as tk
from tkinter import filedialog
import os

def create_music_screen():
    root = tk.Tk()
    root.title("Car Music System")
    root.geometry("1000x600")
    root.configure(bg="#0a0a0a")
    root.resizable(False, False)

    playlist = []
    current_track = -1

    BLUE = "#00aaff"
    WHITE = "#ffffff"
    GREY = "#888888"
    BG = "#0a0a0a"
    PANEL = "#151515"

    # HEADER
    header = tk.Frame(root, bg=BG)
    header.pack(fill="x", padx=35, pady=20)

    tk.Label(
        header,
        text="MUSIC",
        font=("Helvetica", 27, "bold"),
        fg=BLUE,
        bg=BG
    ).pack(side="left")

    tk.Label(
        header,
        text="CAR ENTERTAINMENT SYSTEM",
        font=("Helvetica", 11),
        fg=GREY,
        bg=BG
    ).pack(side="right")

    # MAIN AREA
    main = tk.Frame(root, bg=BG)
    main.pack(fill="both", expand=True, padx=30)

    # NOW PLAYING
    left = tk.Frame(main, bg=PANEL)
    left.pack(side="left", fill="both", expand=True, padx=(0, 12))

    tk.Label(
        left,
        text="NOW PLAYING",
        font=("Helvetica", 13, "bold"),
        fg=BLUE,
        bg=PANEL
    ).pack(pady=25)

    artwork = tk.Canvas(
        left,
        width=180,
        height=150,
        bg="#101820",
        highlightthickness=0
    )
    artwork.pack()

    artwork.create_oval(
        35, 10, 145, 120,
        outline=BLUE,
        width=3
    )

    artwork.create_text(
        90, 65,
        text="♪",
        fill=BLUE,
        font=("Helvetica", 55)
    )

    song_title = tk.Label(
        left,
        text="No Song Selected",
        font=("Helvetica", 20, "bold"),
        fg=WHITE,
        bg=PANEL
    )
    song_title.pack(pady=(20, 5))

    artist_name = tk.Label(
        left,
        text="Choose music to begin",
        font=("Helvetica", 11),
        fg=GREY,
        bg=PANEL
    )
    artist_name.pack()

    # PROGRESS BAR
    progress = tk.Scale(
        left,
        from_=0,
        to=100,
        orient="horizontal",
        showvalue=False,
        length=450,
        bg=PANEL,
        fg=BLUE,
        troughcolor="#333333",
        highlightthickness=0
    )
    progress.pack(pady=25)

    # MUSIC CONTROLS
    controls = tk.Frame(left, bg=PANEL)
    controls.pack(pady=15)

    def select_song(index):
        nonlocal current_track

        if not playlist:
            return

        current_track = index % len(playlist)

        song = playlist[current_track]

        song_title.config(
            text=os.path.splitext(os.path.basename(song))[0]
        )

        artist_name.config(text="Local Music")

        song_list.selection_clear(0, tk.END)
        song_list.selection_set(current_track)

    def previous_song():
        if playlist:
            select_song(current_track - 1)

    def next_song():
        if playlist:
            select_song(current_track + 1)

    def play_pause():
        if not playlist:
            add_music()
        elif current_track == -1:
            select_song(0)

        play_button.config(text="Ⅱ")

    def add_music():
        files = filedialog.askopenfilenames(
            title="Choose Music",
            filetypes=[
                ("Music Files", "*.mp3 *.wav *.ogg"),
                ("All Files", "*.*")
            ]
        )

        for file in files:
            if file not in playlist:
                playlist.append(file)
                song_list.insert(
                    tk.END,
                    os.path.basename(file)
                )

        if current_track == -1 and playlist:
            select_song(0)

    tk.Button(
        controls,
        text="|◀",
        command=previous_song,
        font=("Helvetica", 18),
        fg=WHITE,
        bg=PANEL,
        relief="flat",
        width=5
    ).pack(side="left", padx=8)

    play_button = tk.Button(
        controls,
        text="▶",
        command=play_pause,
        font=("Helvetica", 23, "bold"),
        fg=BLUE,
        bg="#252525",
        relief="flat",
        width=5
    )
    play_button.pack(side="left", padx=8)

    tk.Button(
        controls,
        text="▶|",
        command=next_song,
        font=("Helvetica", 18),
        fg=WHITE,
        bg=PANEL,
        relief="flat",
        width=5
    ).pack(side="left", padx=8)

    # PLAYLIST
    right = tk.Frame(main, bg=PANEL, width=330)
    right.pack(side="right", fill="both", padx=(12, 0))
    right.pack_propagate(False)

    tk.Label(
        right,
        text="YOUR PLAYLIST",
        font=("Helvetica", 15, "bold"),
        fg=BLUE,
        bg=PANEL
    ).pack(pady=20)

    song_list = tk.Listbox(
        right,
        bg="#101010",
        fg=WHITE,
        selectbackground="#004d75",
        font=("Helvetica", 10),
        borderwidth=0,
        highlightthickness=0
    )
    song_list.pack(
        fill="both",
        expand=True,
        padx=15,
        pady=5
    )

    song_list.bind(
        "<<ListboxSelect>>",
        lambda event: select_song(song_list.curselection()[0])
        if song_list.curselection() else None
    )

    tk.Button(
        right,
        text="+  ADD MUSIC",
        command=add_music,
        font=("Helvetica", 11, "bold"),
        fg=BLUE,
        bg="#252525",
        relief="flat"
    ).pack(fill="x", padx=15, pady=15, ipady=10)

    # VOLUME
    bottom = tk.Frame(root, bg=BG)
    bottom.pack(fill="x", padx=35, pady=15)

    tk.Label(
        bottom,
        text="VOLUME",
        fg=GREY,
        bg=BG
    ).pack(side="left")

    volume = tk.Scale(
        bottom,
        from_=0,
        to=100,
        orient="horizontal",
        bg=BG,
        fg=BLUE,
        troughcolor="#333333",
        highlightthickness=0,
        length=200
    )
    volume.set(50)
    volume.pack(side="left", padx=10)

    tk.Label(
        bottom,
        text="AUDIO SYSTEM",
        fg=GREY,
        bg=BG
    ).pack(side="right")

    root.mainloop()


create_music_screen()
