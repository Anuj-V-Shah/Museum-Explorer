"""Main window and navigation for Museum Explorer."""

import csv
import math
import sys
import tkinter as tk
import time
from datetime import datetime
from pathlib import Path
from tkinter import ttk

if __package__ in (None, ""):
    # Allow IDEs to run this file directly, regardless of the working directory.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw, ImageTk

from museum_kiosk.pages.collection_page import CollectionPage
from museum_kiosk.pages.directions_page import DirectionsPage
from museum_kiosk.pages.floors_page import FloorsPage
from museum_kiosk.pages.login_page import LoginPage
from museum_kiosk.museum_collection import MuseumCollection
from museum_kiosk.museum_employees import MuseumEmployees
from museum_kiosk.museum_info import MUSEUM_NAME
from museum_kiosk.museum_routes import RESTROOM, RESTROOM_ITEM
from museum_kiosk.museum_style import MuseumStyle, THEMES
from museum_kiosk import museum_i18n
from museum_kiosk.pages.visitor_page import VisitorPage



class MuseumApp:
    """Build the main window and switch between its screens."""

    def __init__(self, root, collection=None, employees=None):
        self.root = root
        self.collection = collection if collection is not None else MuseumCollection()
        self.employees = employees if employees is not None else MuseumEmployees()
        self.login_page = None
        self.visitor_page = None
        self.collection_page = None
        self.guide_page = None
        self.guide_previous_focus = None
        self.compact_header = False
        self.window_scale = 1.0
        self.theme = "Light"
        self.audio_playing = False

        root.title(f"Museum Explorer | {MUSEUM_NAME}")
        root.geometry("1120x740")
        root.minsize(780, 580)
        self.styles = MuseumStyle(root)

        museum_i18n.language = "en"
        self._build_header()
        self.content = ttk.Frame(root, padding=(38, 26, 38, 34))
        self.content.pack(fill="both", expand=True)

        self.apply_theme()
        self.update_clock()
        self.show_home()
        root.bind("<Configure>", self._resize_window)
        root.bind("<F8>", self._toggle_audio)
        self._refresh_translations()

    def _build_header(self):
        root = self.root
        header = ttk.Frame(root, padding=(38, 17))
        header.pack(fill="x")
        header.columnconfigure((0, 2), weight=1, uniform="header_sides")
        self.header = header

        brand_group = ttk.Frame(header)
        brand_group.grid(row=0, column=0, sticky="w")
        badge = tk.Canvas(brand_group, width=38, height=38, highlightthickness=0,
                          borderwidth=0, takefocus=True, cursor="hand2")
        badge.grid(row=0, column=0, padx=(0, 10))
        self.home_badge = badge
        logo_path = Path(__file__).resolve().parent.parent / "assets" / "morgan-ampersand.png"
        self.logo_image = Image.open(logo_path)
        self._resize_logo()
        badge.bind("<Button-1>", lambda event: self._return_to_content())
        badge.bind("<Return>", lambda event: self._return_to_content())
        badge.bind("<space>", lambda event: self._return_to_content())
        self.brand = ttk.Label(brand_group, text=MUSEUM_NAME, style="Brand.TLabel", cursor="hand2")
        self.brand.grid(row=0, column=1, sticky="w")
        self.brand.bind("<Button-1>", lambda event: self._return_to_content())

        menu = ttk.Frame(header)
        menu.grid(row=0, column=1)
        self.menu = menu
        self.floors_button = ttk.Button(menu, text="3D Tour", command=self.show_floors, style="Header.TButton")
        self.floors_button.pack(side="left", padx=(0, 12))
        self.directions_button = ttk.Button(menu, text="Transit", command=self.show_directions,
                                            style="Header.TButton")
        self.directions_button.pack(side="left", padx=(0, 12))
        self.theme_button = ttk.Button(menu, command=self.toggle_theme, style="Header.TButton")
        self.theme_button.pack(side="left", padx=(0, 12))
        self.language_button = ttk.Button(menu, text="Español", style="Header.TButton",
                                          command=self.toggle_language)
        self.language_button.pack(side="left")
        self.audio_button = tk.Canvas(menu, highlightthickness=2, borderwidth=0,
                                      takefocus=True, cursor="hand2")
        self.audio_button.bind("<Button-1>", self._toggle_audio)
        self.audio_button.bind("<Return>", self._toggle_audio)
        self.audio_button.bind("<space>", self._toggle_audio)
        self.audio_button.bind("<FocusIn>", lambda event: self._draw_audio_button())
        self.audio_button.bind("<FocusOut>", lambda event: self._draw_audio_button())
        self._draw_audio_button()

        clock = ttk.Frame(header)
        self.clock = clock
        clock.grid(row=0, column=2, sticky="e")
        self.exit_button = ttk.Button(header, text="Exit museum", style="Exit.TButton",
                                      command=self.end_visit)
        self.date = ttk.Label(clock, style="ClockDate.TLabel")
        self.date.pack(anchor="e")
        self.time = ttk.Label(clock, style="ClockTime.TLabel")
        self.time.pack(anchor="e")
        header.bind("<Configure>", self._fit_header)
        self.header_rule = ttk.Frame(root, height=1, style="Rule.TFrame")
        self.header_rule.pack(fill="x")

    def _draw_audio_button(self):
        size = self.styles.px(36)
        inset = self.styles.px(4)
        s = size * 4 / 40
        colors = THEMES[self.theme]
        button = self.audio_button
        button.configure(width=size + 2 * inset, height=size + 2 * inset, background=colors["background"],
                         highlightbackground=colors["background"], highlightcolor=colors["text"])
        button.delete("all")
        icon = Image.new("RGBA", (size * 4, size * 4), (0, 0, 0, 0))
        draw = ImageDraw.Draw(icon)
        draw.ellipse((1*s, 1*s, 39*s, 39*s), fill=colors["accent"])
        draw.polygon([(9*s, 16*s), (14*s, 16*s), (21*s, 11*s), (21*s, 29*s),
                      (14*s, 24*s), (9*s, 24*s)], fill=colors["accent_text"])
        width = max(1, round(2*s))
        if self.audio_playing:
            draw.arc((20*s, 15*s, 29*s, 25*s), -55, 55, fill=colors["accent_text"], width=width)
            draw.arc((19*s, 11*s, 35*s, 29*s), -55, 55, fill=colors["accent_text"], width=width)
        else:
            draw.line((25*s, 16*s, 32*s, 24*s), fill=colors["accent_text"], width=width)
            draw.line((32*s, 16*s, 25*s, 24*s), fill=colors["accent_text"], width=width)
        icon = icon.resize((size, size), Image.Resampling.LANCZOS)
        self.audio_icon = ImageTk.PhotoImage(icon, master=button)
        button.create_image(inset + size / 2, inset + size / 2, image=self.audio_icon)

    def _audio_changed(self, playing):
        self.audio_playing = playing
        self._draw_audio_button()

    def _toggle_audio(self, event=None):
        if self.visitor_page is not None and (
            self.guide_page is None
            or (isinstance(self.guide_page, FloorsPage) and self.guide_page.route is not None
                and self.guide_page.route.destination != RESTROOM)
        ):
            self.visitor_page.toggle_audio()
        return "break"

    def _fit_header(self, event):
        compact = event.width < 1250 * self.window_scale
        if compact != self.compact_header:
            self.compact_header = compact
            self.brand.configure(text="The Morgan\nLibrary & Museum" if compact else MUSEUM_NAME)
            self._update_theme_button()
            self._show_date(datetime.now())
        self.header.configure(padding=(self.styles.px(24 if compact else 38), self.styles.px(17)))
        if self.visitor_page is not None:
            self.visitor_page.set_caption_right_margin(24 if compact else 38)

    def _resize_logo(self):
        size = self.styles.px(38)
        logo = self.logo_image.resize((size, size), Image.Resampling.LANCZOS)
        self.home_logo = ImageTk.PhotoImage(logo, master=self.home_badge)
        self.home_badge.configure(width=size, height=size)
        self.home_badge.delete("all")
        self.home_badge.create_image(0, 0, anchor="nw", image=self.home_logo)

    def _resize_window(self, event):
        if event.widget is not self.root:
            return
        scale = min(event.width / 1120, event.height / 740)
        scale = max(0.8, min(1.4, round(scale * 20) / 20))
        if scale == self.window_scale:
            return
        self.window_scale = scale
        self.styles.set_scale(scale)
        self.apply_theme()
        self._resize_logo()
        self._draw_audio_button()
        self._set_content_padding(self.visitor_page is not None)
        self.header.configure(padding=(self.styles.px(24 if self.compact_header else 38),
                                       self.styles.px(17)))
        for button in (self.floors_button, self.directions_button, self.theme_button):
            button.pack_configure(padx=(0, self.styles.px(12)))
        if self.visitor_page is not None:
            self.visitor_page.set_scale(self.styles)
            self.visitor_page.set_caption_right_margin(24 if self.compact_header else 38)
        if self.login_page is not None:
            self.login_page.set_scale(self.styles)
        if self.collection_page is not None:
            self.collection_page.set_scale(self.styles)
        if self.guide_page is not None:
            self.guide_page.set_scale(self.styles)

    def apply_theme(self):
        self.styles.apply(self.theme)
        self._draw_audio_button()
        self._update_theme_button()
        if self.login_page is not None:
            self.login_page.set_theme(self.theme)
        if self.visitor_page is not None:
            self.visitor_page.set_theme(self.theme)
        if self.collection_page is not None:
            self.collection_page.set_theme(self.theme)
        if self.guide_page is not None:
            self.guide_page.set_theme(self.theme)

    def _refresh_translations(self):
        museum_i18n.translate_tree(self.root)
        self.root.after(200, self._refresh_translations)

    def toggle_language(self):
        museum_i18n.language = "es" if museum_i18n.language == "en" else "en"
        self.language_button.configure(text="English" if museum_i18n.language == "es" else "Español")
        self._show_date(datetime.now())
        museum_i18n.translate_tree(self.root)
        if self.login_page is not None:
            self.login_page.status.set(museum_i18n.translate(self.login_page.status.get()))
            self.login_page.badge._draw_stage()
            self.login_page.badge._draw_badge()
        if self.visitor_page is not None:
            self.visitor_page.gallery._draw()
        if isinstance(self.guide_page, FloorsPage):
            self.guide_page.refresh_floor_choices()
            self.guide_page.model._draw()
        elif isinstance(self.guide_page, DirectionsPage):
            self.guide_page.map._draw_overlay()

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
        if museum_i18n.language == "es":
            months = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")
            days = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
            month = months[now.month - 1]
            date = f"{now.day} {month[:3] if self.compact_header else 'de ' + month} {now.year}"
            if not self.compact_header:
                date = f"{days[now.weekday()]}, {now.day} de {month} de {now.year}"
        else:
            month = now.strftime("%b" if self.compact_header else "%A, %B")
            date = f"{month} {now.day}, {now.year}"
        self.date.configure(text=date)

    def clear_page(self):
        self.audio_button.pack_forget()
        for widget in self.content.winfo_children():
            widget.destroy()
        self.login_page = None
        self.visitor_page = None
        self.collection_page = None

    def _set_content_padding(self, full_width=False):
        side = 0 if full_width else self.styles.px(38)
        self.content.configure(padding=(side, self.styles.px(26), side, self.styles.px(34)))

    def show_directions(self):
        self._show_guide(DirectionsPage, self.directions_button, DirectionsPage.focus_route)

    def show_floors(self):
        self._show_guide(FloorsPage, self.floors_button, FloorsPage.focus_model)
        self.guide_page.clear_route()

    def browse_by_location(self):
        self._show_guide(FloorsPage, self.floors_button, FloorsPage.focus_model)
        self.guide_page.start_browse(self.collection, self._open_browse_item, self._route_browse_item)

    def _open_browse_item(self, item):
        self.close_guide()
        self.visitor_page.all_items = self.collection.read_items()
        self.visitor_page._show_match(item)

    def _route_browse_item(self, item):
        if item == RESTROOM_ITEM:
            self.show_item_route(self.visitor_page.here_text.get(), item)
            return
        self._open_browse_item(item)
        self.visitor_page._open_route()

    def show_item_route(self, start, item):
        self._show_guide(FloorsPage, self.floors_button, FloorsPage.focus_model)
        self.guide_page.set_route(start, item)
        if self.visitor_page is not None and self.guide_page.route is not None and item != RESTROOM_ITEM:
            self.audio_button.pack(side="left", padx=(self.styles.px(12), 0))

    def _show_guide(self, page_type, button, focus):
        self.audio_button.pack_forget()
        if not isinstance(self.guide_page, page_type):
            if self.guide_page is None:
                focused = self.root.focus_get()
                self.guide_previous_focus = focused if focused not in (
                    self.floors_button, self.directions_button, self.theme_button, self.language_button,
                ) else None
                self.content.pack_forget()
            else:
                self.guide_page.destroy()
            self.guide_page = page_type(self.root, self.styles, self.theme, self.close_guide)
            if isinstance(self.guide_page, FloorsPage) and self.visitor_page is not None:
                self.guide_page.configure_browse(self.collection, self._open_browse_item, self._route_browse_item)
            self.guide_page.pack(fill="both", expand=True)
            self.guide_page.set_scale(self.styles)
        focus(self.guide_page)

    def close_guide(self):
        self.guide_page.destroy()
        self.guide_page = None
        self.content.pack(fill="both", expand=True)
        if self.visitor_page is not None:
            self.audio_button.pack(side="left", padx=(self.styles.px(12), 0))
        target = self.guide_previous_focus
        if target is None or not target.winfo_exists():
            target = (self.visitor_page.entry if self.visitor_page is not None else
                      self.collection_page.filter_entry if self.collection_page is not None else
                      self.login_page.name_entry if self.login_page.role == "Employee" else
                      self.login_page.continue_button)
        target.focus_set()
        self.guide_previous_focus = None

    def _return_to_content(self):
        if self.guide_page is not None:
            self.close_guide()

    def show_home(self, role="Visitor"):
        self.header.pack_forget()
        self.header_rule.pack_forget()
        self.exit_button.grid_remove()
        self.clock.grid_remove()
        self.brand.grid_remove()
        self.menu.grid_remove()
        self.clear_page()
        self._set_content_padding()
        self.login_page = LoginPage(
            self.content, self.styles, self.theme, self.show_search, self.sign_in_employee, role
        )
        self.login_page.pack(fill="both", expand=True)
        self.login_page.set_scale(self.styles)

    def sign_in_employee(self, name, password):
        try:
            employee = self.employees.authenticate(name, password)
        except (OSError, UnicodeError, csv.Error):
            return "Employee sign-in is unavailable. Check employees.csv."
        if employee is None:
            return "That name and password didn’t match."
        self.show_collection(employee)

    def show_collection(self, name):
        self.header.pack_forget()
        self.header_rule.pack_forget()
        self.exit_button.grid_remove()
        self.clear_page()
        self._set_content_padding()
        ttk.Button(self.content, text="← Sign out", style="EmployeeSignOut.TButton",
                   command=lambda: self.show_home("Employee")).pack(anchor="w")
        self.collection_page = CollectionPage(
            self.content, self.collection, name, self.styles.body_font, self.theme
        )
        self.collection_page.pack(fill="both", expand=True, pady=(12, 0))
        self.collection_page.set_scale(self.styles)

    def show_search(self):
        self._show_header()
        self.clock.grid_remove()
        self.brand.grid()
        self.menu.grid()
        self.exit_button.grid(row=0, column=2, sticky="e")
        self.clear_page()
        self._set_content_padding(full_width=True)
        self.visitor_page = VisitorPage(
            self.content, self.collection, self.styles, self.theme, self.end_visit,
            self.show_item_route, self._audio_changed, self.browse_by_location,
        )
        self.audio_button.pack(side="left", padx=(self.styles.px(12), 0))
        self.visitor_page.pack(fill="both", expand=True)
        self.visitor_page.set_caption_right_margin(24 if self.compact_header else 38)
        self.visitor_page.set_scale(self.styles)

    def _show_header(self):
        self.header.pack(fill="x", before=self.content)
        self.header_rule.pack(fill="x", before=self.content)

    def end_visit(self):
        """Play a short interlude before the next visitor uses the kiosk."""
        if self.guide_page is not None:
            self.close_guide()
        self.exit_button.grid_remove()
        self.clear_page()
        colors = THEMES[self.theme]
        background = colors["background"]
        curtain = tk.Canvas(self.root, background=background, highlightthickness=0, takefocus=True)
        curtain.place(x=0, y=0, relwidth=1, relheight=1)
        tk.Misc.tkraise(curtain)
        curtain.focus_set()
        curtain.bind("<Key>", lambda event: "break")
        started = time.monotonic()
        duration = 4.5
        rgb = tuple(int(background[index:index + 2], 16) for index in (1, 3, 5))

        def ease(value):
            value = max(0.0, min(1.0, value))
            return value * value * (3 - 2 * value)

        def fade(color, opacity):
            target = tuple(int(color[index:index + 2], 16) for index in (1, 3, 5))
            return "#{:02x}{:02x}{:02x}".format(
                *(round(bg + (fg - bg) * opacity) for bg, fg in zip(rgb, target)))

        def draw():
            if not curtain.winfo_exists():
                return
            elapsed = time.monotonic() - started
            if elapsed >= duration:
                curtain.destroy()
                self.show_home()
                return
            width, height = curtain.winfo_width(), curtain.winfo_height()
            cx, cy = width / 2, height * 0.43
            unit = min(width, height)
            entrance = ease(elapsed / 1.1)
            exit_fade = ease((duration - elapsed) / 0.65)
            opacity = entrance * exit_fade
            curtain.delete("all")

            # Fine lines and turning arcs recall the detailed animated mark in the reference.
            radius = min(unit * 0.25, 180)
            line_color = fade(colors["text"], 0.18 * opacity)
            accent_color = fade(colors["accent"], 0.7 * opacity)
            for index in range(3):
                r = radius * (0.78 + index * 0.15)
                sweep = (135 + index * 22) * entrance
                start = (elapsed * (14 if index % 2 == 0 else -10) + index * 95) % 360
                curtain.create_arc(cx-r, cy-r, cx+r, cy+r, start=start, extent=sweep,
                                   style="arc", outline=accent_color if index == 1 else line_color,
                                   width=2 if index == 1 else 1)
            for index in range(24):
                angle = 2 * math.pi * index / 24 + elapsed * 0.025
                inner = radius * 1.13
                outer = inner + (9 if index % 3 == 0 else 4) * entrance
                curtain.create_line(cx + math.cos(angle) * inner, cy + math.sin(angle) * inner,
                                    cx + math.cos(angle) * outer, cy + math.sin(angle) * outer,
                                    fill=line_color)

            size = max(72, min(118, round(unit * 0.16)))
            size = max(1, round(size * (0.88 + 0.12 * entrance)))
            logo = self.logo_image.resize((size, size), Image.Resampling.LANCZOS)
            curtain.logo = ImageTk.PhotoImage(
                Image.blend(Image.new("RGB", (size, size), rgb), logo, opacity), master=curtain)
            curtain.create_image(cx, cy, image=curtain.logo)

            text_opacity = ease((elapsed - 0.65) / 0.75) * exit_fade
            text_y = cy + radius * 1.3 + 30
            curtain.create_text(cx, text_y, text=museum_i18n.translate("Continue exploring"), fill=fade(colors["text"], text_opacity),
                                font=(self.styles.heading_font[0], -self.styles.px(32)))
            curtain.create_text(cx, text_y + self.styles.px(37), text="THE MORGAN LIBRARY & MUSEUM",
                                fill=fade(colors["muted"], text_opacity),
                                font=(self.styles.body_font[0], -self.styles.px(11), "bold"))
            line_width = min(width * 0.24, 175) * ease((elapsed - 0.3) / 1.0)
            y = min(height - 38, text_y + self.styles.px(70))
            curtain.create_line(cx - line_width, y, cx + line_width, y,
                                fill=fade(colors["accent"], 0.65 * opacity), width=1)
            curtain.after(33, draw)

        draw()


def main():
    root = tk.Tk()
    MuseumApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
