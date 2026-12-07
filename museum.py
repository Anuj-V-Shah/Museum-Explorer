"""Run the museum collection directory."""

import tkinter as tk

from museum_kiosk.museum_app import MuseumApp


def main():
    root = tk.Tk()
    MuseumApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
