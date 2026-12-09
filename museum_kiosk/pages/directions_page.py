"""Visitor directions and the interactive New York City route map."""

import json
import tkinter as tk
import webbrowser
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from tkinter import messagebox, ttk
from urllib.parse import urlencode

from museum_kiosk.museum_info import MUSEUM_ADDRESS, MUSEUM_NAME
from museum_kiosk.museum_style import THEMES
from museum_kiosk.museum_i18n import TranslatedCanvas


MAP_COLORS = {
    "Light": {
        "water": "#eeeeee", "land": "#ffffff", "park": "#e2e2e2", "road": "#cccccc",
        "shore": "#aaaaaa", "walk": "#b51224",
    },
    "Dark": {
        "water": "#181818", "land": "#292929", "park": "#383838", "road": "#555555",
        "shore": "#777777", "walk": "#ff6473",
    },
}
# MTA subway service colors make the route match station signage.
SUBWAY_COLORS = {
    service: color
    for services, color in (
        ("A C E", "#0062CF"), ("B D F FX M", "#EB6800"), ("G", "#799534"),
        ("J Z", "#8E5C33"), ("L S GS FS H", "#7C858C"), ("N Q R W", "#F6BC26"),
        ("1 2 3", "#D82233"), ("4 5 6 6X", "#009952"), ("7 7X", "#9A38A1"),
        ("SI", "#08179C"),
    )
    for service in services.split()
}
LIGHT_BADGE_COLORS = {"#EB6800", "#799534", "#7C858C", "#F6BC26", "#009952"}



@dataclass(frozen=True)
class Route:
    name: str
    map_label: str
    destination: str
    mode: str
    summary: str
    steps: tuple[str, ...]
    trains: tuple[str, ...] = ()

    @property
    def maps_url(self):
        query = urlencode({"api": 1, "origin": MUSEUM_ADDRESS,
                           "destination": self.destination, "travelmode": self.mode})
        return f"https://www.google.com/maps/dir/?{query}"


ROUTES = {
    "wtc": Route(
        "World Trade Center", "World Trade Center", "World Trade Center subway station, New York, NY",
        "transit", "Walk + 4 or 5 train",
        ("Walk north on Madison Avenue, then east on 42nd Street to Grand Central–42 St.",
         "Take a downtown 4 or 5 train to Fulton St.",
         "Exit at Fulton St and follow signs west to the World Trade Center."),
        ("4", "5"),
    ),
    "queens": Route(
        "Queens · Court Square", "Court Sq–23 St", "Court Sq-23 St subway station, Queens, NY",
        "transit", "Walk + 6 and E trains",
        ("Walk south on Madison Avenue, then east on 33rd Street to the 33 St station.",
         "Take an uptown 6 to 51 St and follow signs to Lexington Av/53 St.",
         "Take a Queens-bound E train to Court Sq–23 St."),
        ("6", "E"),
    ),
    "penn": Route(
        "Penn Station", "Penn Station", "Penn Station, New York, NY",
        "walking", "Walk to Penn Station",
        ("Walk south on Madison Avenue to East 34th Street.",
         "Turn west and continue along 34th Street to Seventh Avenue.",
         "Enter Penn Station at Seventh Avenue and 34th Street."),
    ),
}


@lru_cache(maxsize=1)
def load_map():
    # Shoreline and roads are cropped from NYC Open Data (borough boundaries and CSCL).
    # Subway paths use MTA static GTFS. The museum pin uses NYC Planning's address coordinates.
    with (Path(__file__).resolve().parents[2] / "data" / "museum_map.json").open(encoding="utf-8") as file:
        return json.load(file)


class DirectionsPage(ttk.Frame):
    """Show the selected route as both a map and a list of steps."""

    def __init__(self, parent, styles, theme, go_back):
        self._configure_styles(styles)
        super().__init__(parent, padding=(26, 12, 26, 16))
        self.styles = styles
        self.route_key = "wtc"
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        header = ttk.Frame(self)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        header.columnconfigure(1, weight=1)
        ttk.Button(header, text="← Back", command=go_back, style="Header.TButton").grid(
            row=0, column=0, rowspan=2, sticky="w", padx=(0, 20)
        )
        ttk.Label(header, text="Transit", style="Title.Directions.TLabel").grid(row=0, column=1, sticky="w")
        ttk.Label(header, text=f"{MUSEUM_NAME} · {MUSEUM_ADDRESS}", style="Muted.TLabel").grid(
            row=1, column=1, sticky="w"
        )

        self.map = RouteMap(self, styles.body_font[0], self.select_route)
        self.map.grid(row=1, column=0, sticky="nsew")
        sidebar = ttk.Frame(self, style="EntryDesk.TFrame", padding=(14, 8))
        sidebar.grid(row=1, column=1, sticky="ns", padx=(12, 0))
        sidebar.columnconfigure(0, weight=1)
        sidebar.rowconfigure(6, weight=1)

        ttk.Label(sidebar, text="Destination from the Morgan", style="RouteHeading.Panel.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 6)
        )
        self.route_buttons = {}
        for row, (key, route) in enumerate(ROUTES.items(), start=1):
            button = ttk.Button(sidebar, text=route.name, style="Route.TButton",
                                command=lambda key=key: self.select_route(key), width=24)
            button.grid(row=row, column=0, sticky="ew", pady=(0, 3))
            self.route_buttons[key] = button

        ttk.Frame(sidebar, style="Rule.TFrame", height=1).grid(row=4, column=0, sticky="ew", pady=(6, 7))
        summary = ttk.Frame(sidebar, style="EntryDesk.TFrame")
        summary.grid(row=5, column=0, sticky="w", pady=(0, 7))
        self.summary = ttk.Label(summary, style="RouteHeading.Panel.TLabel")
        self.summary.pack(side="left")
        self.train_badges = [ttk.Label(summary, style="Train.Panel.TLabel", anchor="center", width=2)
                             for _ in range(max(len(route.trains) for route in ROUTES.values()))]

        steps = ttk.Frame(sidebar, style="EntryDesk.TFrame")
        steps.grid(row=6, column=0, sticky="new")
        self.steps = []
        for index in range(3):
            ttk.Label(steps, text=str(index + 1), style="StepNumber.Panel.TLabel").grid(
                row=index, column=0, sticky="nw", padx=(0, 8)
            )
            label = ttk.Label(steps, style="Step.Panel.TLabel", wraplength=245, justify="left")
            label.grid(row=index, column=1, sticky="w", pady=(0, 4))
            self.steps.append(label)

        ttk.Button(sidebar, text="Open in Google Maps ↗", style="Primary.TButton", padding=(16, 8),
                   command=self._open_maps).grid(
            row=7, column=0, sticky="ew", pady=(6, 0)
        )
        self.set_theme(theme)
        self.select_route(self.route_key)

    @staticmethod
    def _configure_styles(styles):
        style = styles.style
        sans = styles.body_font[0]
        style.configure("Title.Directions.TLabel", font=(styles.heading_font[0], -styles.px(35)))
        style.configure("RouteHeading.Panel.TLabel", font=(sans, -styles.px(16), "bold"))
        style.configure("Step.Panel.TLabel", font=(sans, -styles.px(14)))
        style.configure("StepNumber.Panel.TLabel", font=(sans, -styles.px(14), "bold"))
        style.configure("Train.Panel.TLabel", font=(sans, -styles.px(13), "bold"),
                        padding=(styles.px(3), styles.px(2)))
        style.configure("Route.TButton", anchor="w", padding=(styles.px(10), styles.px(5)),
                        font=(sans, -styles.px(14), "bold"))

    def set_scale(self, styles):
        px = styles.px
        self.configure(padding=(px(26), px(12), px(26), px(16)))
        self._configure_styles(styles)
        for label in self.steps:
            label.configure(wraplength=px(245))

    def set_theme(self, theme):
        colors = THEMES[theme]
        style = self.styles.style
        style.configure("Step.Panel.TLabel", foreground=colors["muted"])
        style.configure("StepNumber.Panel.TLabel", foreground=colors["accent"])
        style.map("Route.TButton", background=[("selected", colors["accent"]), ("active", colors["hover"])],
                  foreground=[("selected", colors["accent_text"])],
                  bordercolor=[("selected", colors["accent"]), ("focus", colors["accent"])],
                  focuscolor=[("selected", colors["accent_text"])])
        self.summary.configure(foreground=colors["accent"])
        self.map.set_theme(theme)

    def select_route(self, key):
        self.route_key = key
        route = ROUTES[key]
        self.summary.configure(text=route.summary)
        for badge in self.train_badges:
            badge.pack_forget()
        for badge, train in zip(self.train_badges, route.trains):
            color = SUBWAY_COLORS[train]
            badge.configure(text=train, background=color,
                            foreground="#111111" if color in LIGHT_BADGE_COLORS else "white")
            badge.pack(side="left", padx=(4, 0))
        for label, step in zip(self.steps, route.steps):
            label.configure(text=step)
        for option, button in self.route_buttons.items():
            button.state(["selected" if key == option else "!selected"])
        self.map.select_route(key)

    def focus_route(self):
        self.route_buttons[self.route_key].focus_set()

    def _open_maps(self):
        if not webbrowser.open_new_tab(ROUTES[self.route_key].maps_url):
            messagebox.showerror("Couldn't open Google Maps", "Check that a default web browser is set.", parent=self)


class RouteMap(TranslatedCanvas):
    """Draw the geographic base and highlight a route inside the current viewport."""

    def __init__(self, parent, font_family, select_route):
        super().__init__(parent, width=1, height=1, highlightthickness=1, borderwidth=0)
        self.data = load_map()
        self.font_family = font_family
        self.selected = "wtc"
        self.view = None
        self.bind("<Configure>", self._resize_map)
        for key in ROUTES:
            self.tag_bind(key, "<Button-1>", lambda event, key=key: select_route(key))
            self.tag_bind(key, "<Enter>", lambda event: self.configure(cursor="hand2"))
            self.tag_bind(key, "<Leave>", lambda event: self.configure(cursor=""))

    def set_theme(self, theme):
        self.colors = THEMES[theme]
        self.map_colors = MAP_COLORS[theme]
        self.configure(background=self.map_colors["water"], highlightbackground=self.colors["border"])
        self.itemconfigure("land", fill=self.map_colors["land"], outline=self.map_colors["shore"])
        self.itemconfigure("park", fill=self.map_colors["park"])
        self.itemconfigure("road", fill=self.map_colors["road"])
        if self.view is not None:
            self._draw_overlay()

    def _resize_map(self, event):
        # Fit all starts and the museum even when the main window is at its minimum size.
        scale = min(event.width / 6750, event.height / 6500)
        view = (event.width / 2 + 275 * scale, event.height / 2 - 1650 * scale, scale)
        previous = self.view
        self.view = view
        if previous is None:
            for land in self.data["land"]:
                self.create_polygon(*self._path(land), fill=self.map_colors["land"],
                                    outline=self.map_colors["shore"], tags=("geography", "land"))
            for park in self.data["park"]:
                self.create_polygon(*self._path(park), fill=self.map_colors["park"], tags=("geography", "park"))
            for road in self.data["roads"]:
                self.create_line(*self._path(road), fill=self.map_colors["road"], tags=("geography", "road"))
        else:
            x, y, scale = view
            prev_x, prev_y, prev_scale = previous
            self.scale("geography", prev_x, prev_y, scale / prev_scale, scale / prev_scale)
            self.move("geography", x - prev_x, y - prev_y)
        self._draw_overlay()

    def select_route(self, key):
        self.selected = key
        if self.view is not None:
            self._draw_overlay()

    def _point(self, point):
        center_x, center_y, scale = self.view
        x, y = point
        return center_x + x * scale, center_y + y * scale

    def _path(self, points):
        return tuple(coordinate for point in points for coordinate in self._point(point))

    def _draw_overlay(self):
        self.delete("overlay")
        self._draw_map_labels()
        ordered_keys = [key for key in ROUTES if key != self.selected] + [self.selected]
        routes = self.data["routes"]
        for key in ordered_keys[:-1]:
            for service, points in routes[key]:
                self._draw_route(key, service, points, 2, 0.4)
        active_route = routes[self.selected]
        for width, intensity in ((16, 0.14), (11, 0.27), (7, 0.45), (4, 1)):
            for service, points in active_route:
                self._draw_route(self.selected, service, points, width, intensity)
        for key in ordered_keys:
            route = ROUTES[key]
            x, y = self._point(routes[key][0][1][0])
            color = SUBWAY_COLORS[route.trains[0]] if route.trains else self.map_colors["walk"]
            self._draw_marker(x, y, color, self.selected == key, key)
            offset_x, offset_y, anchor = {
                "wtc": (12, 9, "nw"), "queens": (-12, 9, "ne"), "penn": (-12, -9, "se"),
            }[key]
            self._draw_label(x + offset_x, y + offset_y, route.map_label, anchor, key)
        x, y = self._point(self.data["museum"])
        self._draw_marker(x, y, self.colors["accent"], True)
        self._draw_label(x - 18, y + 3, MUSEUM_NAME, "ne", wrap=145)

    def _draw_route(self, key, service, points, width, intensity):
        walking = service == "walk"
        color = self.map_colors["walk"] if walking else SUBWAY_COLORS[service]
        self.create_line(*self._path(points), fill=self._blend_with_land(color, intensity),
                         width=width * 0.75 if walking else width, dash=(3, 4) if walking else (),
                         capstyle="round", joinstyle="round", tags=("overlay", key))

    def _blend_with_land(self, color, intensity):
        channels = zip(bytes.fromhex(self.map_colors["land"][1:]), bytes.fromhex(color[1:]))
        return "#" + bytes(round(start + (end - start) * intensity) for start, end in channels).hex()

    def _draw_marker(self, x, y, color, active, key="overlay"):
        tags = ("overlay", key)
        if active:
            self.create_oval(x-10, y-10, x+10, y+10, fill=self.colors["surface"], outline="", tags=tags)
        radius = 5 if active else 4
        self.create_oval(x-radius, y-radius, x+radius, y+radius, fill=color if active else self.colors["surface"],
                         outline=color, width=2, tags=tags)

    def _draw_label(self, x, y, text, anchor, key="overlay", wrap=0):
        tags = ("overlay", key)
        label = self.create_text(x, y, text=text, anchor=anchor, fill=self.colors["text"], tags=tags, width=wrap,
                                 font=(self.font_family, -13, "bold"))
        x1, y1, x2, y2 = self.bbox(label)
        background = self.create_rectangle(x1-4, y1-2, x2+4, y2+2, fill=self.colors["surface"],
                                           outline=self.colors["border"], tags=tags)
        self.tag_lower(background, label)

    def _draw_map_labels(self):
        for label, location, angle in (
            ("HUDSON RIVER", (-3180, 480), 59), ("MANHATTAN", (-540, 1340), 0),
            ("CENTRAL PARK", (235, -2920), 55), ("EAST RIVER", (710, 1940), 55),
            ("QUEENS", (2400, -910), 0), ("BROOKLYN", (1620, 3880), 0),
        ):
            self.create_text(*self._point(location), text=label, angle=angle, fill=self.colors["muted"],
                             font=(self.font_family, -10, "bold"), tags="overlay")
        width, height = self.winfo_width(), self.winfo_height()
        self.create_text(width-19, 14, text="N", fill=self.colors["muted"], font=(self.font_family, -11, "bold"),
                         tags="overlay")
        self.create_line(width-19, 43, width-19, 23, fill=self.colors["muted"],
                         arrow="last", arrowshape=(7, 8, 3), tags="overlay")
        self.create_text(width-11, height-10, text="NYC Open Data · MTA", anchor="se", fill=self.colors["muted"],
                         font=(self.font_family, -10), tags="overlay")
