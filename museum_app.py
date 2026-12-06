"""Main window and navigation for the museum collection directory."""

import csv
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import ttk

from PIL import Image, ImageTk

from collection_page import CollectionPage
from directions_page import DirectionsPage
from floors_page import FloorsPage
from login_page import LoginPage
from museum_collection import MuseumCollection
from museum_employees import MuseumEmployees
from museum_info import MUSEUM_NAME
from museum_style import MuseumStyle
from visitor_page import VisitorPage



class MuseumApp:
    """Build the main window and switch between its screens."""

    def __init__(self, root, collection=None, employees=None):
        self.root = root
        self.collection = collection if collection is not None else MuseumCollection()
        self.employees = employees if employees is not None else MuseumEmployees()
        self.login_page = None
        self.visitor_page = None
        self.guide_page = None
        self.guide_previous_focus = None
        self.compact_header = False
        self.theme = "Light"

        root.title(f"{MUSEUM_NAME} | Collection Directory")
        root.geometry("1120x740")
        root.minsize(780, 580)
        self.styles = MuseumStyle(root)

        self._build_header()
        self.content = ttk.Frame(root, padding=(38, 26, 38, 34))
        self.content.pack(fill="both", expand=True)

        self.apply_theme()
        self.update_clock()
        self.show_home()

    def _build_header(self):
        root = self.root
        header = ttk.Frame(root, padding=(38, 17))
        header.pack(fill="x")
        header.columnconfigure((0, 2), weight=1, uniform="header_sides")

        brand_group = ttk.Frame(header)
        brand_group.grid(row=0, column=0, sticky="w")
        badge = tk.Canvas(brand_group, width=38, height=38, highlightthickness=0,
                          borderwidth=0, takefocus=True, cursor="hand2")
        badge.grid(row=0, column=0, padx=(0, 10))
        logo_path = Path(__file__).with_name("assets") / "morgan-ampersand.png"
        logo = Image.open(logo_path).resize((38, 38), Image.Resampling.LANCZOS)
        self.home_logo = ImageTk.PhotoImage(logo, master=badge)
        badge.create_image(0, 0, anchor="nw", image=self.home_logo)
        badge.bind("<Button-1>", lambda event: self._return_to_content())
        badge.bind("<Return>", lambda event: self._return_to_content())
        badge.bind("<space>", lambda event: self._return_to_content())
        self.brand = ttk.Label(brand_group, text=MUSEUM_NAME, style="Brand.TLabel", cursor="hand2")
        self.brand.grid(row=0, column=1, sticky="w")
        self.brand.bind("<Button-1>", lambda event: self._return_to_content())

        menu = ttk.Frame(header)
        menu.grid(row=0, column=1)
        self.floors_button = ttk.Button(menu, text="Floors", command=self.show_floors, padding=(8, 6))
        self.floors_button.pack(side="left", padx=(0, 5))
        self.directions_button = ttk.Button(menu, text="Directions", command=self.show_directions,
                                            padding=(8, 6))
        self.directions_button.pack(side="left", padx=(0, 5))
        self.theme_button = ttk.Button(menu, command=self.toggle_theme, padding=(8, 6))
        self.theme_button.pack(side="left")

        clock = ttk.Frame(header)
        clock.grid(row=0, column=2, sticky="e")
        self.date = ttk.Label(clock, style="Muted.TLabel")
        self.date.pack(anchor="e")
        self.time = ttk.Label(clock, style="Brand.TLabel")
        self.time.pack(anchor="e")
        header.bind("<Configure>", self._fit_header)
        ttk.Frame(root, height=1, style="Rule.TFrame").pack(fill="x")

    def _fit_header(self, event):
        compact = event.width < 1040
        if compact != self.compact_header:
            self.compact_header = compact
            event.widget.configure(padding=(24 if compact else 38, 17))
            self.brand.configure(text="The Morgan\nLibrary & Museum" if compact else MUSEUM_NAME)
            self._update_theme_button()
            self._show_date(datetime.now())

    def apply_theme(self):
        self.styles.apply(self.theme)
        self._update_theme_button()
        if self.login_page is not None:
            self.login_page.set_theme(self.theme)
        if self.visitor_page is not None:
            self.visitor_page.set_theme(self.theme)
        if self.guide_page is not None:
            self.guide_page.set_theme(self.theme)

    def toggle_theme(self):
        self.theme = "Dark" if self.theme == "Light" else "Light"
        self.apply_theme()

    def _update_theme_button(self):
        if self.theme == "Light":
            label = "Contrast" if self.compact_header else "High contrast"
        else:
            label = "Standard" if self.compact_header else "Standard view"
        self.theme_button.configure(text=label)

    def update_clock(self):
        now = datetime.now()
        self._show_date(now)
        self.time.configure(text=now.strftime("%I:%M %p").lstrip("0"))
        self.root.after(1000, self.update_clock)

    def _show_date(self, now):
        month = now.strftime("%b" if self.compact_header else "%A, %B")
        self.date.configure(text=f"{month} {now.day}, {now.year}")

    def clear_page(self):
        for widget in self.content.winfo_children():
            widget.destroy()
        self.login_page = None
        self.visitor_page = None

    def show_directions(self):
        self._show_guide(DirectionsPage, self.directions_button, DirectionsPage.focus_route)

    def show_floors(self):
        self._show_guide(FloorsPage, self.floors_button, FloorsPage.focus_model)

    def _show_guide(self, page_type, button, focus):
        if not isinstance(self.guide_page, page_type):
            if self.guide_page is None:
                self.guide_previous_focus = self.root.focus_get() or button
                self.content.pack_forget()
            else:
                self.guide_page.destroy()
            self.guide_page = page_type(self.root, self.styles, self.theme, self.close_guide)
            self.guide_page.pack(fill="both", expand=True)
        focus(self.guide_page)

    def close_guide(self):
        self.guide_page.destroy()
        self.guide_page = None
        self.content.pack(fill="both", expand=True)
        self.guide_previous_focus.focus_set()
        self.guide_previous_focus = None

    def _return_to_content(self):
        if self.guide_page is not None:
            self.close_guide()

    def show_home(self, role="Visitor"):
        self.clear_page()
        self.login_page = LoginPage(
            self.content, self.styles, self.theme, self.show_search, self.sign_in_employee, role
        )
        self.login_page.pack(fill="both", expand=True)

    def sign_in_employee(self, name, password):
        try:
            employee = self.employees.authenticate(name, password)
        except (OSError, UnicodeError, csv.Error):
            return "Employee sign-in is unavailable. Check employees.csv."
        if employee is None:
            return "That name and password didn’t match."
        self.show_collection(employee)

    def show_collection(self, name):
        self.clear_page()
        ttk.Button(self.content, text="← Sign out", command=lambda: self.show_home("Employee")).pack(anchor="w")
        page = CollectionPage(self.content, self.collection, name, self.styles.body_font)
        page.pack(fill="both", expand=True, pady=(12, 0))

    def show_search(self, name):
        self.clear_page()
        self.visitor_page = VisitorPage(
            self.content, self.collection, name, self.styles, self.theme, self.show_home
        )
        self.visitor_page.pack(fill="both", expand=True)
