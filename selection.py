"""Interactive board selection on the primary display."""


def square(start, end):
    x, y = start
    size = min(end[0] - x, end[1] - y)
    if size < 128:
        raise ValueError("Drag from top left to bottom right across the entire board.")
    return x, y, x + size, y + size


def select_board():
    import tkinter as tk

    root = tk.Tk()
    root.overrideredirect(True)
    root.geometry(f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}+0+0")
    root.attributes("-topmost", True)
    root.attributes("-alpha", 0.38)
    canvas = tk.Canvas(root, bg="black", cursor="crosshair", highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    canvas.create_text(24, 36, anchor="w", fill="white", font=("Helvetica", 20),
                       text="Drag across the board from top left to bottom right. Esc cancels.")
    start = None
    region = None

    def press(event):
        nonlocal start
        start = event.x_root, event.y_root

    def drag(event):
        canvas.delete("grid")
        if start is None:
            return
        try:
            x, y, right, bottom = square(start, (event.x_root, event.y_root))
        except ValueError:
            return
        for i in range(9):
            offset = (right - x) * i / 8
            canvas.create_line(x + offset, y, x + offset, bottom,
                               fill="cyan", width=2, tags="grid")
            canvas.create_line(x, y + offset, right, y + offset,
                               fill="cyan", width=2, tags="grid")

    def release(event):
        nonlocal region
        if start is None:
            return
        try:
            region = square(start, (event.x_root, event.y_root))
        except ValueError:
            root.bell()
            return
        root.destroy()

    canvas.bind("<ButtonPress-1>", press)
    canvas.bind("<B1-Motion>", drag)
    canvas.bind("<ButtonRelease-1>", release)
    root.bind("<Escape>", lambda event: root.destroy())
    root.focus_force()
    root.mainloop()
    return region
