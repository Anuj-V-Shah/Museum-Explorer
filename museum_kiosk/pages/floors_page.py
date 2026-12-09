"""A scroll-led architectural tour of the Morgan's public floors."""

import math
import time
import tkinter as tk
import csv
from dataclasses import dataclass
from tkinter import ttk

from PIL import Image, ImageOps, ImageTk
from museum_kiosk.museum_floors import (
    BUILDINGS, CENTRAL_PAVILION, EAST_WING, FLOORS, FLOOR_ONE_FACILITIES, GLAZED_LINK, ROAD, SITE,
    WEST_WING, rectangle,
)
from museum_kiosk.museum_routes import FLOOR_CHANGE, RESTROOM, RESTROOM_ITEM, route_for
from museum_kiosk.museum_style import THEMES
from museum_kiosk.museum_i18n import TranslatedCanvas


TIMELINE_GUTTER = 60
SECTION_Y = 352
VAULT_LEFT = 154
VAULT_RIGHT = 279
FLOOR_THICKNESS = 13
FLOOR_TWO_SCROLL_FACTOR = 2.0

# The architectural model has its own material palette, independent of the UI.
MODEL_COLORS = {
    "Light": {
        "stage": "#f4f3ef", "grid": "#e5e4de", "guide": "#788477", "edge": "#50584f",
        "base": "#b6a88d", "paper": "#f4ead6", "room": "#e8bd75", "selected": "#ed755d",
        "stone": "#bc8068", "glass": "#9bcbd0", "roof": "#e7d2b1", "road": "#a7a6a1",
        "site": "#9dc78d", "cut": "#9a6b56", "stack": "#815641",
    },
    "Dark": {
        "stage": "#202420", "grid": "#303a31", "guide": "#96aa98", "edge": "#b8c6b4",
        "base": "#8b7962", "paper": "#c6b99d", "room": "#d5a25e", "selected": "#ef826d",
        "stone": "#ad725e", "glass": "#7fb8bf", "roof": "#c2ad90", "road": "#636b66",
        "site": "#628e60", "cut": "#9c6c56", "stack": "#744d3c",
    },
}
ROOM_PALETTE = ("#e8bd75", "#9dc9c3", "#d7a18d", "#b4bc83", "#a7b4d1", "#d5b39a", "#d8a9b0", "#bdc98e")
TREE_POSITIONS = ((59, 48, 1.0), (61, 99, 0.8), (59, 155, 1.1),
                  (61, 220, 0.8), (397, 70, 0.9), (400, 140, 1.1),
                  (398, 220, 0.8), (397, 420, 1.0), (57, 416, 0.9))
IDLE_SECONDS = 5
AUTO_SCROLL_SPEED = 1 / 3  # Timeline units per second.
AUTO_FRAME_MS = 16



@dataclass(frozen=True)
class Chapter:
    name: str
    detail: str
    floor: int | None = None


@dataclass(frozen=True)
class Stop:
    chapter: Chapter
    room: int | None = None


OVERVIEW = Chapter("Overview", "See how the Morgan’s buildings connect across the campus.")
SECTION = Chapter("Street level", "Street-level galleries and the underground book vault.")
CHAPTERS = (OVERVIEW, *(Chapter(floor.name, floor.title, index) for index, floor in enumerate(FLOORS)), SECTION)
TOUR = (
    Stop(OVERVIEW),
    *(Stop(chapter, room) for chapter in CHAPTERS[1:-1] for room in range(len(FLOORS[chapter.floor].rooms))),
    Stop(SECTION),
)
CHAPTER_STARTS = tuple(index for index, stop in enumerate(TOUR) if stop.room in (None, 0))
LAST_STOP = len(TOUR) - 1
FLOOR_TWO_START = CHAPTER_STARTS[1]


def stop_index(position):
    return min(LAST_STOP, max(0, math.floor(position + 0.5)))


def scroll_distance(position):
    floor_two_progress = max(0.0, min(1.0, position - FLOOR_TWO_START))
    return position + (FLOOR_TWO_SCROLL_FACTOR - 1) * floor_two_progress


def position_at_scroll(distance):
    if distance <= FLOOR_TWO_START:
        return distance
    floor_two_end = FLOOR_TWO_START + FLOOR_TWO_SCROLL_FACTOR
    if distance < floor_two_end:
        return FLOOR_TWO_START + (distance - FLOOR_TWO_START) / FLOOR_TWO_SCROLL_FACTOR
    return distance - (FLOOR_TWO_SCROLL_FACTOR - 1)


def blend(start, end, progress):
    return start + (end - start) * progress


def ramp(position, start, end):
    progress = max(0.0, min(1.0, (position - start) / (end - start)))
    return progress * progress * (3 - 2 * progress)


def mix(start, end, progress):
    start, end = int(start[1:], 16), int(end[1:], 16)
    return "#{:02x}{:02x}{:02x}".format(
        *(round(blend((start >> shift) & 255, (end >> shift) & 255, progress)) for shift in (16, 8, 0))
    )


class FloorsPage(ttk.Frame):
    """Scrub through the tour with a wheel, trackpad, keyboard, or timeline."""

    def __init__(self, parent, styles, theme, go_back):
        super().__init__(parent, padding=(26, 12, 26, 16))
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self.position = self.target = 0.0
        self.tick_time = 0.0
        self.animation = None
        self.route = None
        self.browsing = False
        self.browse_collection = None
        self.open_item = None
        self.browse_items = []
        self.restroom_selected = False
        self.browse_floor = None
        self.route_step = 0
        self.route_scroll = 0.0
        self.last_route_scroll = 0.0
        self.window_system = self.tk.call("tk", "windowingsystem")
        self.last_activity = time.monotonic()
        self.last_idle_tick = self.last_activity
        self.idle_timer = None

        header = ttk.Frame(self)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        header.columnconfigure(1, weight=1)
        ttk.Button(header, text="← Back", command=go_back,
                   style="Header.TButton").grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, 20))
        self.header_title = ttk.Label(header, text="Explore the museum",
                                      font=(styles.heading_font[0], -35))
        self.header_title.grid(row=0, column=1, sticky="w")
        self.header_hint = ttk.Label(
            header, text="Scroll or use ↑ and ↓ to explore.",
            style="Muted.TLabel")
        self.header_hint.grid(row=1, column=1, sticky="w")
        self.browse_start_button = ttk.Button(header, text="Browse by location", style="Header.TButton",
                                              command=self._start_configured_browse)
        self.browse_start_button.grid(row=0, column=2, rowspan=2, padx=(8, 0))
        self.browse_start_button.grid_remove()

        self.model = CampusModel(self, styles, self.move_to, self._step_route)
        self.model.grid(row=1, column=0, sticky="nsew")
        self.model.select_room = self._select_room_from_map
        self.model.select_facility = self._select_facility_from_map
        self.browse_panel = ttk.Frame(self, padding=(16, 8))
        self.browse_panel.grid(row=1, column=1, sticky="nsew")
        self.browse_panel.grid_remove()
        ttk.Label(self.browse_panel, text="Select a floor", style="Field.Panel.TLabel").pack(anchor="w")
        floor_buttons = ttk.Frame(self.browse_panel)
        floor_buttons.pack(fill="x", pady=(4, 12))
        floor_buttons.columnconfigure((0, 1), weight=1, uniform="floor_buttons")
        self.floor_buttons = {}
        for floor_index, row, column, span in ((1, 0, 0, 1), (0, 0, 1, 1), (2, 1, 0, 2)):
            button = ttk.Button(floor_buttons, text=FLOORS[floor_index].name,
                                style="FloorChoice.TButton", command=lambda index=floor_index: self._choose_floor(index))
            button.grid(row=row, column=column, columnspan=span, sticky="ew", padx=2, pady=2)
            self.floor_buttons[floor_index] = button
        ttk.Label(self.browse_panel, text="Items in this room", style="Field.Panel.TLabel").pack(anchor="w")
        self.room_list = tk.Listbox(self.browse_panel, height=6, width=29, exportselection=False)
        self.room_list.pack(fill="both", expand=True, pady=(4, 8))
        self.room_list.bind("<<ListboxSelect>>", self._choose_item)
        self.room_list.bind("<Double-Button-1>", lambda event: self._open_selected())
        self.room_list.bind("<Return>", lambda event: self._open_selected())
        self.room_status = ttk.Label(self.browse_panel, wraplength=240, justify="left")
        self.room_status.pack(anchor="w")
        self.item_image = ttk.Label(self.browse_panel)
        self.item_image.pack(anchor="w", pady=(8, 0))
        self.item_description = ttk.Label(self.browse_panel, wraplength=240, justify="left")
        self.item_description.pack(anchor="w", pady=(8, 0))
        self.item_route_button = ttk.Button(self.browse_panel, text="Show directions",
                                            command=self._route_selected, style="BrowseDirections.TButton")
        self.item_route_button.pack(fill="x", pady=(4, 0))
        self.item_route_button.state(["disabled"])
        self._bind_controls(self)
        self.set_theme(theme)
        self.idle_timer = self.after(AUTO_FRAME_MS, self._idle_tick)

    def _bind_controls(self, widget):
        for sequence in ("<Motion>", "<Button-1>", "<B1-Motion>", "<ButtonRelease-1>", "<KeyPress>", "<MouseWheel>"):
            widget.bind(sequence, self._record_activity, add="+")
        widget.bind("<MouseWheel>", self._wheel, add="+")
        if self.window_system == "x11":
            widget.bind("<Button-4>", lambda event: self._step(-1))
            widget.bind("<Button-5>", lambda event: self._step(1))
        widget.bind("<Up>", lambda event: self._step(-1))
        widget.bind("<Down>", lambda event: self._step(1))
        widget.bind("<Home>", lambda event: self._jump_to_end(False))
        widget.bind("<End>", lambda event: self._jump_to_end(True))
        for child in widget.winfo_children():
            if child is not self.browse_panel:
                self._bind_controls(child)

    def _record_activity(self, event=None):
        self.last_activity = time.monotonic()

    def _idle_tick(self):
        self.idle_timer = None
        now = time.monotonic()
        elapsed = max(0.0, now - max(self.last_idle_tick, self.last_activity + IDLE_SECONDS))
        self.last_idle_tick = now
        if self.browsing and self.winfo_viewable():
            self.model.animate_room_markers(now)
        if (elapsed and self.winfo_viewable() and self.route is None and not self.browsing and not self.model.dragging
                and self.position < LAST_STOP):
            if self.animation is not None:
                self.after_cancel(self.animation)
                self.animation = None
            # Limit a delayed frame so returning to the app never causes a jump.
            distance = scroll_distance(self.position) + AUTO_SCROLL_SPEED * min(elapsed, 0.05)
            self.position = self.target = min(LAST_STOP, position_at_scroll(distance))
            self.model.show(self.position)
        self.idle_timer = self.after(AUTO_FRAME_MS, self._idle_tick)

    def set_theme(self, theme):
        self.model.set_theme(theme)

    def set_scale(self, styles):
        px = styles.px
        self.configure(padding=(px(26), px(12), px(26), px(16)))
        self.header_title.configure(font=(styles.heading_font[0], -px(35)))
        self.model.title_font = (styles.heading_font[0], -px(28))
        self.model.room_font = (styles.heading_font[0], -px(22))
        self.model.body_font = (styles.body_font[0], -px(15))
        self.model.caption_font = (styles.body_font[0], -px(12))
        self.model.label_font = (styles.body_font[0], -px(12), "bold")
        self.model._draw()

    def focus_model(self):
        self.model.focus_set()

    def set_route(self, start, item):
        self.end_browse()
        self._record_activity()
        self.route = route_for(start, item)
        if self.route is None:
            self.clear_route()
            return
        if self.animation is not None:
            self.after_cancel(self.animation)
            self.animation = None
        self.position = self.target = 0.0
        self.route_step = 0
        self.route_scroll = 0.0
        self.last_route_scroll = 0.0
        self.header_title.configure(text="Directions")
        self.header_hint.grid_remove()
        self.model.set_route(self.route, self.route_step)
        self.model.show(self.position)

    def clear_route(self):
        self.end_browse()
        self._record_activity()
        self.route = None
        if self.animation is not None:
            self.after_cancel(self.animation)
            self.animation = None
        self.position = self.target = 0.0
        self.header_title.configure(text="Explore the museum")
        self.header_hint.grid()
        self.model.set_route(None, 0)
        self.model.show(self.position)

    def configure_browse(self, collection, open_item, show_directions):
        self.browse_collection, self.open_item, self.browse_directions = collection, open_item, show_directions
        self.browse_start_button.grid()

    def _start_configured_browse(self):
        self.start_browse(self.browse_collection, self.open_item, self.browse_directions)

    def start_browse(self, collection, open_item, show_directions):
        self.clear_route()
        self.configure_browse(collection, open_item, show_directions)
        self.browse_start_button.grid_remove()
        self.browsing = True
        self.model.browsing = True
        self._refresh_closed_rooms()
        self.model.dragging = False
        self.header_title.configure(text="Browse by location")
        self.header_hint.configure(text="Choose a floor and room, then select an item for directions. Striped rooms are closed.")
        self.browse_panel.grid()
        self.browse_floor = None
        self.model.selected_room = None
        self._clear_room_results()
        self.position = self.target = float(CHAPTER_STARTS[2])
        self._sync_browse_floor()
        self.model.show(self.position)
        self.floor_buttons[self.browse_floor].focus_set()

    def end_browse(self):
        self.browsing = False
        self.model.browsing = False
        self.browse_panel.grid_remove()
        if self.browse_collection is not None:
            self.browse_start_button.grid()
        self.header_hint.configure(text="Scroll or use ↑ and ↓ to explore.")

    def _select_room_from_map(self, name):
        if not self.browsing:
            return
        self._choose_room(name)

    def _select_facility_from_map(self, name):
        self._clear_room_results()
        self.restroom_selected = True
        self.room_status.configure(text="Restrooms on Floor 1 near the Morgan Shop. Directions start from your selected location.")
        self.item_route_button.state(["!disabled"])

    def refresh_floor_choices(self):
        for index, button in self.floor_buttons.items():
            button.configure(style="Selected.FloorChoice.TButton" if index == self.browse_floor else "FloorChoice.TButton")

    def _refresh_closed_rooms(self):
        try:
            locations = {item["Location"] for item in self.browse_collection.read_items()}
        except (OSError, UnicodeError, csv.Error):
            self.model.closed_rooms = set()
        else:
            self.model.closed_rooms = {room.name for floor in FLOORS for room in floor.rooms
                                       if room.name not in locations}

    def _show_empty_room(self, empty):
        if empty:
            self.room_list.pack_forget()
        else:
            self.room_list.pack(fill="both", expand=True, pady=(4, 8), before=self.room_status)

    def _clear_room_results(self):
        self._show_empty_room(False)
        self.browse_items = []
        self.restroom_selected = False
        self.room_list.delete(0, "end")
        self.room_status.configure(text="")
        self.item_description.configure(text="")
        self.item_image.configure(image="")
        self.item_route_button.state(["disabled"])

    def _sync_browse_floor(self):
        floor = TOUR[stop_index(self.position)].chapter.floor
        if floor != self.browse_floor:
            self.browse_floor = floor
            self.model.selected_room = None
            self._clear_room_results()
            self.refresh_floor_choices()

    def _choose_floor(self, floor):
        self._refresh_closed_rooms()
        if self.animation is not None:
            self.after_cancel(self.animation)
            self.animation = None
        self.position = self.target = float(CHAPTER_STARTS[floor + 1])
        self._sync_browse_floor()
        self.model.show(self.position)

    def _choose_room(self, name):
        self.restroom_selected = False
        self.model.selected_room = name
        self._refresh_closed_rooms()
        self._show_empty_room(False)
        try:
            self.browse_items = [item for item in self.browse_collection.read_items() if item["Location"] == name]
        except (OSError, UnicodeError, csv.Error):
            self.browse_items = []
            self.room_status.configure(text="Could not read museum.csv.")
        else:
            self.room_status.configure(text="" if self.browse_items else "Room closed. No exhibition right now.")
            self._show_empty_room(not self.browse_items)
        self.room_list.delete(0, "end")
        for item in self.browse_items:
            self.room_list.insert("end", item["Item"])
        self.item_description.configure(text="")
        self.item_image.configure(image="")
        self.item_route_button.state(["disabled"])
        stop = next((i for i, entry in enumerate(TOUR) if entry.room is not None
                     and FLOORS[entry.chapter.floor].rooms[entry.room].name == name), None)
        if stop is not None:
            if self.animation is not None:
                self.after_cancel(self.animation)
                self.animation = None
            self.position = self.target = float(stop)
            self.model.show(self.position)

    def _choose_item(self, event=None):
        selected = self.room_list.curselection()
        if not selected:
            return
        item = self.browse_items[selected[0]]
        self.item_description.configure(text=item.get("Description", ""))
        self.item_image.configure(image="")
        from museum_kiosk.pages.visitor_page import COLLECTION_IMAGES, IMAGE_DIR
        filename = COLLECTION_IMAGES.get(item["Item"])
        if filename:
            try:
                with Image.open(IMAGE_DIR / filename) as image:
                    preview = ImageOps.exif_transpose(image).convert("RGB")
                    preview.thumbnail((180, 120), Image.Resampling.LANCZOS)
                self.room_photo = ImageTk.PhotoImage(preview, master=self)
                self.item_image.configure(image=self.room_photo)
            except (OSError, ValueError):
                pass
        available = route_for("Gilbert Court · Floor 1", item) is not None
        self.item_route_button.state(["!disabled"] if available else ["disabled"])

    def _open_selected(self):
        selected = self.room_list.curselection()
        if selected and self.open_item is not None:
            self.open_item(self.browse_items[selected[0]])
        return "break"

    def _route_selected(self):
        if self.restroom_selected:
            self.browse_directions(RESTROOM_ITEM)
            return
        selected = self.room_list.curselection()
        if selected:
            self.browse_directions(self.browse_items[selected[0]])

    def _step_route(self, change):
        if self.route is None:
            return "break"
        self.route_step = max(0, min(len(self.route.points) - 1, self.route_step + change))
        self.model.set_route(self.route, self.route_step)
        self.move_to(self.route_step)
        return "break"

    def destroy(self):
        if self.idle_timer is not None:
            self.after_cancel(self.idle_timer)
            self.idle_timer = None
        if self.animation is not None:
            self.after_cancel(self.animation)
        super().destroy()

    def move_to(self, position):
        self._record_activity()
        last = len(self.route.points) - 1 if self.route is not None else LAST_STOP
        self.target = max(0.0, min(last, position))
        if self.animation is None and self.position != self.target:
            self.tick_time = time.monotonic()
            self.animation = self.after(16, self._animate)
        return "break"

    def _step(self, direction):
        if self.browsing:
            return "break"
        if self.route is not None:
            return self._step_route(direction)
        return self.move_to(stop_index(self.target) + direction)

    def _jump_to_end(self, last):
        if self.browsing:
            return "break"
        if self.route is not None:
            return self._step_route((len(self.route.points) - 1 if last else 0) - self.route_step)
        return self.move_to(LAST_STOP if last else 0)

    def _wheel(self, event):
        self._record_activity()
        if self.browsing:
            return "break"
        if not event.delta:
            return "break"
        units = event.delta / 120 if self.window_system != "aqua" or abs(event.delta) >= 120 else event.delta / 3
        if self.route is not None:
            self.route_scroll += units
            now = time.monotonic()
            if abs(self.route_scroll) >= 0.9 and now - self.last_route_scroll >= 0.22:
                self._step_route(-1 if self.route_scroll > 0 else 1)
                self.route_scroll = 0.0
                self.last_route_scroll = now
            return "break"
        distance = scroll_distance(self.target) - 0.055 * LAST_STOP * units
        return self.move_to(position_at_scroll(distance))

    def _animate(self):
        now = time.monotonic()
        remaining = (self.target - self.position) * math.exp(-19 * (now - self.tick_time))
        self.tick_time = now
        if abs(remaining) < 0.003:
            self.position = self.target
            self.animation = None
        else:
            self.position = self.target - remaining
            self.animation = self.after(16, self._animate)
        if self.browsing:
            self._sync_browse_floor()
        self.model.show(self.position)


class CampusModel(TranslatedCanvas):
    """Draw the campus tour or the floors used by an item route."""

    def __init__(self, parent, styles, move_to, step_route):
        super().__init__(parent, width=1, height=1, highlightthickness=1, borderwidth=0, takefocus=True)
        self.title_font = (styles.heading_font[0], -28)
        self.room_font = (styles.heading_font[0], -22)
        self.body_font = (styles.body_font[0], -15)
        self.caption_font = (styles.body_font[0], -12)
        self.label_font = (styles.body_font[0], -12, "bold")
        self.move_to = move_to
        self.step_route = step_route
        self.position = 0.0
        self.route = None
        self.route_step = 0
        self.browsing = False
        self.selected_room = None
        self.closed_rooms = set()
        self.room_markers = []
        self.facility_marker = None
        self.last_marker_tick = 0.0
        self.select_room = None
        self.select_facility = None
        self.dragging = False
        self.touch_start_y = None
        self.bind("<Configure>", self._draw)
        self.bind("<Button-1>", self._click)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Motion>", self._hover)

    def set_theme(self, theme):
        self.colors = MODEL_COLORS[theme]
        self.theme = THEMES[theme]
        self.configure(background=self.colors["stage"], highlightbackground=self.theme["border"],
                       highlightcolor=self.theme["accent"])
        self._draw()

    def show(self, position):
        self.position = position
        self._draw()

    def set_route(self, route, step):
        self.route = route
        self.route_step = step
        self._draw()

    def _chapter_link(self):
        return next((tag for tag in self.gettags("current") if tag.startswith("chapter:")), "")

    def _hover(self, event):
        cursor = "" if self.route is not None else (
            "hand2" if ((not self.browsing and self._chapter_link()) or self._on_track(event.x, event.y)
                        or (self.browsing and (self._facility_at(event.x, event.y)
                                               or self._room_at(event.x, event.y)))) else "")
        if self.cget("cursor") != cursor:
            self.configure(cursor=cursor)

    def _on_track(self, x, y):
        return (self.route is None and not self.browsing
                and TIMELINE_GUTTER - 12 <= x <= self.winfo_width() - TIMELINE_GUTTER + 12
                and abs(y - (self.winfo_height() - 42)) <= 10)

    def _click(self, event):
        self.focus_set()
        if self.route is not None:
            self.touch_start_y = event.y
            return
        if self._on_track(event.x, event.y):
            self.dragging = True
            self._drag(event)
            return
        facility = self._facility_at(event.x, event.y) if self.browsing else None
        if facility and self.select_facility:
            self.select_facility(facility)
            return
        room = self._room_at(event.x, event.y) if self.browsing else None
        if room and self.select_room:
            self.select_room(room)
            return
        if self.browsing:
            return
        tag = self._chapter_link()
        if tag:
            self.move_to(int(tag.split(":")[1]))

    def _facility_at(self, x, y):
        for item in reversed(self.find_overlapping(x, y, x, y)):
            for tag in self.gettags(item):
                if tag.startswith("facility:"):
                    return tag[len("facility:"):]
        return None

    def _room_at(self, x, y):
        stop = TOUR[stop_index(self.position)]
        if stop.chapter.floor is None:
            return None
        names = {room.name for room in FLOORS[stop.chapter.floor].rooms}
        for item in reversed(self.find_overlapping(x, y, x, y)):
            for tag in self.gettags(item):
                if tag.startswith("room:") and tag[5:] in names:
                    return tag[5:]
        return None

    def _drag(self, event):
        if self.route is not None:
            return
        if self.dragging:
            span = self.winfo_width() - 2 * TIMELINE_GUTTER
            if span > 0:
                position = LAST_STOP * (event.x - TIMELINE_GUTTER) / span
                self.move_to(position)

    def _release(self, event):
        if self.route is not None:
            if self.touch_start_y is not None and abs(event.y - self.touch_start_y) >= 50:
                self.step_route(1 if event.y < self.touch_start_y else -1)
            self.touch_start_y = None
            return
        self._drag(event)
        self.dragging = False

    def _draw(self, event=None):
        width, height = self.winfo_width(), self.winfo_height()
        if width < 300 or height < 200:
            return
        self.delete("all")
        self.room_markers = []
        self.facility_marker = None
        panel = (min(340, max(300, round(width * 0.28))) if self.route is not None
                 else min(260, max(202, round(width * 0.25))))
        scene_bottom = height if self.route is not None or self.browsing else height - 67
        stop = TOUR[stop_index(self.position)]
        floor_one_browse = self.browsing and stop.chapter.floor == 1 and self.route is None
        banner = ("The toilet icon marks the approximate location of all-gender restrooms. Restrooms are also on the Lower Level."
                  if floor_one_browse else None)
        banner_height = 0
        if banner:
            measure = self.create_text(0, 0, anchor="nw", width=max(1, width - panel - 24),
                                       text=banner, font=self.caption_font)
            banner_height = max(54, self.bbox(measure)[3] + 16)
            self.delete(measure)
        scene = (panel, banner_height, width, scene_bottom)

        if self.route is None:
            for x in range(panel + 26, width, 26):
                self.create_line(x, 0, x, scene_bottom, fill=self.colors["grid"])
            for y in range(26, scene_bottom, 26):
                self.create_line(panel, y, width, y, fill=self.colors["grid"])

        if self.route is None and self.browsing and stop.chapter.floor is not None:
            self._draw_browse_floor(scene, stop)
        elif self.route is None:
            self._draw_model(scene)
        else:
            self._draw_route_model(scene)
        self._draw_panel(panel, scene_bottom, stop)
        if banner:
            self.create_rectangle(panel, 0, width, banner_height, fill=self.theme["surface"], outline="")
            self.create_line(panel, banner_height, width, banner_height, fill=self.theme["border"])
            self.create_text(panel + 12, banner_height / 2, anchor="w", width=max(1, width - panel - 24),
                             text=banner, font=self.caption_font, fill=self.theme["text"])
        if self.route is None and not self.browsing:
            self._draw_timeline(width, height, stop)

    def _draw_browse_floor(self, scene, stop):
        index = stop.chapter.floor
        floor = FLOORS[index]
        bounds = [(x, y, -FLOOR_THICKNESS * side)
                  for x, y in floor.outline for side in (0, 1)]
        self._frame(scene, bounds, -0.68, 0.59, padding=(48, 48))
        colors = self.colors
        self._solid(floor.outline, 0, FLOOR_THICKNESS, colors["paper"], colors["base"], colors["edge"])
        for outline in floor.spaces:
            self._surface(outline, 0, "", colors["guide"])
        for number, room in enumerate(floor.rooms):
            color = ROOM_PALETTE[(index * 3 + number) % len(ROOM_PALETTE)]
            if room.name == self.selected_room:
                color = mix(color, colors["selected"], 0.6)
            self._surface(room.outline, 0, color, colors["edge"], tags=(f"room:{room.name}",))
            if room.name in self.closed_rooms:
                self._hatch_room(room)
        for number, room in enumerate(floor.rooms, 1):
            x, y = self._point(*room.marker, 0)
            tags = (f"room:{room.name}",)
            circle = self.create_oval(x-12, y-12, x+12, y+12, fill=self.theme["accent"],
                                      outline=self.theme["accent_text"], width=2, tags=tags)
            label = self.create_text(x, y, text=str(number), fill=self.theme["accent_text"],
                                     font=(self.label_font[0], -12, "bold"), tags=tags)
            self.room_markers.append((circle, label, x, y))
        self.animate_room_markers(time.monotonic(), force=True)
        if index == 1:
            occupied = [(x, y) for _, _, x, y in self.room_markers]
            placed = []
            for code, name, marker in FLOOR_ONE_FACILITIES:
                original_x, original_y = self._point(*marker, 0)
                x, y = original_x, original_y
                # Spread nearby labels at small window sizes; leader lines retain
                # their connection to the approximate location on the plan.
                for radius in range(0, 121, 8):
                    candidates = [(original_x, original_y)] if radius == 0 else [
                        (original_x + radius * math.cos(angle * math.pi / 8),
                         original_y + radius * math.sin(angle * math.pi / 8)) for angle in range(16)]
                    available = [(cx, cy) for cx, cy in candidates
                                 if scene[0] + 13 <= cx <= scene[2] - 13
                                 and scene[1] + 10 <= cy <= scene[3] - 10
                                 and all(abs(cx - ox) >= 28 or abs(cy - oy) >= 22 for ox, oy in occupied)]
                    if available:
                        x, y = available[0]
                        break
                occupied.append((x, y))
                placed.append((code, name, original_x, original_y, x, y))
            for _, _, original_x, original_y, x, y in placed:
                if math.hypot(x - original_x, y - original_y) > 2:
                    self.create_line(original_x, original_y, x, y, fill=self.theme["accent"], width=1)
            for code, name, _, _, x, y in placed:
                tags = (f"facility:{name}", "restroom_marker")
                self.create_oval(x-14, y-14, x+14, y+14, fill=self.theme["surface"],
                                 outline=self.theme["accent"], width=2, tags=tags)
                # A simple toilet pictogram, inspired by the visitor's reference.
                ink = self.theme["accent"]
                self.create_rectangle(x-8, y-7, x-3, y+1, outline=ink, width=1.5, tags=tags)
                self.create_line(x-3, y, x+8, y, fill=ink, width=2, tags=tags)
                self.create_arc(x-3, y-5, x+8, y+7, start=180, extent=180,
                                style="arc", outline=ink, width=1.5, tags=tags)
                self.create_line(x+2, y+5, x+2, y+7, x+6, y+7, fill=ink, width=1.5, tags=tags)
                self.facility_marker = (x, y, 1.0)
            self.animate_room_markers(time.monotonic(), force=True)

    def _hatch_room(self, room):
        """Clip diagonal black lines to the projected room polygon."""
        points = [self._point(x, y, 0) for x, y in room.outline]
        offsets = [y - x for x, y in points]
        start = math.floor(min(offsets) / 10) * 10
        end = math.ceil(max(offsets) / 10) * 10
        for offset in range(start, end + 1, 10):
            intersections = []
            for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
                d1, d2 = y1 - x1 - offset, y2 - x2 - offset
                if (d1 <= 0 < d2) or (d2 <= 0 < d1):
                    t = d1 / (d1 - d2)
                    intersections.append((x1 + t * (x2 - x1), y1 + t * (y2 - y1)))
            intersections.sort()
            for first, second in zip(intersections[::2], intersections[1::2]):
                self.create_line(*first, *second, fill="black", width=1,
                                 tags=(f"room:{room.name}", "closed_room_hatch"))

    def animate_room_markers(self, now, force=False):
        if not self.room_markers or (not force and now - self.last_marker_tick < 0.04):
            return
        self.last_marker_tick = now
        pulse = (1 + math.sin(now * 2 * math.pi / 1.6)) / 2
        radius = 11 + 3 * pulse
        font_size = round(11 + 3 * pulse)
        for circle, label, x, y in self.room_markers:
            self.coords(circle, x-radius, y-radius, x+radius, y+radius)
            self.itemconfigure(label, font=(self.label_font[0], -font_size, "bold"))
        if self.facility_marker:
            x, y, previous_scale = self.facility_marker
            scale = 1.0 + 0.22 * pulse
            tk.Canvas.scale(self, "restroom_marker", x, y, scale / previous_scale, scale / previous_scale)
            self.facility_marker = (x, y, scale)

    def _draw_route_model(self, scene):
        colors = self.colors
        route_floors = {point.floor for point in self.route.points}
        stacked = len(route_floors) > 1
        heights = (280, 0, -280) if stacked else (0, 0, 0)
        bounds = [(x, y, heights[index] - FLOOR_THICKNESS * side)
                  for index in route_floors for x, y in FLOORS[index].outline for side in (0, 1)]
        self._frame(scene, bounds, -0.68, 0.59, padding=(48, 48))

        for index in sorted(route_floors, reverse=True):
            floor = FLOORS[index]
            focus = max(0.0, 1 - min(abs(self.position - number)
                                     for number, point in enumerate(self.route.points) if point.floor == index))
            visibility = 0.54 + 0.46 * focus if stacked else 1.0
            paper = mix(colors["stage"], colors["paper"], visibility)
            base = mix(colors["stage"], colors["base"], visibility)
            edge = mix(colors["stage"], colors["edge"], visibility)
            guide = mix(colors["stage"], colors["guide"], visibility)
            self._solid(floor.outline, heights[index], FLOOR_THICKNESS, paper, base, edge)
            for outline in floor.spaces:
                self._surface(outline, heights[index], "", guide)
            for room_index, room in enumerate(floor.rooms):
                room_color = ROOM_PALETTE[(index * 3 + room_index) % len(ROOM_PALETTE)]
                room_fill = (mix(room_color, colors["selected"], 0.35)
                             if room.name == self.route.destination else room_color)
                self._surface(room.outline, heights[index],
                              mix(colors["stage"], room_fill, visibility), edge)
            if stacked:
                corners = [self._point(x, y, heights[index]) for x, y in floor.outline]
                self.create_text(min(x for x, _ in corners), min(y for _, y in corners) - 8,
                                 text=floor.name, anchor="sw", font=self.body_font,
                                 fill=mix(colors["stage"], self.theme["text"], visibility))

        for index, point in enumerate(self.route.points[:-1]):
            next_point = self.route.points[index + 1]
            start = self._point(*point.marker, heights[point.floor] + 5)
            end = self._point(*next_point.marker, heights[next_point.floor] + 5)
            self.create_line(*start, *end, fill=colors["guide"], width=4, capstyle="round")
            progress = max(0.0, min(1.0, self.position - index))
            if progress > 0:
                current = (blend(start[0], end[0], progress), blend(start[1], end[1], progress))
                self.create_line(*start, *current, fill=self.theme["accent"], width=5,
                                 capstyle="round")

        for index, point in enumerate(self.route.points):
            x, y = self._point(*point.marker, heights[point.floor] + 5)
            active = index == self.route_step
            radius = 12 if active else 9
            self.create_oval(x - radius, y - radius, x + radius, y + radius,
                             fill=self.theme["accent"] if active else colors["paper"],
                             outline=self.theme["accent"], width=2)
            self.create_text(x, y, text=str(index + 1), font=self.label_font,
                             fill=self.theme["accent_text"] if active else self.theme["accent"])
            if active:
                label = self.create_text(x, y - radius - 6, text=point.name, anchor="s",
                                         fill=self.theme["text"], font=self.label_font)
                left, top, right, bottom = self.bbox(label)
                background = self.create_rectangle(left - 6, top - 4, right + 6, bottom + 4,
                                                   fill=self.theme["surface"], outline=self.theme["border"])
                self.tag_lower(background, label)

    def _draw_model(self, scene):
        position = self.position / LAST_STOP
        opening = ramp(position, 0.0, 0.10)
        # Keep the floor plan visible through the final lower-level room; the
        # street-level section starts only after that room's tour stop.
        street = ramp(self.position, LAST_STOP - 1, LAST_STOP)
        shell = 1 - opening
        plan_heights = (
            blend(48, 84, opening),
            blend(0, 7, opening),
            blend(-28, -70, opening),
        )
        heights = tuple(blend(height, target, street)
                        for height, target in zip(plan_heights, (58, 0, -73)))
        floor_thickness = blend(FLOOR_THICKNESS, 1.5, street)
        yaw = (-0.68 - (0.17 + 0.56 * position) * opening) * (1 - street)
        pitch = (0.59 - 0.04 * opening) * (1 - street)

        bounds = [(x, blend(y, SECTION_Y, street), z)
                  for floor, height in zip(FLOORS, heights)
                  for x, y in floor.outline
                  for z in (height, height - floor_thickness)]
        for building in BUILDINGS:
            bounds.extend((blend(234, x, 1 - street), blend(226, y, 1 - street),
                           building.height * shell + 9 * shell)
                          for x, y in rectangle(*building.footprint))
        site_height = -3 - 51 * opening
        site_frame = 1 - ramp(position, 0.08, 0.28)
        bounds.extend((blend(234, x, site_frame), blend(226, y, site_frame),
                       site_height * site_frame) for x, y in SITE + ROAD)
        bounds.extend((blend(234, x, street), blend(226, y, street), z * street)
                      for x in (77, 384) for y in (SECTION_Y - 46, SECTION_Y)
                      for z in (-76, 65))
        self._frame(scene, bounds, yaw, pitch)

        colors = self.colors
        if shell > 0.02:
            site = mix(colors["stage"], colors["site"], shell)
            road = mix(colors["stage"], colors["road"], shell)
            edge = mix(colors["stage"], colors["guide"], shell)
            self._solid(SITE, site_height, 5, site, road, edge)
            self._surface(ROAD, site_height - 1, road, edge)
            self._line((50, 464, site_height), (415, 464, site_height), colors["stage"], dash=(7, 5))
            for x, y, size in TREE_POSITIONS:
                self._draw_tree(x, y, site_height, size, shell)

        for index in (2, 1, 0):
            self._draw_floor_layer(index, heights[index], opening, street)

        if shell > 0.02:
            for building in BUILDINGS:
                self._draw_building(building, shell)
        self._draw_room_highlights(heights, opening, street)
        if shell > 0.25:
            self._street_label("Madison Avenue", 235, 465, site_height)
        if street > 0:
            original_colors = self.colors
            section_visibility = ramp(street, 0, 0.72)
            self.colors = {name: mix(original_colors["stage"], color, section_visibility)
                           for name, color in original_colors.items()}
            self._draw_section(street)
            self.colors = original_colors

    def _frame(self, scene, bounds, yaw, pitch, padding=(22, 26)):
        self.yaw_cos, self.yaw_sin = math.cos(yaw), math.sin(yaw)
        self.pitch_cos, self.pitch_sin = math.cos(pitch), math.sin(pitch)
        left, top, right, bottom = scene
        pad_x, pad_y = padding
        xs, ys = zip(*(self._project(*point) for point in bounds))
        self.scale = min((right - left - 2 * pad_x) / (max(xs) - min(xs)),
                         (bottom - top - 2 * pad_y) / (max(ys) - min(ys)))
        self.center_x = (left + right - (min(xs) + max(xs)) * self.scale) / 2
        self.center_y = (top + bottom - (min(ys) + max(ys)) * self.scale) / 2

    def _project(self, x, y, z):
        x, y = x - 234, y - 226
        depth = x * self.yaw_sin + y * self.yaw_cos
        return x * self.yaw_cos - y * self.yaw_sin, depth * self.pitch_sin - z * self.pitch_cos

    def _point(self, x, y, z):
        horizontal, vertical = self._project(x, y, z)
        return self.center_x + self.scale * horizontal, self.center_y + self.scale * vertical

    def _face(self, vertices, fill, outline=None, tags=()):
        points = [coordinate for vertex in vertices for coordinate in self._point(*vertex)]
        self.create_polygon(*points, fill=fill,
                            outline=self.colors["edge"] if outline is None else outline, tags=tags)

    def _line(self, start, end, fill, **options):
        self.create_line(*self._point(*start), *self._point(*end), fill=fill, **options)

    def _surface(self, outline, z, fill, edge=None, tags=()):
        self._face([(x, y, z) for x, y in outline], fill, edge, tags)

    def _elevation(self, left, right, y, low, high, fill, edge=None):
        self._face(((left, y, low), (right, y, low), (right, y, high), (left, y, high)), fill, edge)

    def _solid(self, outline, z, thickness, fill, side, edge=None):
        for (x1, y1), (x2, y2) in zip(outline, outline[1:] + outline[:1]):
            if self._project(x2, y2, z)[0] < self._project(x1, y1, z)[0]:
                self._face(((x1, y1, z), (x2, y2, z), (x2, y2, z - thickness),
                            (x1, y1, z - thickness)), side, edge)
        self._surface(outline, z, fill, edge)

    def _draw_tree(self, x, y, ground, size, visibility):
        """Draw a small faceted tree in the same projected space as the campus."""
        size *= visibility
        trunk = mix(self.colors["stage"], "#684a36", visibility)
        self._face(((x - 1.5 * size, y, ground), (x + 1.5 * size, y, ground),
                    (x + 1.5 * size, y, ground + 18 * size),
                    (x - 1.5 * size, y, ground + 18 * size)), trunk, "")
        for level, radius in ((12, 12), (20, 10), (27, 7)):
            z = ground + level * size
            r = radius * size
            tip = (x, y, z + 14 * size)
            for vertices, color in (
                (((x-r, y, z), (x, y+r, z), tip), "#337448"),
                (((x, y+r, z), (x+r, y, z), tip), "#225638"),
                (((x+r, y, z), (x, y-r, z), tip), "#4c9658"),
                (((x, y-r, z), (x-r, y, z), tip), "#62a765"),
            ):
                self._face(vertices, mix(self.colors["stage"], color, visibility), "")

    def _draw_building(self, building, shell):
        left, back, right, front = building.footprint
        footprint = ramp(shell, 0.02, 0.4)
        inset_x = (right - left) * (1 - footprint) / 2
        inset_y = (front - back) * (1 - footprint) / 2
        left, right = left + inset_x, right - inset_x
        back, front = back + inset_y, front - inset_y
        height = building.height * shell
        colors = self.colors
        wall = colors["glass"] if building.glazed else colors["stone"]
        shade = mix(wall, colors["edge"], 0.17)
        self._face(((left, back, 0), (left, front, 0), (left, front, height), (left, back, height)), shade)
        self._elevation(left, right, front, 0, height, wall)
        if building.glazed:
            self._surface(rectangle(left, back, right, front), height, colors["roof"])
        else:
            self._draw_roof(left, back, right, front, height, rise=9 * shell * footprint)

        if building.glazed:
            for number in range(1, 7):
                x = blend(left, right, number / 7)
                y = blend(back, front, number / 7)
                self._line((x, front, 0), (x, front, height), colors["guide"])
                self._line((left, y, 0), (left, y, height), colors["guide"])
        else:
            for row in (0.24, 0.52, 0.80):
                for number in range(1, 6):
                    x = blend(left, right, number / 6)
                    y = blend(back, front, number / 6)
                    half = (right - left) * 0.035
                    half_side = (front - back) * 0.022
                    low, high = (row - 0.065) * height, (row + 0.065) * height
                    self._elevation(x - half, x + half, front, low, high, colors["base"], colors["guide"])
                    self._face(((left, y - half_side, low), (left, y + half_side, low),
                                (left, y + half_side, high), (left, y - half_side, high)),
                               colors["base"], colors["guide"])
        for fraction in (0.38, 0.70):
            z = height * fraction
            self._line((left, front, z), (right, front, z), colors["guide"])
            self._line((left, back, z), (left, front, z), colors["guide"])

    def _draw_roof(self, left, back, right, front, height, cut=False, rise=9):
        colors = self.colors
        inset = min((right - left) * 0.26, (front - back) / 3)
        center = (left + right) / 2
        ridge_back = (center, back + inset, height + rise)
        ridge_front = (center, front if cut else front - inset, height + rise)
        a, b, c, d = ((x, y, height) for x, y in rectangle(left, back, right, front))
        self._face((a, b, ridge_back), colors["stone"])
        self._face((b, c, ridge_front, ridge_back), colors["stone"])
        self._face((a, d, ridge_front, ridge_back), colors["roof"])
        self._face((d, c, ridge_front), colors["base"] if cut else colors["roof"])

    def _draw_floor_layer(self, index, z, opening, street):
        colors = self.colors
        floor = FLOORS[index]
        floor_outline = tuple((x, blend(y, SECTION_Y, street)) for x, y in floor.outline)
        chapter_start = CHAPTER_STARTS[index + 1]
        chapter_end = CHAPTER_STARTS[index + 2] - 1
        focus = ramp(self.position, chapter_start - 1, chapter_start)
        focus *= 1 - ramp(self.position, chapter_end, chapter_end + 1)
        visibility = blend(0.20, 0.58 + 0.42 * focus, opening)
        visibility *= 1 - ramp(street, 0.35, 1.0)
        floor_fill = mix(colors["stage"], colors["paper"], visibility)
        floor_side = mix(colors["stage"], colors["base"], visibility)
        floor_edge = mix(colors["stage"], colors["edge"], visibility)
        self._solid(floor_outline, z, blend(FLOOR_THICKNESS, 1.5, street),
                    floor_fill, floor_side, floor_edge)
        for outline in floor.spaces:
            shape = tuple((x, blend(y, SECTION_Y, street)) for x, y in outline)
            self._surface(shape, z, "", mix(colors["stage"], colors["guide"], visibility))
        for room_index, room in enumerate(floor.rooms):
            shape = tuple((x, blend(y, SECTION_Y, street)) for x, y in room.outline)
            fill = mix(colors["stage"], ROOM_PALETTE[(index * 3 + room_index) % len(ROOM_PALETTE)], visibility)
            edge = mix(colors["stage"], colors["edge"], visibility * 0.6)
            self._surface(shape, z, fill, edge, tags=(f"room:{room.name}",))

    def _draw_room_highlights(self, heights, opening, street):
        colors = self.colors
        for stop_number, stop in enumerate(TOUR):
            if stop.room is None:
                continue
            strength = max(0.0, 1 - abs(self.position - stop_number)) * opening * (1 - street)
            if strength <= 0.02:
                continue
            room = FLOORS[stop.chapter.floor].rooms[stop.room]
            z = heights[stop.chapter.floor]
            room_color = ROOM_PALETTE[(stop.chapter.floor * 3 + stop.room) % len(ROOM_PALETTE)]
            fill = mix(room_color, colors["selected"], strength)
            shape = tuple((x, blend(y, SECTION_Y, street)) for x, y in room.outline)
            self._surface(shape, z, fill, colors["edge"], tags=(f"room:{room.name}",))
            marker_x, marker_y = room.marker
            x, y = self._point(marker_x, blend(marker_y, SECTION_Y, street), z)
            radius = 5 * strength
            self.create_oval(x - radius, y - radius, x + radius, y + radius,
                             fill=self.theme["accent"], outline=colors["paper"])

    def _draw_section(self, progress):
        colors = self.colors
        front = SECTION_Y
        back = front - 46
        self._solid(rectangle(77, back, 384, front + 5), 0, 3,
                    colors["site"], colors["base"])

        side_sections = ((WEST_WING.footprint[0], VAULT_LEFT),
                         (VAULT_RIGHT, EAST_WING.footprint[2]))
        for left, right in side_sections:
            for low, high in ((-39, -21), (-20, 0)):
                self._section_room(left, right, back, front, low, high, colors["site"], columns=2)
            self._section_room(left, right, back, front, 0, 16 * progress,
                               colors["glass"], columns=3)

        self._draw_vault(back, front)

        for building, levels in ((CENTRAL_PAVILION, (0, 19, 38, 58)), (GLAZED_LINK, (0, 18, 33))):
            left, _, right, _ = building.footprint
            for low, high in zip(levels, levels[1:]):
                self._section_room(left, right, back + 7, front, low * progress, high * progress,
                                   colors["glass"], columns=3)
            self._solid(rectangle(left, back + 7, right, front), building.height * progress, 2,
                        colors["roof"], colors["cut"])

    def _section_room(self, left, right, back, front, low, high, fill, columns):
        colors = self.colors
        inset = min(2, (high - low) / 4)
        self._elevation(left, right, back, low, high, mix(fill, colors["edge"], 0.28))
        for number in range(columns):
            start = blend(left, right, number / columns) + 3
            end = blend(left, right, (number + 1) / columns) - 3
            self._elevation(start, end, back, low + inset, high - 2 * inset,
                            fill, colors["guide"])
        self._section_sides(left, right, back, front, low, high, fill)
        self._solid(rectangle(left, back, right, front), low + 1, 1.5, fill, colors["cut"])
        for x in (left, right - 2):
            self._elevation(x, x + 2, front, low, high, colors["cut"])
        self._elevation(left, right, front, high - 1.8, high, colors["cut"])

    def _section_sides(self, left, right, back, front, low, high, fill):
        colors = self.colors
        for x, shade in ((left, 0.08), (right, 0.36)):
            self._face(((x, back, low), (x, front, low), (x, front, high), (x, back, high)),
                       mix(fill, colors["edge"], shade))

    def _draw_vault(self, back, front):
        colors = self.colors
        left, right, low, high = VAULT_LEFT, VAULT_RIGHT, -73, 0
        self._elevation(left, right, back, low, high, colors["stack"])
        for row in range(4):
            shelf = low + 4 + 17 * row
            for bay in range(12):
                x = left + 10 + 9 * bay
                for spine in range(3):
                    start = x + 2.3 * spine
                    book_height = 9 + (row + bay + spine) % 4
                    shade = mix(colors["glass"], colors["stack"], ((bay + spine) % 4) / 6)
                    self._elevation(start, start + 1.8, back, shelf, shelf + book_height, shade, "")
            self._line((left, back, shelf), (right, back, shelf), colors["edge"], width=2)
        self._section_sides(left, right, back, front, low, high, colors["base"])
        self._solid(rectangle(left, back, right, front), low + 1, 4, colors["stone"], colors["cut"])
        for x in (left, right - 5):
            self._elevation(x, x + 5, front, low, high, colors["cut"])
        self._elevation(left, right, front, -2, 0, colors["cut"])

    def _street_label(self, name, x, y, z=0, strength=1):
        px, py = self._point(x, y, z)
        fill = mix(self.colors["stage"], self.theme["muted"], strength)
        self.create_text(px, py + 11, anchor="n", text=name, font=self.caption_font, fill=fill)

    def _draw_panel(self, width, height, stop):
        theme = self.theme
        self.create_rectangle(0, 0, width, height, fill=theme["surface"], outline="")
        self.create_line(width, 0, width, height, fill=theme["border"])
        if self.route is not None:
            self._draw_route_panel(width, height)
            return
        compact = height < 435 or width < 225
        x, top = (16, 17) if compact else (22, 33)
        wrap = width - 2 * x
        title_font = (self.title_font[0], -24) if compact else self.title_font
        room_font = (self.room_font[0], -18) if compact else self.room_font
        body_font = (self.body_font[0], -14) if compact else self.body_font
        chapter = stop.chapter
        title = self.create_text(x, top, text=chapter.name, anchor="nw", width=wrap,
                                 font=title_font, fill=theme["text"])
        y = self.bbox(title)[3] + (6 if compact else 10)
        detail = self.create_text(x, y, text=chapter.detail, width=wrap, anchor="nw",
                                  font=body_font, fill=theme["muted"])
        if stop.room is not None:
            floor = FLOORS[chapter.floor]
            room = floor.rooms[stop.room]
            y = self.bbox(detail)[3] + (12 if compact else 26)
            count = self.create_text(x, y, text=f"Room {stop.room + 1} of {len(floor.rooms)}", anchor="nw",
                                     font=self.label_font, fill=theme["accent"])
            label = self.create_text(x, self.bbox(count)[3] + 6, text=room.name, width=wrap, anchor="nw",
                                     font=room_font, fill=theme["text"])
            y = self.bbox(label)[3] + (6 if compact else 9)
            self.create_text(x, y, text=room.description, width=wrap,
                             anchor="nw", font=body_font, fill=theme["muted"])

    def _draw_route_panel(self, width, height):
        theme = self.theme
        x = 22
        wrap = width - 2 * x
        compact = height < 600 or len(self.route.points) > 5
        title_font = (self.title_font[0], -22 if compact else -27)
        step_font = (self.body_font[0], -14 if compact else -17)
        instruction_font = (self.body_font[0], -12 if compact else -15)

        item = self.create_text(x, 20, text=self.route.item_name, anchor="nw", width=wrap,
                                font=title_font, fill=theme["text"])
        y = self.bbox(item)[3] + (14 if compact else 22)
        faded_text = mix(theme["surface"], theme["text"], 0.42)
        faded_accent = mix(theme["surface"], theme["accent"], 0.48)
        for index, route_point in enumerate(self.route.points):
            active = index == self.route_step
            final = index == len(self.route.points) - 1
            if final:
                instruction = ("Near the Morgan Shop. Location is approximate."
                               if self.route.destination == RESTROOM else "Look for this item in the room.")
            elif self.route.points[index + 1].floor != route_point.floor:
                next_floor = FLOORS[self.route.points[index + 1].floor].name
                instruction = f"Take the elevator or stairs to {next_floor}."
            else:
                next_point = self.route.points[index + 1]
                if next_point.name == FLOOR_CHANGE:
                    instruction = ("Go to the elevator or stairs by Gilbert Court." if route_point.floor == 1
                                   else "Go to the elevator or stairs.")
                elif next_point.name == RESTROOM:
                    instruction = "Head toward the Morgan Shop."
                else:
                    instruction = f"Follow signs to {next_point.name}."
            number = self.create_text(x, y, text=f"{index + 1}.", anchor="nw",
                                      font=step_font,
                                      fill=theme["accent"] if active else faded_accent)
            label = self.create_text(
                x + 27, y, text=f"{route_point.name} · {FLOORS[route_point.floor].name}",
                anchor="nw", width=wrap - 27, font=step_font,
                fill=theme["text"] if active else faded_text)
            row_bottom = max(self.bbox(number)[3], self.bbox(label)[3])
            detail = self.create_text(x + 27, row_bottom + 3, text=instruction,
                                      anchor="nw", width=wrap - 27,
                                      font=instruction_font,
                                      fill=theme["text"] if active else faded_text)
            y = self.bbox(detail)[3] + (6 if compact else 11)
        if self.route_step < len(self.route.points) - 1 and y + 28 < height:
            self.create_text(x, height - 19, text="Scroll or swipe for the next step",
                             anchor="sw", width=wrap, font=self.caption_font,
                             fill=theme["muted"])

    def _draw_timeline(self, width, height, stop):
        theme = self.theme
        left, right, y = TIMELINE_GUTTER, width - TIMELINE_GUTTER, height - 42
        spacing = (right - left) / LAST_STOP
        self.create_rectangle(0, height - 67, width, height, fill=theme["surface"], outline="")
        self.create_line(0, height - 67, width, height - 67, fill=theme["border"])
        self.create_line(left, y, right, y, fill=theme["border"], width=2)
        progress = left + self.position * spacing
        self.create_line(left, y, progress, y, fill=theme["accent"], width=2)
        for index, item in enumerate(TOUR):
            x = left + index * spacing
            radius = 3.5 if index in CHAPTER_STARTS else 2.2
            color = theme["accent"] if index <= self.position else theme["muted"]
            self.create_oval(x - radius, y - radius, x + radius, y + radius, fill=color, outline="")
        for start, end in zip(CHAPTER_STARTS, CHAPTER_STARTS[1:] + (len(TOUR),)):
            chapter = TOUR[start].chapter
            x = left + (start + end - 1) / 2 * spacing
            if chapter is OVERVIEW:
                x -= 7
            elif chapter is SECTION:
                x -= 5
            color = theme["accent"] if chapter is stop.chapter else theme["muted"]
            self.create_text(x, y + 12, text=chapter.name, anchor="n", fill=color, tags=f"chapter:{start}",
                             font=self.label_font if chapter is stop.chapter else self.caption_font)
        self.create_oval(progress - 6, y - 6, progress + 6, y + 6,
                         fill=theme["accent"], outline=theme["surface"], width=1)
