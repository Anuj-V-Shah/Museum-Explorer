"""Main window and navigation for the museum collection directory."""

import csv
import tkinter as tk
from datetime import datetime
from tkinter import ttk

from collection_page import CollectionPage
from directions_page import DirectionsPage
from login_page import LoginPage
from museum_collection import MuseumCollection
from museum_employees import MuseumEmployees
from museum_style import HERO_BACKGROUND, MuseumStyle


MUSEUM_NAME = "The Museum"


class MuseumApp:
    """Build the main window and switch between its screens."""

    def __init__(self, root, collection=None, employees=None):
        self.root = root
        self.collection = collection if collection is not None else MuseumCollection()
        self.employees = employees if employees is not None else MuseumEmployees()
        self.login_page = None
        self.directions_page = None
        self.directions_previous_focus = None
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
        header.columnconfigure(1, weight=1)
        badge = tk.Canvas(header, width=38, height=38, background=HERO_BACKGROUND,
                          highlightthickness=0, borderwidth=0)
        badge.grid(row=0, column=0, padx=(0, 12))
        badge.create_arc(10, 8, 28, 26, start=0, extent=180, style="arc",
                         outline="#e2c7a0", width=2)
        badge.create_line(10, 17, 10, 29, 28, 29, 28, 17, fill="#e2c7a0", width=2)
        ttk.Label(header, text="Collection directory", style="Brand.TLabel").grid(
            row=0, column=1, sticky="w"
        )

        clock = ttk.Frame(header)
        clock.grid(row=0, column=2, padx=(12, 14), sticky="e")
        self.date = ttk.Label(clock, style="Muted.TLabel")
        self.date.pack(anchor="e")
        self.time = ttk.Label(clock, style="Brand.TLabel")
        self.time.pack(anchor="e")
        self.directions_button = ttk.Button(header, text="Directions", command=self.show_directions)
        self.directions_button.grid(row=0, column=3, padx=(0, 8))
        self.theme_button = ttk.Button(header, command=self.toggle_theme)
        self.theme_button.grid(row=0, column=4)
        ttk.Frame(root, height=1, style="Rule.TFrame").pack(fill="x")

    def apply_theme(self):
        self.styles.apply(self.theme)
        self.theme_button.configure(text="Dark mode" if self.theme == "Light" else "Light mode")
        if self.login_page is not None:
            self.login_page.set_theme(self.theme)
        if self.directions_page is not None:
            self.directions_page.set_theme(self.theme)

    def toggle_theme(self):
        self.theme = "Dark" if self.theme == "Light" else "Light"
        self.apply_theme()

    def update_clock(self):
        now = datetime.now()
        self.date.configure(text=f"{now:%A, %B} {now.day}, {now.year}")
        self.time.configure(text=now.strftime("%I:%M:%S %p").lstrip("0"))
        self.root.after(1000, self.update_clock)

    def clear_page(self):
        for widget in self.content.winfo_children():
            widget.destroy()
        self.login_page = None

    def show_directions(self):
        if self.directions_page is not None:
            self.directions_page.focus_route()
            return
        self.directions_previous_focus = self.root.focus_get()
        self.directions_page = DirectionsPage(self.root, self.styles, self.theme, self.close_directions)
        self.content.pack_forget()
        self.directions_page.pack(fill="both", expand=True)
        self.directions_page.focus_route()

    def close_directions(self):
        self.directions_page.destroy()
        self.directions_page = None
        self.content.pack(fill="both", expand=True)
        (self.directions_previous_focus or self.directions_button).focus_set()
        self.directions_previous_focus = None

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
        navigation = ttk.Frame(self.content)
        navigation.pack(fill="x")
        ttk.Button(navigation, text="← End visit", command=self.show_home).pack(side="left")
        ttk.Label(navigation, text=f"Visitor · {name}", style="Muted.TLabel", wraplength=330).pack(side="right")

        panel = ttk.Frame(self.content, style="Panel.TFrame")
        panel.pack(fill="x", padx=70, pady=(26, 0))
        panel.columnconfigure(0, weight=1)
        ttk.Label(panel, text="Find an item", style="Heading.Panel.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w"
        )
        ttk.Label(panel, text="Item name", style="Field.Panel.TLabel").grid(
            row=1, column=0, sticky="w", pady=(22, 6)
        )
        entry = ttk.Entry(panel, font=self.styles.body_font)
        entry.grid(row=2, column=0, sticky="ew", padx=(0, 10))
        result = ttk.Label(panel, style="Status.Panel.TLabel", wraplength=420)
        result.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(16, 0))
        result.grid_remove()

        def show_result(event=None):
            item_name = entry.get()
            if item_name.strip():
                try:
                    item = self.collection.find_item(item_name)
                    if item is None:
                        message = "Item is not in the museum."
                    else:
                        message = f"{item['Item']} is located at {item['Location']}."
                        description = item.get("Description")
                        if description:
                            message += f"\n\n{description}"
                except (OSError, UnicodeError, csv.Error, KeyError):
                    message = "Could not read museum.csv."
            else:
                message = "Enter the name of the item you want to find."
            result.configure(text=message)
            result.grid()

        ttk.Button(panel, text="Search", style="Primary.TButton", command=show_result).grid(row=2, column=1)
        entry.bind("<Return>", show_result)
        entry.focus_set()
