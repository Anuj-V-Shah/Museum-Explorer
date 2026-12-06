"""A scroll-led architectural tour of the Morgan's public floors."""

import math
import time
import tkinter as tk
from dataclasses import dataclass
from tkinter import ttk

from museum_floors import (
    BUILDINGS, CENTRAL_PAVILION, EAST_WING, FLOORS, GLAZED_LINK, ROAD, SITE,
    WEST_WING, rectangle,
)
from museum_style import THEMES


TIMELINE_GUTTER = 60
SECTION_Y = 352
VAULT_LEFT = 154
VAULT_RIGHT = 279
FLOOR_THICKNESS = 13
FLOOR_TWO_SCROLL_FACTOR = 2.0

MODEL_COLORS = {
    "Light": {
        "stage": "#fffafa", "grid": "#f1e3e6", "guide": "#b77c87", "edge": "#824b58",
        "base": "#d8aab3", "paper": "#ffffff", "room": "#f4dce1", "selected": "#e66c7b",
        "stone": "#e5c3ca", "glass": "#ffd9df", "roof": "#fff0f2", "road": "#eedfe2",
        "site": "#faf1f3", "cut": "#bb7986", "stack": "#a94c5d",
    },
    "Dark": {
        "stage": "#1e151a", "grid": "#33252c", "guide": "#a87884", "edge": "#d4a3af",
        "base": "#674650", "paper": "#533942", "room": "#7b4f5b", "selected": "#e77d8d",
        "stone": "#a2707b", "glass": "#ca8291", "roof": "#b88290", "road": "#36262d",
        "site": "#2c1e24", "cut": "#815562", "stack": "#8e394b",
    },
}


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
        self.window_system = self.tk.call("tk", "windowingsystem")

        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="Explore the museum", font=(styles.heading_font[0], -35)).grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(header, text="Scroll or use ↑ and ↓ to tour each room. Drag the timeline to jump ahead.",
                  style="Muted.TLabel").grid(row=1, column=0, sticky="w")
        ttk.Button(header, text="← Back", command=go_back).grid(row=0, column=1, rowspan=2, sticky="e")

        self.model = CampusModel(self, styles, self.move_to)
        self.model.grid(row=1, column=0, sticky="nsew")
        self._bind_controls(self)
        self.set_theme(theme)

    def _bind_controls(self, widget):
        widget.bind("<MouseWheel>", self._wheel)
        if self.window_system == "x11":
            widget.bind("<Button-4>", lambda event: self._step(-1))
            widget.bind("<Button-5>", lambda event: self._step(1))
        widget.bind("<Up>", lambda event: self._step(-1))
        widget.bind("<Down>", lambda event: self._step(1))
        widget.bind("<Home>", lambda event: self.move_to(0))
        widget.bind("<End>", lambda event: self.move_to(LAST_STOP))
        for child in widget.winfo_children():
            self._bind_controls(child)

    def set_theme(self, theme):
        self.model.set_theme(theme)

    def focus_model(self):
        self.model.focus_set()

    def destroy(self):
        if self.animation is not None:
            self.after_cancel(self.animation)
        super().destroy()

    def move_to(self, position):
        self.target = max(0.0, min(LAST_STOP, position))
        if self.animation is None and self.position != self.target:
            self.tick_time = time.monotonic()
            self.animation = self.after(16, self._animate)
        return "break"

    def _step(self, direction):
        return self.move_to(stop_index(self.target) + direction)

    def _wheel(self, event):
        if not event.delta:
            return "break"
        units = event.delta / 120 if self.window_system != "aqua" or abs(event.delta) >= 120 else event.delta / 3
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
        self.model.show(self.position)


class CampusModel(tk.Canvas):
    """Draw one rotating campus model as its floors separate during the tour."""

    def __init__(self, parent, styles, move_to):
        super().__init__(parent, width=1, height=1, highlightthickness=1, borderwidth=0, takefocus=True)
        self.title_font = (styles.heading_font[0], -28)
        self.room_font = (styles.heading_font[0], -22)
        self.body_font = (styles.body_font[0], -15)
        self.caption_font = (styles.body_font[0], -12)
        self.label_font = (styles.body_font[0], -12, "bold")
        self.move_to = move_to
        self.position = 0.0
        self.dragging = False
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

    def _chapter_link(self):
        return next((tag for tag in self.gettags("current") if tag.startswith("chapter:")), "")

    def _hover(self, event):
        cursor = "hand2" if self._chapter_link() or self._on_track(event.x, event.y) else ""
        if self.cget("cursor") != cursor:
            self.configure(cursor=cursor)

    def _on_track(self, x, y):
        return (TIMELINE_GUTTER - 12 <= x <= self.winfo_width() - TIMELINE_GUTTER + 12
                and abs(y - (self.winfo_height() - 42)) <= 10)

    def _click(self, event):
        self.focus_set()
        if self._on_track(event.x, event.y):
            self.dragging = True
            self._drag(event)
            return
        tag = self._chapter_link()
        if tag:
            self.move_to(int(tag.split(":")[1]))

    def _drag(self, event):
        if self.dragging:
            span = self.winfo_width() - 2 * TIMELINE_GUTTER
            if span > 0:
                position = LAST_STOP * (event.x - TIMELINE_GUTTER) / span
                self.move_to(position)

    def _release(self, event):
        self._drag(event)
        self.dragging = False

    def _draw(self, event=None):
        width, height = self.winfo_width(), self.winfo_height()
        if width < 300 or height < 200:
            return
        self.delete("all")
        panel = min(260, max(202, round(width * 0.25)))
        scene_bottom = height - 67
        scene = (panel, 0, width, scene_bottom)
        stop = TOUR[stop_index(self.position)]

        for x in range(panel + 26, width, 26):
            self.create_line(x, 0, x, scene_bottom, fill=self.colors["grid"])
        for y in range(26, scene_bottom, 26):
            self.create_line(panel, y, width, y, fill=self.colors["grid"])

        self._draw_model(scene)
        self._draw_panel(panel, scene_bottom, stop)
        self._draw_timeline(width, height, stop)

    def _draw_model(self, scene):
        position = self.position / LAST_STOP
        opening = ramp(position, 0.0, 0.10)
        street = ramp(position, 0.78, 1.0)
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

    def _face(self, vertices, fill, outline=None):
        points = [coordinate for vertex in vertices for coordinate in self._point(*vertex)]
        self.create_polygon(*points, fill=fill, outline=self.colors["edge"] if outline is None else outline)

    def _line(self, start, end, fill, **options):
        self.create_line(*self._point(*start), *self._point(*end), fill=fill, **options)

    def _surface(self, outline, z, fill, edge=None):
        self._face([(x, y, z) for x, y in outline], fill, edge)

    def _elevation(self, left, right, y, low, high, fill, edge=None):
        self._face(((left, y, low), (right, y, low), (right, y, high), (left, y, high)), fill, edge)

    def _solid(self, outline, z, thickness, fill, side, edge=None):
        for (x1, y1), (x2, y2) in zip(outline, outline[1:] + outline[:1]):
            if self._project(x2, y2, z)[0] < self._project(x1, y1, z)[0]:
                self._face(((x1, y1, z), (x2, y2, z), (x2, y2, z - thickness),
                            (x1, y1, z - thickness)), side, edge)
        self._surface(outline, z, fill, edge)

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
        for room in floor.rooms:
            shape = tuple((x, blend(y, SECTION_Y, street)) for x, y in room.outline)
            fill = mix(colors["stage"], colors["room"], visibility)
            edge = mix(colors["stage"], colors["edge"], visibility * 0.6)
            self._surface(shape, z, fill, edge)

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
            fill = mix(colors["room"], colors["selected"], strength)
            shape = tuple((x, blend(y, SECTION_Y, street)) for x, y in room.outline)
            self._surface(shape, z, fill, colors["edge"])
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
        else:
            self.create_text(x, height - 19, text="Schematic 3D model", anchor="sw",
                             font=self.caption_font, fill=theme["muted"])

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
