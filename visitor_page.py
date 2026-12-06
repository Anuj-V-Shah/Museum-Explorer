"""Visitor search and a looping view of the museum collection."""

import csv
import math
import tkinter as tk
from tkinter import ttk

from museum_style import THEMES


PLACEHOLDER_COLORS = (
    "#cb5b69", "#a74759", "#e1848f", "#9c6070", "#d27c86",
    "#b75263", "#e3a0a8", "#8d4355",
)
ROOM_COLORS = {
    "Light": ("#faf4f5", "#ffffff", "#e8d7dc", "#f5edef", "#ddc3ca", "#ffffff"),
    "Dark": ("#1c1519", "#2c1e25", "#120d10", "#1a1116", "#714955", "#3c2931"),
}
ITEM_ANGLE = 0.49
FOCAL_RATIO = 0.70


class VisitorPage(ttk.Frame):
    """Display the current item and let visitors jump to an item by name."""

    def __init__(self, parent, collection, name, styles, theme, end_visit):
        super().__init__(parent)
        self.collection = collection
        self.items = []
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        navigation = ttk.Frame(self)
        navigation.grid(row=0, column=0, sticky="ew")
        ttk.Button(navigation, text="← End visit", command=end_visit).pack(side="left")
        ttk.Label(navigation, text=f"Welcome to the Morgan, {name}. Enjoy your visit!",
                  style="Muted.TLabel", wraplength=350).pack(side="right")

        toolbar = ttk.Frame(self)
        toolbar.grid(row=1, column=0, sticky="ew", pady=(14, 12))
        toolbar.columnconfigure(1, weight=1)
        ttk.Label(toolbar, text="Collection", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(toolbar, text="Item name").grid(row=0, column=2, padx=(16, 8))
        self.entry = ttk.Entry(toolbar, font=styles.body_font, width=19)
        self.entry.grid(row=0, column=3, sticky="ew", padx=(0, 8))
        self.entry.bind("<Return>", self._search)
        ttk.Button(toolbar, text="Search", style="Primary.TButton", command=self._search).grid(row=0, column=4)
        self.search_message = ttk.Label(toolbar, style="Muted.TLabel", wraplength=450)
        self.search_message.grid(row=1, column=0, columnspan=5, sticky="e", pady=(6, 0))
        self.search_message.grid_remove()

        self.gallery = GalleryCanvas(self, theme, styles, self._show_item)
        self.gallery.grid(row=2, column=0, sticky="nsew")

        caption = ttk.Frame(self, style="EntryDesk.TFrame", padding=(18, 10))
        caption.grid(row=3, column=0, sticky="ew")
        caption.columnconfigure(0, weight=1)
        self.title = ttk.Label(caption, style="Panel.TLabel", font=(styles.heading_font[0], -27))
        self.title.grid(row=0, column=0, sticky="w")
        self.location = ttk.Label(caption, style="Intro.Panel.TLabel")
        self.location.grid(row=1, column=0, sticky="w")
        self.description = ttk.Label(caption, style="Panel.TLabel", justify="left")
        self.description.grid(row=2, column=0, columnspan=2, sticky="nw", pady=(6, 0))
        caption.rowconfigure(2, minsize=46)
        caption.bind("<Configure>", self._fit_caption)

        controls = ttk.Frame(caption, style="EntryDesk.TFrame")
        controls.grid(row=0, column=1, rowspan=2, padx=(12, 0), sticky="ne")
        self.hint = ttk.Label(controls, text="Drag or scroll to browse", style="Intro.Panel.TLabel")
        self.hint.pack(side="left", padx=(0, 12))
        self.arrows = []
        for direction, label in ((-1, "←"), (1, "→")):
            button = ttk.Button(controls, text=label, command=lambda step=direction: self.gallery.step(step))
            button.pack(side="left", padx=(4, 0))
            button.bind("<Left>", lambda event: self.gallery.step(-1))
            button.bind("<Right>", lambda event: self.gallery.step(1))
            self.arrows.append(button)

        try:
            self.items = collection.read_items()
        except (OSError, UnicodeError, csv.Error):
            self._reset_gallery(empty_message="Could not read museum.csv.")
        else:
            self._reset_gallery()
        self.entry.focus_set()

    def set_theme(self, theme):
        self.gallery.set_theme(theme)

    def _fit_caption(self, event):
        self.title.configure(wraplength=max(1, event.width - 335))
        self.description.configure(wraplength=max(1, event.width - 36))

    def _reset_gallery(self, index=0, empty_message="The collection is empty."):
        multiple = len(self.items) > 1
        for arrow in self.arrows:
            arrow.state(["!disabled"] if multiple else ["disabled"])
        if multiple:
            self.hint.configure(text="Drag or scroll to browse")
        else:
            self.hint.configure(text="")
        self.gallery.show(len(self.items), index, empty_message)

    def _show_item(self, index):
        item = self.items[index] if self.items else {}
        self.title.configure(text=item.get("Item", ""))
        self.location.configure(text=item.get("Location", ""))
        self.description.configure(text=item.get("Description", ""))

    def _search(self, event=None):
        name = self.entry.get().strip()
        if not name:
            self._show_search_message("Enter the name of the item you want to find.")
            return "break"

        try:
            item = self.collection.find_item(name)
            if item is None:
                self._show_search_message("Item is not in the museum.")
                return "break"
            if item not in self.items:
                items = self.collection.read_items()
                index = items.index(item)
                self.items = items
            else:
                index = self.items.index(item)
        except (OSError, UnicodeError, csv.Error, KeyError, ValueError):
            self._show_search_message("Could not read museum.csv.")
        else:
            self.search_message.grid_remove()
            self._reset_gallery(index)
        return "break"

    def _show_search_message(self, message):
        self.search_message.configure(text=message)
        self.search_message.grid()


class GalleryCanvas(tk.Canvas):
    """Project framed panels on the inside of a ring that turns as visitors browse."""

    def __init__(self, parent, theme, styles, item_changed):
        super().__init__(parent, width=1, height=1, highlightthickness=0, borderwidth=0, takefocus=True)
        self.theme = theme
        self.body_font = styles.body_font
        self.item_changed = item_changed
        self.count = 0
        self.position = self.target = 0
        self.active_index = None
        self.empty_message = ""
        self.frame_slots = {}
        self.drag_start = None
        self.dragged = False
        self.animation = None
        self.scroll_end = None
        self.scroll_origin = None
        window_system = self.tk.call("tk", "windowingsystem")
        self.wheel_unit = 9 if window_system == "aqua" else 120

        for event in ("<Configure>", "<FocusIn>", "<FocusOut>"):
            self.bind(event, self._draw)
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Left>", lambda event: self.step(-1))
        self.bind("<Right>", lambda event: self.step(1))
        self.bind("<MouseWheel>", self._wheel)
        self.bind("<Shift-MouseWheel>", self._wheel)
        if window_system == "x11":
            self.bind("<ButtonPress>", self._wheel_button)

    def destroy(self):
        self._cancel_motion()
        super().destroy()

    def set_theme(self, theme):
        self.theme = theme
        self._draw()

    def show(self, count, index, empty_message):
        self._cancel_motion()
        self.drag_start = None
        self.count = count
        self.position = self.target = index
        self.active_index = None
        self.empty_message = empty_message
        self.configure(cursor="hand2" if count > 1 else "", takefocus=count > 1)
        self._update_item()
        self._draw()

    def step(self, direction):
        if self.count > 1 and self.drag_start is None:
            self._cancel_scroll_end()
            self._move_to(math.floor(self.target + 0.5) + direction)
        return "break"

    def _cancel_scroll_end(self):
        if self.scroll_end is not None:
            self.after_cancel(self.scroll_end)
            self.scroll_end = None
        self.scroll_origin = None

    def _cancel_motion(self):
        self._cancel_scroll_end()
        if self.animation is not None:
            self.after_cancel(self.animation)
            self.animation = None

    def _move_to(self, target):
        self.target = target
        if self.animation is None:
            self.animation = self.after(16, self._animate)

    def _animate(self):
        self.animation = None
        remaining = self.target - self.position
        if abs(remaining) < 0.004:
            self.position = self.target
            if self.scroll_end is None:
                self.position %= self.count
                self.target = self.position
        else:
            self.position += remaining * 0.24
            self.animation = self.after(16, self._animate)
        self._update_item()
        self._draw()

    def _update_item(self):
        index = math.floor(self.position + 0.5) % self.count if self.count else None
        if index != self.active_index or index is None:
            self.active_index = index
            self.item_changed(index)

    def _wheel(self, event):
        if self.count < 2 or self.drag_start is not None or not event.delta:
            return "break"
        if self.scroll_end is None:
            self.scroll_origin = math.floor(self.target + 0.5)
        else:
            self.after_cancel(self.scroll_end)
        change = max(-3, min(3, -event.delta / self.wheel_unit))
        self.scroll_end = self.after(130, self._settle_scroll)
        self._move_to(self.target + change)
        return "break"

    def _wheel_button(self, event):
        direction = {4: -1, 5: 1, 6: -1, 7: 1}.get(event.num)
        if direction is not None:
            return self.step(direction)

    def _settle_scroll(self):
        index = math.floor(self.target + 0.5)
        if index == self.scroll_origin and self.target != self.scroll_origin:
            index += 1 if self.target > self.scroll_origin else -1
        self.scroll_end = self.scroll_origin = None
        self._move_to(index)

    def _press(self, event):
        if self.count < 2:
            return
        self.focus_set()
        self._cancel_motion()
        self.target = self.position
        self.drag_start = (event.x, self.position)
        self.dragged = False
        self.configure(cursor="fleur")

    def _drag(self, event):
        if self.drag_start is None:
            return
        start_x, start_position = self.drag_start
        distance = start_x - event.x
        if self.dragged or abs(distance) >= 5:
            self.dragged = True
            spacing = max(1, self.winfo_width() * FOCAL_RATIO * math.tan(ITEM_ANGLE))
            self.position = self.target = start_position + distance / spacing
            self._update_item()
            self._draw()

    def _release(self, event):
        if self.drag_start is None:
            return
        start_x, start_position = self.drag_start
        self.drag_start = None
        self.configure(cursor="hand2")
        slot = math.floor(self.position + 0.5)
        if self.dragged:
            distance = start_x - event.x
            if slot == math.floor(start_position + 0.5) and abs(distance) >= 54:
                slot += 1 if distance > 0 else -1
        else:
            hit = self.find_overlapping(event.x, event.y, event.x, event.y)
            slot = next((self.frame_slots[item] for item in reversed(hit) if item in self.frame_slots), slot)
        self._move_to(slot)

    def _draw(self, event=None):
        self.delete("all")
        self.frame_slots.clear()
        width, height = self.winfo_width(), self.winfo_height()
        if width < 2 or height < 2:
            return

        colors = THEMES[self.theme]
        if not self.count:
            self.configure(background=colors["surface"])
            self.create_text(width / 2, height / 2, text=self.empty_message,
                             fill=colors["muted"], font=self.body_font)
            return

        ceiling, wall, shadow, floor, trim, mat = ROOM_COLORS[self.theme]
        focal = width * FOCAL_RATIO
        center_x, center_y = width / 2, height * 0.44
        self.configure(background=floor)

        # A level edge on the circular wall recedes toward each side of the view.
        # Sample the entire edge so ceiling and floor stay continuous as frames move.
        columns = [(width * step / 32, math.hypot(1, (width * step / 32 - center_x) / focal))
                   for step in range(33)]

        def edge(level):
            return [(x, center_y + height * level * perspective) for x, perspective in columns]

        def band(top, bottom, color):
            self.create_polygon(top + bottom[::-1], fill=color, outline="")

        ceiling_edge, wall_top = edge(-0.345), edge(-0.327)
        wall_bottom, floor_edge = edge(0.372), edge(0.394)
        band([(0, 0), (width, 0)], ceiling_edge, ceiling)
        band(ceiling_edge, wall_top, trim)
        band(wall_top, wall_bottom, wall)
        band(wall_bottom, floor_edge, trim)

        bay_half = math.tan(ITEM_ANGLE / 2)
        picture_half = min(bay_half * 0.72, 0.225 * height / focal)
        center_slot = math.floor(self.position + 0.5)

        for slot in range(center_slot - 2, center_slot + 3):
            angle = (slot - self.position) * ITEM_ANGLE
            sine, cosine = math.sin(angle), math.cos(angle)

            # Each flat frame is tangent to the ring. The observer is at its center.
            def project(x, y):
                depth = cosine - x * sine
                return center_x + focal * (sine + x * cosine) / depth, center_y + height * y / depth

            def panel(left, top, right, bottom, fill, outline=""):
                return self.create_polygon(*project(left, top), *project(right, top),
                                           *project(right, bottom), *project(left, bottom),
                                           fill=fill, outline=outline)

            if self.count == 1 and slot != center_slot:
                continue
            index = slot % self.count
            palette_index = index % len(PLACEHOLDER_COLORS)
            if index == self.count - 1 and index > 0 and palette_index == 0:
                palette_index = len(PLACEHOLDER_COLORS) // 2
            panel(-picture_half - 0.009, -0.279, picture_half + 0.022, 0.305, shadow)
            frame = panel(-picture_half - 0.013, -0.296, picture_half + 0.013, 0.292, mat, trim)
            panel(-picture_half, -0.27, picture_half, 0.266, PLACEHOLDER_COLORS[palette_index])
            self.frame_slots[frame] = slot

        if self.focus_get() == self:
            self.create_rectangle(1, 1, width - 1, height - 1, outline=colors["accent"], width=2)
