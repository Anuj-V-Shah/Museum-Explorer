"""Visitor search and a looping view of the museum collection."""

import csv
import math
import tkinter as tk
import time
from collections import OrderedDict
from pathlib import Path
from tkinter import messagebox, ttk

from PIL import Image, ImageFilter, ImageGrab, ImageOps, ImageTk

from museum_kiosk.museum_collection import CATEGORIES
from museum_kiosk.museum_floors import FLOORS
from museum_kiosk.museum_routes import LOCATIONS, route_for
from museum_kiosk.museum_speech import Speech
from museum_kiosk.museum_style import THEMES
from museum_kiosk.museum_i18n import TranslatedCanvas


PLACEHOLDER_COLORS = (
    "#b51224", "#8e1220", "#d23c4b", "#6c1720", "#c82638",
    "#a21c2a", "#e06470", "#791420",
)
COLLECTION_IMAGES = {
    "Kneeling Female Donor with Her Patron St. Anne": "female-donor.jpg",
    "Kneeling Male Donor with His Patron St. William of Maleval": "male-donor.jpg",
    "Madonna of the Magnificat": "madonna-magnificat.jpg",
    "Portrait of a Man with a Pink": "portrait-man-pink.jpg",
    "Madonna and Saints Adoring the Christ Child": "perugino-madonna.jpg",
    "St. John the Baptist": "st-john-baptist.jpg",
    "Lindau Gospels": "lindau-gospels.jpg",
    "Berthold Sacramentary": "berthold-sacramentary.jpg",
    "Caravaggio’s Boy with a Basket of Fruit in Focus": "caravaggio-boy-with-fruit.jpeg",
    "Study for the Dead Christ": "study-for-dead-christ.jpeg",
    "Sketching among the Ruins": "sketching-among-the-ruins.jpeg",
    "Hujar:Contact": "hujar-contact.jpeg",
    "Graphic Devotions: Late Medieval European Blockbooks": "graphic-devotions.jpeg",
    "Rembrandt’s Lions: Art and Exile in the Dutch Republic": "rembrandts-lions.jpeg",
    "Fantasy and Reality: The Art of Johan Tobias Sergel": "fantasy-and-reality.jpeg",
    "A Christmas Carol manuscript": "christmas-carol-manuscript.jpeg",
    "Sol LeWitt’s Wall Drawing 552D": "sol-lewitt-wall-drawing-552d.jpeg",
    "The Faun": "the-faun.jpeg",
    "St. Jerome Reading in an Italian Landscape": "st-jerome-reading.jpeg",
    "Maple Leaf Rag sheet music": "maple-leaf-rag.jpeg",
    "Ars moriendi blockbook": "ars-moriendi-blockbook.jpeg",
    "Bust of the Christ Child": "bust-of-the-christ-child.jpeg",
    "Virgin and Child with Saints Dominic and Barbara": "virgin-child-dominic-barbara.jpeg",
    "Portrait of a Knight of Malta": "portrait-knight-of-malta.jpeg",
    "Ragtime: Cakewalk in Pianoland": "ragtime-cakewalk.jpeg",
    "Come Together: 3,000 Years of Stories and Storytelling": "come-together.jpeg",
    "Giovanni Bellini’s Pietà Restored": "bellini-pieta-restored.jpeg",
    "Friends Who Came to See Me: Drawings from John Ashbery’s Collection": "friends-who-came-to-see-me.png",
    "Henry David Thoreau journal notebook": "thoreau-journal-notebook.jpeg",
}
IMAGE_DIR = Path(__file__).resolve().parents[2] / "assets" / "collection"
ROOM_COLORS = {
    "Light": ("#f4f4f4", "#ffffff", "#dedede", "#eeeeee", "#c9c9c9", "#ffffff"),
    "Dark": ("#171717", "#292929", "#101010", "#1d1d1d", "#666666", "#363636"),
}
ITEM_ANGLE = 0.49
FOCAL_RATIO = 0.70
class VisitorPage(ttk.Frame):
    """Display the current item and let visitors jump to an item by name."""

    def __init__(self, parent, collection, styles, theme, end_visit, show_route=None, audio_changed=None,
                 browse_location=None):
        super().__init__(parent)
        self.collection = collection
        self.show_route = show_route
        self.speech = Speech()
        self.audio_changed = audio_changed or (lambda playing: None)
        self.bind("<Destroy>", self._stop_speech_on_destroy, add="+")
        self.styles = styles
        self.caption_right_margin = 38
        self.items = []
        self.all_items = []
        self.search_text = tk.StringVar(self)
        self.suggestion_items = []
        self._filling_search = False
        self.category_text = tk.StringVar(self, value="All categories")
        self.here_text = tk.StringVar(self, value="Gilbert Court · Floor 1")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        toolbar = ttk.Frame(self)
        self.toolbar = toolbar
        toolbar.grid(row=1, column=0, sticky="ew", padx=styles.px(38), pady=(14, 12))
        toolbar.columnconfigure(3, weight=1)
        self.collection_heading = ttk.Label(toolbar, text="Collection", style="Section.TLabel")
        self.collection_heading.grid(row=0, column=0, sticky="w")
        self.category_group = ttk.Frame(toolbar)
        self.category_group.columnconfigure(0, weight=1)
        self.category_group.grid(row=0, column=1, sticky="ew", padx=(18, 20))
        self.category_box = ttk.Combobox(self.category_group, textvariable=self.category_text, state="readonly",
                                         style="Browse.TCombobox", font=styles.body_font, width=23)
        self.category_box.grid(row=0, column=0, sticky="ew")
        self.browse_button = ttk.Button(self.category_group, text="Browse by location", command=browse_location)
        self.browse_button.grid(row=0, column=1, padx=(8, 0))
        self.category_box.bind("<<ComboboxSelected>>", self._filter_category)
        self.item_label = ttk.Label(toolbar, text="Item name")
        self.item_label.grid(row=0, column=2, padx=(16, 8))
        self.entry = ttk.Entry(toolbar, textvariable=self.search_text, font=styles.body_font, width=19)
        self.entry.grid(row=0, column=3, sticky="ew", padx=(0, 8))
        self.entry.bind("<Return>", self._search)
        self.entry.bind("<Down>", self._focus_suggestions)
        self.entry.bind("<Tab>", self._complete_suggestion)
        self.entry.bind("<Escape>", self._hide_suggestions)
        self.search_text.trace_add("write", self._suggest)
        self.search_button = ttk.Button(toolbar, text="Search", style="Primary.TButton",
                                        command=self._search)
        self.search_button.grid(row=0, column=4)
        self.suggestions = tk.Listbox(toolbar, height=5, font=styles.body_font,
                                      exportselection=False, activestyle="none", takefocus=True)
        self.suggestions.grid(row=1, column=3, columnspan=2, sticky="ew", pady=(4, 0))
        self.suggestions.grid_remove()
        self.suggestions.bind("<ButtonRelease-1>", self._choose_suggestion)
        self.suggestions.bind("<Return>", self._choose_suggestion)
        self.suggestions.bind("<Escape>", self._hide_suggestions)
        self.search_message = ttk.Label(toolbar, style="Muted.TLabel", wraplength=450)
        self.search_message.grid(row=2, column=0, columnspan=5, sticky="e", pady=(6, 0))
        self.search_message.grid_remove()
        self.toolbar_compact = False
        toolbar.bind("<Configure>", self._fit_toolbar)

        self.gallery = GalleryCanvas(self, theme, styles, self._show_item)
        self.gallery.grid(row=2, column=0, sticky="nsew")

        caption = ttk.Frame(self, style="EntryDesk.TFrame", padding=(18, 10, 0, 10))
        self.caption = caption
        caption.grid(row=3, column=0, sticky="ew", padx=(styles.px(38), styles.px(38)))
        caption.columnconfigure(0, weight=1)
        self.title = ttk.Label(caption, style="Panel.TLabel", font=(styles.heading_font[0], -27))
        self.title.grid(row=0, column=0, sticky="w")
        self.location = ttk.Label(caption, style="Intro.Panel.TLabel")
        self.location.grid(row=1, column=0, sticky="w")
        self.description = ttk.Label(caption, style="Panel.TLabel", justify="left")
        self.description.grid(row=2, column=0, sticky="nw", pady=(6, 0))
        self.route_button = ttk.Button(caption, text="Show directions →", style="CollectionDirections.TButton",
                                       command=self._open_route)
        self.route_button.grid(row=0, column=1, rowspan=3, sticky="e", padx=(20, 0), pady=(12, 0))
        self.route_popup = None
        self.route_label = ttk.Label(caption, style="Panel.TLabel", justify="left")
        self.route_label.grid(row=4, column=0, columnspan=2, sticky="w", pady=(7, 0))
        self.route_label.grid_remove()
        caption.bind("<Configure>", self._fit_caption)

        self.arrows = []
        for direction, label in ((-1, "←"), (1, "→")):
            button = ttk.Button(self.gallery, text=label, style="GalleryArrow.TButton",
                                command=lambda step=direction: self.gallery.step(step))
            button.bind("<Left>", lambda event: self.gallery.step(-1))
            button.bind("<Right>", lambda event: self.gallery.step(1))
            self.arrows.append(button)
        self.set_start(self.here_text.get())

        try:
            self.all_items = collection.read_items()
            self.items = self.all_items
        except (OSError, UnicodeError, csv.Error):
            self._reset_gallery(empty_message="Could not read museum.csv.")
        else:
            present = {item["Category"] for item in self.all_items}
            self.category_box.configure(values=("All categories", *(category for category in CATEGORIES
                                                                      if category in present)))
            self._reset_gallery()
        self.set_theme(theme)
        self.entry.focus_set()

    def set_theme(self, theme):
        self.gallery.set_theme(theme)
        colors = THEMES[theme]
        self.suggestions.configure(background=colors["surface"], foreground=colors["text"],
                                   selectbackground=colors["accent"],
                                   selectforeground=colors["accent_text"],
                                   highlightbackground=colors["border"],
                                   highlightcolor=colors["accent"], relief="flat")

    def set_scale(self, styles):
        px = styles.px
        self.category_box.configure(font=styles.body_font)
        self.entry.configure(font=styles.body_font)
        self.suggestions.configure(font=styles.body_font)
        self.gallery.body_font = styles.body_font
        self.gallery._draw()
        self.title.configure(font=(styles.heading_font[0], -px(27)))
        self.caption.configure(padding=(px(18), px(10), 0, px(10)))
        self.caption.grid_configure(padx=(px(38), px(self.caption_right_margin)))
        self.toolbar.grid_configure(padx=(px(38), px(self.caption_right_margin)), pady=(px(14), px(12)))
        self._fit_toolbar_width(self.toolbar.winfo_width())

    def set_caption_right_margin(self, margin):
        self.caption_right_margin = margin
        self.caption.grid_configure(padx=(self.styles.px(38), self.styles.px(margin)))
        self.toolbar.grid_configure(padx=(self.styles.px(38), self.styles.px(margin)))

    def _fit_caption(self, event):
        text_width = max(1, event.width - self.route_button.winfo_reqwidth() - self.styles.px(56))
        self.title.configure(wraplength=text_width)
        self.description.configure(wraplength=text_width)
        self.route_label.configure(wraplength=max(1, event.width - 36))

    def _fit_toolbar(self, event):
        self._fit_toolbar_width(event.width)

    def _fit_toolbar_width(self, width):
        compact = width < 1010 * self.styles.scale
        if compact == self.toolbar_compact:
            return
        suggestions_visible = bool(self.suggestions.winfo_manager())
        message_visible = bool(self.search_message.winfo_manager())
        self.toolbar_compact = compact
        self.toolbar.columnconfigure(1, weight=1 if compact else 0)
        self.toolbar.columnconfigure(3, weight=0 if compact else 1)
        if compact:
            self.category_group.grid_configure(row=0, column=1, columnspan=2, padx=(18, 0))
            self.item_label.grid_configure(row=1, column=0, padx=(0, 8), pady=(8, 0))
            self.entry.grid_configure(row=1, column=1, columnspan=2, padx=(0, 8), pady=(8, 0))
            self.search_button.grid_configure(row=1, column=3, pady=(8, 0))
            self.suggestions.grid_configure(row=2, column=1, columnspan=3)
            self.search_message.grid_configure(row=3, column=0, columnspan=4)
        else:
            self.category_group.grid_configure(row=0, column=1, columnspan=1, padx=(18, 20))
            self.item_label.grid_configure(row=0, column=2, padx=(16, 8), pady=0)
            self.entry.grid_configure(row=0, column=3, columnspan=1, padx=(0, 8), pady=0)
            self.search_button.grid_configure(row=0, column=4, pady=0)
            self.suggestions.grid_configure(row=1, column=3, columnspan=2)
            self.search_message.grid_configure(row=2, column=0, columnspan=5)
        if not suggestions_visible:
            self.suggestions.grid_remove()
        if not message_visible:
            self.search_message.grid_remove()

    def _reset_gallery(self, index=0, empty_message="The collection is empty."):
        multiple = len(self.items) > 1
        if multiple:
            self.arrows[0].place(relx=0.02, rely=0.5, anchor="w")
            self.arrows[1].place(relx=0.98, rely=0.5, anchor="e")
        else:
            for arrow in self.arrows:
                arrow.place_forget()
        self.gallery.show(self.items, index, empty_message)

    def _show_item(self, index):
        self._stop_audio()
        item = self.items[index] if self.items else {}
        self.title.configure(text=item.get("Item", ""))
        if item.get("OnView") == "Yes":
            self.location.configure(text=f"On view in {item.get('Location', '')}")
        else:
            self.location.configure(text=f"Location: {item.get('Location', '')}")
        self.description.configure(text=item.get("Description", ""))
        self._update_directions()

    def _stop_speech_on_destroy(self, event):
        if event.widget is self:
            self.speech.stop()

    def _stop_audio(self):
        self.speech.stop()
        self.audio_changed(False)

    def toggle_audio(self):
        if self.speech.process is not None and self.speech.process.poll() is None:
            self._stop_audio()
        else:
            self._hear_item()

    def _hear_item(self):
        item = self.items[self.gallery.active_index] if self.items and self.gallery.active_index is not None else None
        if not item:
            messagebox.showinfo("Audio", "No item is selected.", parent=self)
            return
        parts = [item.get("Item", ""), self.location.cget("text"), item.get("Description", "")]
        route = route_for(self.here_text.get(), item)
        if route is None:
            parts.append("Directions are unavailable for this item.")
        else:
            parts.append(f"Starting at {route.points[0].name}, {FLOORS[route.points[0].floor].name}.")
            for previous, point in zip(route.points, route.points[1:]):
                if previous.floor != point.floor:
                    parts.append(f"Take the elevator or stairs to {FLOORS[point.floor].name}.")
                else:
                    parts.append(f"Continue to {point.name}.")
            parts.append("Look for this item in the room.")
        try:
            process = self.speech.speak(" ".join(part for part in parts if part))
        except OSError:
            messagebox.showerror("Audio", "Audio unavailable. Check the system speech engine.", parent=self)
            return
        self.audio_changed(True)
        self.after(250, lambda: self._check_audio(process))

    def _check_audio(self, process):
        if self.speech.process is not process:
            return
        result = process.poll()
        if result is None:
            self.after(250, lambda: self._check_audio(process))
        else:
            self.speech.process = None
            self.audio_changed(False)
            if result != 0:
                messagebox.showerror("Audio", "Audio unavailable. Check the system speech engine.", parent=self)

    def _update_directions(self, event=None):
        item = self.items[self.gallery.active_index] if self.items and self.gallery.active_index is not None else {}
        route = route_for(self.here_text.get(), item) if item else None
        if item and route is None:
            self.route_label.configure(text="Directions unavailable for this item")
            self.route_label.grid()
        else:
            self.route_label.grid_remove()
        available = route is not None and self.show_route is not None
        self.route_button.state(["!disabled"] if available else ["disabled"])

    def set_start(self, location):
        self.here_text.set(location)
        self._update_directions()

    def _open_route(self):
        item = self.items[self.gallery.active_index] if self.items and self.gallery.active_index is not None else None
        if item is None or self.show_route is None or route_for(self.here_text.get(), item) is None:
            return
        if self.route_popup is not None and self.route_popup.winfo_exists():
            self.route_popup.lift()
            return
        parent = self.winfo_toplevel()
        parent.update_idletasks()
        width, height = parent.winfo_width(), parent.winfo_height()
        left, top = parent.winfo_rootx(), parent.winfo_rooty()
        try:
            captured = ImageGrab.grab(bbox=(left, top, left + width, top + height))
            captured = captured.convert("RGB").resize((width, height), Image.Resampling.LANCZOS)
            blurred = captured.filter(ImageFilter.GaussianBlur(self.styles.px(9)))
        except (OSError, ValueError, RuntimeError):
            blurred = None
        backdrop = tk.Canvas(parent, highlightthickness=0, borderwidth=0)
        backdrop.place(x=0, y=0, relwidth=1, relheight=1)
        if blurred is not None:
            backdrop.image = ImageTk.PhotoImage(blurred, master=backdrop)
            backdrop.create_image(0, 0, anchor="nw", image=backdrop.image)
        else:
            backdrop.configure(background=THEMES[self.gallery.theme]["background"])
            backdrop.create_rectangle(0, 0, width, height, fill=THEMES[self.gallery.theme]["muted"], outline="")
        popup = tk.Toplevel(self)
        self.route_popup = popup
        popup.title("Directions")
        popup.transient(self.winfo_toplevel())
        popup.resizable(False, False)
        frame = ttk.Frame(popup, padding=self.styles.px(24))
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        ttk.Label(frame, text="Directions", style="Section.TLabel").grid(row=0, column=0)
        ttk.Label(frame, text="Item location", style="Field.Panel.TLabel").grid(row=1, column=0, sticky="w", pady=(16, 2))
        route = route_for(self.here_text.get(), item)
        destination = f"{item.get('Location', '')} · {FLOORS[route.points[-1].floor].name}"
        ttk.Label(frame, text=destination, wraplength=self.styles.px(420)).grid(row=2, column=0, sticky="w")
        ttk.Label(frame, text="You are here", style="Field.Panel.TLabel").grid(row=3, column=0, sticky="w", pady=(16, 2))
        selected = tk.StringVar(popup, value=self.here_text.get())
        ttk.Label(frame, textvariable=selected, wraplength=self.styles.px(420)).grid(row=4, column=0, sticky="w")
        picker = ttk.Combobox(frame, textvariable=selected, values=LOCATIONS, state="readonly",
                              style="Browse.TCombobox", font=self.styles.body_font, width=34)

        def change_location():
            picker.grid(row=5, column=0, sticky="ew", pady=(8, 0))
            picker.focus_set()

        ttk.Button(frame, text="Change location", style="ChangeLocation.TButton",
                   command=change_location).grid(row=6, column=0, pady=(8, 0))
        actions = ttk.Frame(frame)
        actions.grid(row=7, column=0, sticky="ew", pady=(20, 0))
        actions.columnconfigure(0, weight=2, uniform="direction_actions")
        actions.columnconfigure(1, weight=3, uniform="direction_actions")
        ttk.Button(actions, text="← Cancel", style="DirectionsAction.TButton", command=popup.destroy).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        def show_directions():
            location = selected.get()
            popup.destroy()
            self.route_popup = None
            self.set_start(location)
            self.show_route(location, item)

        confirm = ttk.Button(actions, text="Show directions →", style="DirectionsAction.TButton", command=show_directions)
        confirm.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        def remove_backdrop(event):
            if event.widget is popup and backdrop.winfo_exists():
                backdrop.destroy()
        popup.bind("<Destroy>", remove_backdrop, add="+")
        popup.bind("<Escape>", lambda event: popup.destroy())
        popup.update_idletasks()
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - popup.winfo_reqwidth()) // 2)
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - popup.winfo_reqheight()) // 2)
        popup.geometry(f"+{x}+{y}")
        popup.grab_set()
        popup.focus_set()

    def _filter_category(self, event=None):
        category = self.category_text.get()
        self._filling_search = True
        self.search_text.set("")
        self._filling_search = False
        self._hide_suggestions()
        self.items = ([item for item in self.all_items if item.get("Category") == category]
                      if category != "All categories" else self.all_items)
        self._reset_gallery(empty_message="No items in this category yet.")

    def _matching_items(self, query, items):
        query = " ".join(query.casefold().split())
        category = self.category_text.get()
        matches = [item for item in items if query in " ".join(item.get("Item", "").casefold().split())]
        return sorted(matches, key=lambda item: (
            item.get("Item", "").casefold() != query,
            item.get("Category") != category if category != "All categories" else False,
            not item.get("Item", "").casefold().startswith(query),
            item.get("Item", "").casefold(),
        ))

    def _suggest(self, *_):
        if self._filling_search:
            return
        self.search_message.grid_remove()
        query = self.search_text.get().strip()
        self.suggestion_items = self._matching_items(query, self.all_items)[:6] if query else []
        self.suggestions.delete(0, "end")
        for item in self.suggestion_items:
            self.suggestions.insert("end", item["Item"])
        if self.suggestion_items:
            self.suggestions.configure(height=len(self.suggestion_items))
            self.suggestions.grid()
        else:
            self.suggestions.grid_remove()

    def _hide_suggestions(self, event=None):
        self.suggestions.grid_remove()
        self.suggestion_items = []
        if event is not None and event.widget == self.suggestions:
            self.entry.focus_set()
        return "break"

    def _focus_suggestions(self, event=None):
        if self.suggestion_items:
            self.suggestions.selection_clear(0, "end")
            self.suggestions.selection_set(0)
            self.suggestions.activate(0)
            self.suggestions.focus_set()
            return "break"

    def _complete_suggestion(self, event=None):
        if self.suggestion_items:
            self._show_match(self.suggestion_items[0])
            return "break"

    def _choose_suggestion(self, event=None):
        selection = self.suggestions.curselection()
        if selection:
            self._show_match(self.suggestion_items[selection[0]])
            self.entry.focus_set()
        return "break"

    def _show_match(self, item):
        self._filling_search = True
        self.search_text.set(item["Item"])
        self._filling_search = False
        self._hide_suggestions()
        self.search_message.grid_remove()
        self.category_text.set(item["Category"])
        self.items = [candidate for candidate in self.all_items
                      if candidate.get("Category") == item["Category"]]
        self._reset_gallery(self.items.index(item))

    def _search(self, event=None):
        name = self.search_text.get().strip()
        if not name:
            self._show_search_message("Enter the name of the item you want to find.")
            return "break"

        try:
            self.all_items = self.collection.read_items()
            matches = self._matching_items(name, self.all_items)
        except (OSError, UnicodeError, csv.Error):
            self._show_search_message("Could not read museum.csv.")
        else:
            if matches:
                self._show_match(matches[0])
            else:
                self._hide_suggestions()
                self._show_search_message("No matching items found. Try a shorter title or another word.")
        return "break"

    def _show_search_message(self, message):
        self.search_message.configure(text=message)
        self.search_message.grid()


class GalleryCanvas(TranslatedCanvas):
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
        self.items = []
        self.image_originals = {}
        self.image_cache = OrderedDict()
        self.image_composites = {}
        self.draw_images = []
        self.drag_start = None
        self.dragged = False
        self.animation = None
        self.last_animation_time = None
        self.drag_draw = None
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

    def show(self, items, index, empty_message):
        self._cancel_motion()
        self.drag_start = None
        self.items = items
        self.count = len(items)
        self.position = self.target = index
        self.active_index = None
        self.empty_message = empty_message
        self.configure(cursor="hand2" if self.count > 1 else "", takefocus=self.count > 1)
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
        self.last_animation_time = None
        if self.drag_draw is not None:
            self.after_cancel(self.drag_draw)
            self.drag_draw = None

    def _move_to(self, target):
        self.target = target
        if self.animation is None:
            self.last_animation_time = time.monotonic()
            self.animation = self.after(16, self._animate)

    def _animate(self):
        self.animation = None
        now = time.monotonic()
        elapsed = min(0.1, now - self.last_animation_time)
        self.last_animation_time = now
        remaining = self.target - self.position
        if abs(remaining) < 0.004:
            self.position = self.target
            if self.scroll_end is None:
                self.position %= self.count
                self.target = self.position
        else:
            self.position += remaining * (1 - 0.76 ** (elapsed / 0.016))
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
            if self.drag_draw is None:
                self.drag_draw = self.after(16, self._draw_drag)

    def _draw_drag(self):
        self.drag_draw = None
        self._draw()

    def _release(self, event):
        if self.drag_start is None:
            return
        start_x, start_position = self.drag_start
        self.drag_start = None
        if self.drag_draw is not None:
            self.after_cancel(self.drag_draw)
            self.drag_draw = None
            self._draw()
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
        self.draw_images = []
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
            placeholder = panel(-picture_half, -0.27, picture_half, 0.266, PLACEHOLDER_COLORS[palette_index])
            self.frame_slots[frame] = slot
            self.frame_slots[placeholder] = slot

            item = self.items[index]
            filename = COLLECTION_IMAGES.get(item.get("Item", ""))
            corners = (project(-picture_half, -0.27), project(picture_half, -0.27),
                       project(picture_half, 0.266), project(-picture_half, 0.266))
            if max(x for x, _ in corners) < 0 or min(x for x, _ in corners) > width:
                continue
            frame_size = (max(1, round(2 * picture_half * focal)), max(1, round(0.536 * height)))
            photo = self._photo(filename, corners, frame_size) if filename else None
            if photo is not None:
                image, x, y = photo
                self.draw_images.append(image)
                picture = self.create_image(x, y, image=image, anchor="nw")
                self.frame_slots[picture] = slot
            else:
                x, y = project(0, -0.04)
                available_width = max(40, abs(corners[1][0] - corners[0][0]) * 0.78)
                label = self.create_text(x, y, text=item.get("Item", ""), fill="white",
                                         font=self.body_font, width=available_width, justify="center")
                self.frame_slots[label] = slot
                x, y = project(0, 0.15)
                label = self.create_text(x, y, text="Image unavailable", fill="white", font=self.body_font,
                                         width=available_width, justify="center")
                self.frame_slots[label] = slot

        if self.count > 1:
            self.create_text(width / 2, height - 18, text="Swipe to browse",
                             fill=colors["muted"], font=self.body_font)
        if self.focus_get() == self:
            self.create_rectangle(1, 1, width - 1, height - 1, outline=colors["accent"], width=2)

    def _photo(self, filename, corners, frame_size):
        # Transform only the visible part of a frame, especially at the screen edges.
        left = max(0, math.floor(min(x for x, _ in corners)))
        top = max(0, math.floor(min(y for _, y in corners)))
        right = min(self.winfo_width(), math.ceil(max(x for x, _ in corners)))
        bottom = min(self.winfo_height(), math.ceil(max(y for _, y in corners)))
        width, height = right - left, bottom - top
        if width < 1 or height < 1:
            return None
        points = tuple((round(x - left, 1), round(y - top, 1)) for x, y in corners)
        key = (filename, width, height, points, frame_size)
        if key not in self.image_cache:
            try:
                if filename not in self.image_originals:
                    with Image.open(IMAGE_DIR / filename) as image:
                        original = ImageOps.exif_transpose(image).convert("RGB")
                        original.thumbnail((1400, 1400), Image.Resampling.LANCZOS)
                        self.image_originals[filename] = original
                # Prepare the artwork and backdrop only when the frame size changes.
                # Animation frames can then reuse it for the perspective transform.
                composite_key = (filename, frame_size)
                if composite_key not in self.image_composites:
                    original = self.image_originals[filename]
                    image = ImageOps.fit(original, frame_size, Image.Resampling.LANCZOS)
                    image = image.filter(ImageFilter.GaussianBlur(max(3, frame_size[0] / 25)))
                    artwork = ImageOps.contain(original, frame_size, Image.Resampling.LANCZOS)
                    image.paste(artwork, ((frame_size[0] - artwork.width) // 2,
                                          (frame_size[1] - artwork.height) // 2))
                    if len(self.image_composites) >= 32:
                        self.image_composites.clear()
                    self.image_composites[composite_key] = image.convert("RGBA")
                image = self.image_composites[composite_key]
                source_width, source_height = frame_size
                target = ((0, 0), (source_width, 0), (source_width, source_height), (0, source_height))
                coefficients = self._perspective_coefficients(points, target)
                image = image.transform((width, height), Image.Transform.PERSPECTIVE,
                                        coefficients, Image.Resampling.BILINEAR)
                self.image_cache[key] = ImageTk.PhotoImage(image, master=self)
                if len(self.image_cache) > 24:
                    self.image_cache.popitem(last=False)
            except (OSError, ValueError, ZeroDivisionError):
                return None
        else:
            self.image_cache.move_to_end(key)
        return self.image_cache[key], left, top

    @staticmethod
    def _perspective_coefficients(points, target):
        """Map the projected frame back to the rectangular source image."""
        matrix = []
        for (x, y), (u, v) in zip(points, target):
            matrix.append([x, y, 1, 0, 0, 0, -u * x, -u * y, u])
            matrix.append([0, 0, 0, x, y, 1, -v * x, -v * y, v])
        for column in range(8):
            pivot = max(range(column, 8), key=lambda row: abs(matrix[row][column]))
            matrix[column], matrix[pivot] = matrix[pivot], matrix[column]
            scale = matrix[column][column]
            if abs(scale) < 1e-10:
                raise ValueError("Degenerate frame")
            matrix[column] = [value / scale for value in matrix[column]]
            for row in range(8):
                if row != column:
                    factor = matrix[row][column]
                    matrix[row] = [a - factor * b for a, b in zip(matrix[row], matrix[column])]
        return tuple(row[-1] for row in matrix)
