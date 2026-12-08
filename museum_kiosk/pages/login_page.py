"""Museum entry desk and its interactive ID badge."""

import math
import time
import tkinter as tk
from textwrap import wrap
from tkinter import font, ttk
from pathlib import Path

from PIL import Image, ImageTk

from museum_kiosk.museum_info import MUSEUM_NAME
from museum_kiosk.museum_i18n import TranslatedCanvas, translate


STAGE_COLORS = {
    "Light": ("#ffffff", "#f2f2f2", "#d2d2d2", "#aaaaaa", "#292929"),
    "Dark": ("#292929", "#161616", "#666666", "#090909", "#eeeeee"),
}
PASS_COLORS = {
    "Visitor": ("#f6e5e7", "#b51224"),
    "Employee": ("#eeeeee", "#8f0e1c"),
}
MUSEUM_NAME_LINES = wrap(MUSEUM_NAME, width=17)
MAX_HEADING_SIZE = 46


class LoginPage(ttk.Frame):
    """Welcome visitors and collect credentials for employee access."""

    def __init__(self, parent, styles, theme, visit, sign_in, role="Visitor"):
        super().__init__(parent)
        self.role = None
        self.visit = visit
        self.sign_in = sign_in
        self.name = tk.StringVar(self)
        self.password = tk.StringVar(self)
        self.status = tk.StringVar(self)
        self.display_scale = styles.scale

        self.columnconfigure(0, weight=5, uniform="entry")
        self.columnconfigure(1, weight=6, uniform="entry")
        self.rowconfigure(0, weight=1)

        panel = ttk.Frame(self, style="EntryDesk.TFrame", padding=(32, 16))
        self.panel = panel
        panel.grid(row=0, column=0, sticky="nsew")
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(0, weight=1)
        form = ttk.Frame(panel, style="EntryDesk.TFrame")
        form.grid(row=0, column=0, sticky="ew")
        form.columnconfigure(0, weight=1)

        self.welcome_font = font.Font(self, family=styles.heading_font[0], size=-MAX_HEADING_SIZE)
        self.measure_font = self.welcome_font.copy()
        self.heading_width = max(self.welcome_font.measure(line) for line in MUSEUM_NAME_LINES)
        self.heading_group = ttk.Frame(form, style="EntryDesk.TFrame")
        self.heading_group.grid(row=0, column=0, sticky="ew")
        self.logo_image = Image.open(Path(__file__).resolve().parents[2] / "assets" / "morgan-ampersand.png")
        self.logo = ttk.Label(self.heading_group, style="Panel.TLabel")
        self.logo.pack(side="left", padx=(0, styles.px(12)))
        self._resize_logo(styles)
        self.heading = ttk.Label(self.heading_group, text="\n".join(MUSEUM_NAME_LINES), style="Panel.TLabel",
                                 font=self.welcome_font)
        self.heading.pack(side="left", anchor="w")
        self.heading_group.bind("<Configure>", self._fit_heading)
        self.instructions = ttk.Label(form, style="Intro.Panel.TLabel", wraplength=255)
        self.instructions.grid(row=1, column=0, sticky="w", pady=(6, 12))

        role_picker = ttk.Frame(form, style="EntryDesk.TFrame")
        role_picker.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        role_picker.columnconfigure((0, 1), weight=1, uniform="pass")
        self.role_buttons = {}
        for column, option in enumerate(PASS_COLORS):
            button = ttk.Button(role_picker, text=option, command=lambda selected=option: self.select_role(selected))
            button.grid(row=0, column=column, sticky="ew", padx=(0, 4) if column == 0 else (4, 0))
            self.role_buttons[option] = button

        self.name_label = ttk.Label(form, text="Your name", style="Field.Panel.TLabel")
        self.name_label.grid(row=3, column=0, sticky="w", pady=(0, 5))
        self.name_entry = ttk.Entry(form, textvariable=self.name, font=styles.body_font, width=12)
        self.name_entry.grid(row=4, column=0, sticky="ew")

        self.password_label = ttk.Label(form, text="Password", style="Field.Panel.TLabel")
        self.password_label.grid(row=5, column=0, sticky="w", pady=(8, 5))
        self.password_entry = ttk.Entry(
            form, textvariable=self.password, font=styles.body_font, width=12, show="•"
        )
        self.password_entry.grid(row=6, column=0, sticky="ew")

        self.continue_button = ttk.Button(form, style="Primary.TButton", command=self._submit)
        self.continue_button.grid(row=7, column=0, sticky="ew", pady=(10, 0))
        status = ttk.Label(form, textvariable=self.status, style="Error.Panel.TLabel", wraplength=255)
        status.grid(row=8, column=0, sticky="ew", pady=(5, 0))

        self.badge = BadgeCanvas(self, theme, styles)
        self.badge.grid(row=0, column=1, sticky="nsew")
        self.name.trace_add("write", self._name_changed)
        self.password.trace_add("write", self._clear_status)
        self.name_entry.bind("<Return>", self._submit)
        self.password_entry.bind("<Return>", self._submit)
        self.select_role(role)

    def _fit_heading(self, event):
        self._fit_heading_width(event.width)

    def _fit_heading_width(self, width):
        maximum = round(MAX_HEADING_SIZE * self.display_scale)
        available = max(1, width - self.logo.winfo_reqwidth() - round(12 * self.display_scale) - 10)
        self.measure_font.configure(size=-maximum)
        measured = max(self.measure_font.measure(line) for line in MUSEUM_NAME_LINES)
        size = max(1, min(maximum, available * maximum // max(1, measured)))
        self.measure_font.configure(size=-size)
        while size > 1 and max(self.measure_font.measure(line) for line in MUSEUM_NAME_LINES) > available:
            size -= 1
            self.measure_font.configure(size=-size)
        if self.welcome_font.cget("size") != -size:
            self.welcome_font.configure(size=-size)
            self.heading.configure(font=self.welcome_font)

    def set_scale(self, styles):
        self.display_scale = styles.scale
        self._resize_logo(styles)
        self.logo.pack_configure(padx=(0, styles.px(12)))
        self.panel.configure(padding=(styles.px(32), styles.px(16)))
        self.name_entry.configure(font=styles.body_font)
        self.password_entry.configure(font=styles.body_font)
        self.instructions.configure(wraplength=styles.px(255))
        for name, base_size in (("name", 38), ("brand", 12), ("role", 11), ("hint", 13)):
            self.badge.fonts[name].configure(size=-styles.px(base_size))
        self.badge._draw_stage()
        self._fit_heading_width(self.heading.master.winfo_width())

    def _resize_logo(self, styles):
        size = styles.px(46)
        self.logo_photo = ImageTk.PhotoImage(self.logo_image.resize((size, size), Image.Resampling.LANCZOS), master=self)
        self.logo.configure(image=self.logo_photo)

    def select_role(self, role):
        if self.role == role:
            (self.name_entry if role == "Employee" else self.continue_button).focus_set()
            return
        self.role = role
        employee = role == "Employee"
        for option, button in self.role_buttons.items():
            button.configure(style="Selected.Pass.TButton" if option == role else "Pass.TButton")
        if employee:
            self.name_label.grid()
            self.name_entry.grid()
            self.password_label.grid()
            self.password_entry.grid()
        else:
            self.name_label.grid_remove()
            self.name_entry.grid_remove()
            self.password_label.grid_remove()
            self.password_entry.grid_remove()
            self.name.set("")
        self.password.set("")
        self.instructions.configure(text=(
            "Manage the museum collection."
            if employee else "Explore the collection and discover the museum."
        ))
        self.continue_button.configure(text="Sign in  →" if employee else "Explore collection  →")
        self.badge.set_pass(role, self.name.get())
        self.badge.nudge(0.75 if employee else -0.75)
        (self.name_entry if employee else self.continue_button).focus_set()

    def set_theme(self, theme):
        self.badge.set_theme(theme)

    def _name_changed(self, *_):
        name = self.name.get()
        uppercase = name.upper()
        if name != uppercase:
            cursor = self.name_entry.index("insert")
            self.name.set(uppercase)
            self.name_entry.icursor(len(name[:cursor].upper()))
        self._clear_status()
        self.badge.set_pass(self.role, uppercase)

    def _clear_status(self, *_):
        self.status.set("")

    def _submit(self, event=None):
        if self.role == "Visitor":
            self.visit()
            return "break"
        name = self.name.get().strip()
        password = self.password.get()
        if not name:
            self.status.set(translate("Enter your employee name."))
            self.name_entry.focus_set()
        elif not password:
            if event is not None and event.widget is self.name_entry:
                self.password_entry.focus_set()
                return "break"
            self.status.set(translate("Enter your employee password."))
            self.password_entry.focus_set()
        else:
            error = self.sign_in(name, password)
            if error:
                self.status.set(error)
                self.password_entry.focus_set()
                self.password_entry.selection_range(0, "end")
        return "break"


class BadgeCanvas(TranslatedCanvas):
    """Draw a lanyard and move the pass as a spring-loaded pendulum."""

    def __init__(self, parent, theme, styles):
        super().__init__(parent, width=1, height=1, highlightthickness=0, borderwidth=0,
                         cursor="hand2", takefocus=True)
        self.theme = theme
        self.role = "Visitor"
        self.name = ""
        self.name_lines = ()
        self.origin = (0, 0)
        self.scale = 1
        self.angle = -0.19
        self.velocity = 0
        self.drag_angle = None
        self.drag_offset = 0
        self.press_position = None
        self.tick_time = self.start_time = time.monotonic()
        self.fonts = {
            "name": font.Font(self, family=styles.heading_font[0], size=-38),
            "brand": font.Font(self, family=styles.body_font[0], size=-12, weight="bold"),
            "role": font.Font(self, family=styles.body_font[0], size=-11, weight="bold"),
            "hint": font.Font(self, family=styles.body_font[0], size=-13),
        }

        self.bind("<Configure>", self._draw_stage)
        self.bind("<ButtonPress-1>", self._grab)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<space>", lambda event: self.nudge(2.0))
        self.bind("<FocusIn>", self._draw_stage)
        self.bind("<FocusOut>", self._draw_stage)
        self.timer = self.after(33, self._tick)

    def destroy(self):
        self.after_cancel(self.timer)
        super().destroy()

    def set_theme(self, theme):
        self.theme = theme
        self._draw_stage()

    def set_pass(self, role, name):
        name = " ".join(name.split())
        if name and not self.name:
            self.nudge(0.32)
        self.role = role
        self.name = name
        self._fit_name()
        self._draw_badge()

    def nudge(self, velocity):
        self.velocity += velocity

    def _fit_name(self):
        name = self.name or ("VISITOR" if self.role == "Visitor" else "Your name")
        name_font = self.fonts["name"]
        line_width = 178 * self.scale
        for size in (39, 34, 29, 24, 20):
            name_font.configure(size=-max(1, round(size * self.scale)))
            if name_font.measure(name) <= line_width:
                self.name_lines = (name,)
                return
            for index, character in enumerate(name):
                if character == " ":
                    first, second = name[:index], name[index + 1:]
                    if max(name_font.measure(first), name_font.measure(second)) <= line_width:
                        self.name_lines = (first, second)
                        return

        if " " in name:
            first, second = name.split(" ", 1)
        else:
            first, second = name, ""
        self.name_lines = tuple(self._shorten(part, line_width) for part in (first, second) if part)

    def _shorten(self, text, width):
        measure = self.fonts["name"].measure
        if measure(text) <= width:
            return text
        end = min(len(text), 80)
        while end and measure(text[:end] + "…") > width:
            end -= 1
        return text[:end] + "…"

    def _grab(self, event):
        self.focus_set()
        self.press_position = (event.x, event.y)
        self.drag_angle = self.angle
        self.drag_offset = self.angle - self._pointer_angle(event)
        self.configure(cursor="fleur")

    def _pointer_angle(self, event):
        center_x = self.origin[0] + 245 * self.scale
        return math.atan2(center_x - event.x, max(75 * self.scale, event.y))

    def _drag(self, event):
        self.drag_angle = max(-0.74, min(0.74, self._pointer_angle(event) + self.drag_offset))

    def _release(self, event):
        self.drag_angle = None
        if self.press_position and math.dist(self.press_position, (event.x, event.y)) < 6:
            self.nudge(2.0 if self.angle < 0 else -2.0)
        self.press_position = None
        self.configure(cursor="hand2")

    def _tick(self):
        now = time.monotonic()
        dt = min(0.05, now - self.tick_time)
        self.tick_time = now
        if self.drag_angle is None:
            rest = -0.19 + 0.095 * math.sin((now - self.start_time) * 1.8)
            acceleration = 18 * (rest - self.angle) - 3.2 * self.velocity
        else:
            acceleration = 105 * (self.drag_angle - self.angle) - 15 * self.velocity
        self.velocity += acceleration * dt
        self.angle += self.velocity * dt
        self._draw_badge()
        self.timer = self.after(33, self._tick)

    def _draw_stage(self, event=None):
        width, height = self.winfo_width(), self.winfo_height()
        self.delete("stage")
        top, bottom, line, _, ink = STAGE_COLORS[self.theme]
        self.configure(background=bottom)
        self.scale = min(width / 490, height / 540, 1.45)
        self.origin = ((width - 490 * self.scale) / 2, max(0, (height - 540 * self.scale) / 2))
        top_rgb = bytes.fromhex(top[1:])
        bottom_rgb = bytes.fromhex(bottom[1:])
        for stripe in range(36):
            ratio = stripe / 35
            color = "#" + bytes(round(a + (b - a) * ratio) for a, b in zip(top_rgb, bottom_rgb)).hex()
            self.create_rectangle(0, height * stripe / 36, width, height * (stripe + 1) / 36,
                                  fill=color, outline="", tags="stage")

        center_x = width / 2
        center_y = self.origin[1] + 283 * self.scale
        for radius in (149, 154, 194):
            r = radius * self.scale
            self.create_oval(center_x - r, center_y - r, center_x + r, center_y + r,
                             outline=line, width=1, tags="stage")

        if self.focus_get() == self:
            self.create_rectangle(2, 2, width - 2, height - 2, outline=ink, width=2, tags="stage")
        for key, size in (("brand", 13), ("role", 11)):
            self.fonts[key].configure(size=-max(1, round(size * self.scale)))
        self._fit_name()
        self._draw_badge()

    def _draw_badge(self):
        self.delete("badge")
        scale = self.scale
        ox, oy = self.origin
        sine, cosine = math.sin(self.angle), math.cos(self.angle)
        degrees = -math.degrees(self.angle)
        swing = max(-0.75, min(0.75, self.angle))
        hook_x = ox + (245 - 96 * swing) * scale
        hook_y = oy + (128 - 32 * abs(swing)) * scale
        _, _, border, shadow, _ = STAGE_COLORS[self.theme]
        pass_color, accent = PASS_COLORS[self.role]

        def points(*coords, offset=(0, 0)):
            transformed = []
            for x, y in zip(coords[::2], coords[1::2]):
                transformed.extend((hook_x + (x * cosine - y * sine + offset[0]) * scale,
                                    hook_y + (x * sine + y * cosine + offset[1]) * scale))
            return transformed

        def plate(left, top, right, bottom, radius, fill, outline="", offset=(0, 0)):
            corners = (
                left, top + radius, left, top, left + radius, top,
                right - radius, top, right, top, right, top + radius,
                right, bottom - radius, right, bottom, right - radius, bottom,
                left + radius, bottom, left, bottom, left, bottom - radius,
            )
            self.create_polygon(*points(*corners, offset=offset), fill=fill, outline=outline,
                                width=max(1, scale), smooth=True, tags="badge")

        def label(x, y, text, color, face, anchor="center"):
            self.create_text(*points(x, y), text=text, fill=color, font=self.fonts[face],
                             angle=degrees, anchor=anchor, tags="badge")

        # The straps bend independently and meet behind the metal clip.
        for start, bow in ((143, -37), (358, 37)):
            strap = (ox + (start + (40 if bow < 0 else -40)) * scale, -40 * scale,
                     ox + (start - 13 * swing) * scale, oy + 25 * scale,
                     hook_x + (bow - 29 * swing) * scale, hook_y - 50 * scale,
                     hook_x, hook_y - 2 * scale)
            for dx, dy, weight, color in ((4, 6, 16, shadow), (0, 0, 14, "#444444"),
                                           (-1, 0, 1.5, "#999999")):
                shifted = [value + (dx if index % 2 == 0 else dy) * scale
                           for index, value in enumerate(strap)]
                self.create_line(*shifted, fill=color, width=max(1, weight * scale), smooth=True,
                                 capstyle="round", splinesteps=14, tags="badge")

        plate(-115, 12, 115, 330, 15, shadow, offset=(9, 13))
        plate(-115, 12, 115, 330, 15, "#ededed", border)
        plate(-110, 17, 110, 325, 12, "#f8f8f8", "#ffffff")
        plate(-102, 49, 102, 316, 6, "#ffffff", "#d6d6d6")
        plate(-99, 272, 99, 313, 4, pass_color)
        self.create_line(*points(-98, 269, 98, 269), fill="#dedede", tags="badge")

        plate(-20, 26, 20, 36, 5, "#cccccc", "#999999")
        plate(-9, -7, 9, 26, 5, "#aaaaaa", "#777777")
        plate(-5, -5, 5, 22, 3, "#e9e9e9")
        self.create_line(*points(-3, 18, -3, 27, 0, 31, 4, 27), fill="#777777",
                         width=max(1, 2 * scale), smooth=True, tags="badge")

        self.create_line(*points(-77, 95, -77, 84, -73, 79, -68, 77,
                                 -63, 79, -59, 84, -59, 95, -77, 95),
                         fill=accent, width=max(1, 2 * scale), joinstyle="round", tags="badge")
        for index, line in enumerate(MUSEUM_NAME_LINES):
            label(-48, 80 + index * 16, line.upper(), "#222222", "brand", anchor="w")
        self.create_line(*points(-79, 113, 79, 113), fill="#dedede", tags="badge")

        text_height = self.fonts["name"].metrics("linespace") / scale * 0.94
        for index, line in enumerate(self.name_lines):
            y = 190 + (index - (len(self.name_lines) - 1) / 2) * text_height
            label(0, y, line, accent if index or not self.name else "#222222", "name")
        label(0, 292, f"{self.role.upper()} PASS", accent, "role")
