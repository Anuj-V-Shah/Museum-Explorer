import csv
import tkinter as tk
from datetime import datetime
from pathlib import Path
from stat import S_IMODE
from tempfile import TemporaryDirectory
from tkinter import font, ttk


MUSEUM_NAME = "The Museum"
MUSEUM_FILE = Path(__file__).resolve().with_name("museum.csv")
ITEM_FIELDS = ("Item", "Location")

THEMES = {
    "Light": {
        "background": "#f4f0e7", "surface": "#fffdf8", "text": "#202b24",
        "muted": "#505e53", "border": "#cecbbf", "accent": "#28513f",
        "hover": "#e5ebdf", "accent_hover": "#386a54", "accent_text": "#ffffff",
    },
    "Dark": {
        "background": "#151e19", "surface": "#222e27", "text": "#f5efe3",
        "muted": "#bbc9bf", "border": "#46584c", "accent": "#bfd8bf",
        "hover": "#304438", "accent_hover": "#d2e7d1", "accent_text": "#15251c",
    },
}
HERO_BACKGROUND = "#233c31"


class CollectionChangedError(Exception):
    pass


def read_collection():
    with MUSEUM_FILE.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        fields = reader.fieldnames
        if not fields or not set(ITEM_FIELDS).issubset(fields) or len(fields) != len(set(fields)):
            raise csv.Error("Invalid collection columns")
        items = list(reader)
    if any(None in item or None in item.values() for item in items):
        raise csv.Error("Invalid collection row")
    return fields, items


def search_item(item_name):
    name = item_name.strip().casefold()
    with MUSEUM_FILE.open(encoding="utf-8", newline="") as file:
        museum_items = csv.DictReader(file)
        for item in museum_items:
            if item["Item"].casefold() == name:
                return f"{item['Item']} is located at {item['Location']}."
    return "Item is not in the museum."


def update_item(index, original, name, location):
    name = name.strip()
    location = location.strip()
    if not name or not location:
        raise ValueError("Enter an item name and a location.")

    fields, items = read_collection()
    if not 0 <= index < len(items) or items[index] != original:
        raise CollectionChangedError

    normalized_name = name.casefold()
    if normalized_name != original["Item"].strip().casefold() and any(
        item["Item"].strip().casefold() == normalized_name for item in items
    ):
        raise ValueError("An item with that name already exists.")

    items[index].update(Item=name, Location=location)
    with TemporaryDirectory(dir=MUSEUM_FILE.parent) as directory:
        updated_file = Path(directory) / MUSEUM_FILE.name
        with updated_file.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            writer.writerows(items)
        updated_file.chmod(S_IMODE(MUSEUM_FILE.stat().st_mode))
        updated_file.replace(MUSEUM_FILE)
    return items


def draw_gallery(canvas, width, height):
    canvas.delete("all")
    scale = min(width / 460, height / 345)
    origin_x = (width - 460 * scale) / 2
    origin_y = (height - 345 * scale) / 2

    def position(*coordinates):
        return [
            coordinate * scale + (origin_y if index % 2 else origin_x)
            for index, coordinate in enumerate(coordinates)
        ]

    def arch(x, top, span, bottom, color):
        middle = top + span / 2
        canvas.create_rectangle(
            *position(x, middle - 1, x + span, bottom), fill=color, outline=""
        )
        canvas.create_arc(
            *position(x, top, x + span, top + span),
            start=0, extent=180, fill=color, outline="",
        )

    canvas.create_oval(*position(333, 41, 384, 92), fill="#dfb27b", outline="")
    arch(37, 142, 135, 278, "#688471")
    arch(54, 159, 101, 278, "#3f6050")
    arch(72, 177, 65, 278, HERO_BACKGROUND)
    arch(287, 130, 136, 278, "#9da587")
    arch(304, 147, 102, 278, "#627f6b")
    arch(322, 165, 66, 278, HERO_BACKGROUND)
    arch(129, 53, 202, 278, "#e2c7a0")
    arch(148, 72, 164, 278, "#a6aa89")
    arch(168, 92, 124, 278, "#688471")
    arch(189, 113, 82, 278, "#365649")
    canvas.create_line(*position(230, 133, 230, 278), fill="#a6aa89", width=2 * scale)
    canvas.create_line(*position(190, 196, 270, 196), fill="#a6aa89", width=2 * scale)
    canvas.create_rectangle(*position(27, 278, 433, 286), fill="#e2c7a0", outline="")
    canvas.create_rectangle(*position(16, 291, 444, 296), fill="#9da587", outline="")
    canvas.create_line(*position(5, 303, 455, 303), fill="#688471", width=2 * scale)


class MuseumApp:
    def __init__(self, root):
        self.root = root
        root.title(f"{MUSEUM_NAME} | Collection Directory")
        root.geometry("1120x740")
        root.minsize(780, 580)

        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        sans = font.nametofont("TkDefaultFont").actual("family")
        serif = "Georgia" if "Georgia" in font.families(root) else "TkHeadingFont"
        self.body_font = (sans, -16)
        self.label_font = (sans, -15, "bold")
        self.heading_font = (serif, -36)
        self.hero_font = (serif, -50)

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
        clock.grid(row=0, column=2, padx=(16, 22), sticky="e")
        self.date = ttk.Label(clock, style="Muted.TLabel")
        self.date.pack(anchor="e")
        self.time = ttk.Label(clock, style="Brand.TLabel")
        self.time.pack(anchor="e")
        self.theme_button = ttk.Button(header, command=self.toggle_theme, width=12)
        self.theme_button.grid(row=0, column=3)
        ttk.Frame(root, height=1, style="Rule.TFrame").pack(fill="x")

        self.content = ttk.Frame(root, padding=(38, 26, 38, 34))
        self.content.pack(fill="both", expand=True)
        self.theme = "Light"
        self.apply_theme()
        self.update_clock()
        self.show_home()

    def apply_theme(self):
        colors = THEMES[self.theme]
        style = self.style
        self.root.configure(background=colors["background"])
        style.configure("TFrame", background=colors["background"])
        style.configure("Rule.TFrame", background=colors["border"])
        style.configure("Panel.TFrame", background=colors["surface"], padding=32)
        style.configure("Hero.TFrame", background=HERO_BACKGROUND)

        style.configure("TLabel", background=colors["background"], foreground=colors["text"],
                        font=self.body_font)
        style.configure("Brand.TLabel", font=self.label_font)
        style.configure("Muted.TLabel", foreground=colors["muted"])
        style.configure("Section.TLabel", font=(self.heading_font[0], -29))
        style.configure("Panel.TLabel", background=colors["surface"])
        style.configure("Heading.Panel.TLabel", font=self.heading_font)
        style.configure("Field.Panel.TLabel", font=self.label_font)
        style.configure("Status.Panel.TLabel", background=colors["hover"], padding=(14, 12))
        style.configure("Hero.TLabel", background=HERO_BACKGROUND, foreground="#f7efe0",
                        font=self.hero_font)
        style.configure("Detail.Hero.TLabel", foreground="#e4e7d8", font=self.body_font)

        style.configure("TButton", background=colors["surface"], foreground=colors["text"],
                        bordercolor=colors["border"], padding=(15, 9), font=self.label_font,
                        relief="flat", width=0, focusthickness=1, focuscolor=colors["accent"])
        style.map("TButton", background=[("active", colors["hover"])],
                  bordercolor=[("focus", colors["accent"])])
        style.configure("Role.TButton", padding=(24, 22), anchor="w",
                        font=(self.heading_font[0], -27))
        style.configure("Primary.TButton", background=colors["accent"],
                        foreground=colors["accent_text"], bordercolor=colors["accent"],
                        focuscolor=colors["accent_text"], padding=(20, 12))
        style.map("Primary.TButton", background=[("active", colors["accent_hover"])])

        style.configure("TEntry", fieldbackground=colors["surface"], foreground=colors["text"],
                        bordercolor=colors["border"], insertcolor=colors["text"],
                        selectbackground=colors["accent"], selectforeground=colors["accent_text"],
                        padding=(12, 10))
        style.map("TEntry", bordercolor=[("focus", colors["accent"])],
                  lightcolor=[("focus", colors["accent"])],
                  darkcolor=[("focus", colors["accent"])])
        style.map("TEntry", fieldbackground=[("disabled", colors["background"])])

        style.configure("Treeview", background=colors["surface"], fieldbackground=colors["surface"],
                        foreground=colors["text"], bordercolor=colors["border"],
                        font=self.body_font, rowheight=29)
        style.map("Treeview", background=[("selected", colors["accent"])],
                  foreground=[("selected", colors["accent_text"])])
        style.configure("Treeview.Heading", background=colors["hover"], foreground=colors["text"],
                        font=self.label_font, relief="flat", padding=(8, 5))
        style.map("Treeview.Heading", background=[("active", colors["hover"])])
        self.theme_button.configure(text="Dark mode" if self.theme == "Light" else "Light mode")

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

    def show_home(self):
        self.clear_page()
        page = ttk.Frame(self.content)
        page.pack(fill="both", expand=True)
        page.rowconfigure(0, weight=1)
        page.columnconfigure((0, 1), weight=1, uniform="roles")

        hero = ttk.Frame(page, style="Hero.TFrame")
        hero.grid(row=0, column=0, columnspan=2, sticky="nsew")
        hero.rowconfigure(0, weight=1)
        hero.columnconfigure((0, 1), weight=1, uniform="hero")
        introduction = ttk.Frame(hero, style="Hero.TFrame", padding=(42, 12, 8, 12))
        introduction.grid(row=0, column=0, sticky="ew")
        ttk.Label(introduction, text=MUSEUM_NAME, style="Hero.TLabel").pack(anchor="w")
        ttk.Label(introduction, text="Find an object in the collection and see where it’s on display.",
                  style="Detail.Hero.TLabel", wraplength=285).pack(anchor="w", pady=(13, 0))

        gallery = tk.Canvas(hero, width=1, height=1, highlightthickness=0, background=HERO_BACKGROUND)
        gallery.grid(row=0, column=1, sticky="nsew")

        gallery.bind("<Configure>", lambda event: draw_gallery(gallery, event.width, event.height))

        ttk.Label(page, text="Sign in", style="Section.TLabel").grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(23, 10)
        )
        for column, role in enumerate(("Employee", "Visitor")):
            button = ttk.Button(page, text=f"{role}  →", style="Role.TButton",
                                command=lambda selected=role: self.show_sign_in(selected))
            button.grid(row=2, column=column, sticky="ew", padx=(0, 8) if column == 0 else (8, 0))

    def form_page(self, title, back_label):
        self.clear_page()
        ttk.Button(self.content, text=back_label, command=self.show_home).pack(anchor="w")
        panel = ttk.Frame(self.content, style="Panel.TFrame")
        panel.pack(fill="x", padx=70, pady=(26, 0))
        panel.columnconfigure(0, weight=1)
        ttk.Label(panel, text=title, style="Heading.Panel.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w"
        )
        return panel

    def show_sign_in(self, role):
        panel = self.form_page(f"{role} sign in", "← Home")
        ttk.Label(panel, text="Name", style="Field.Panel.TLabel").grid(
            row=1, column=0, sticky="w", pady=(22, 6)
        )
        entry = ttk.Entry(panel, font=self.body_font)
        entry.grid(row=2, column=0, sticky="ew", padx=(0, 10))
        status = ttk.Label(panel, text="Enter your name to continue.", style="Status.Panel.TLabel")
        status.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(16, 0))
        status.grid_remove()

        def sign_in(event=None):
            name = entry.get().strip()
            if name and role == "Employee":
                self.show_collection(name)
            elif name:
                self.show_search(role, name)
            else:
                status.grid()
                entry.focus_set()

        ttk.Button(panel, text="Sign in", style="Primary.TButton", command=sign_in).grid(row=2, column=1)
        entry.bind("<Return>", sign_in)
        entry.focus_set()

    def show_collection(self, name):
        self.clear_page()
        ttk.Button(self.content, text="← Sign out", command=self.show_home).pack(anchor="w")
        page = ttk.Frame(self.content)
        page.pack(fill="both", expand=True, pady=(12, 0))
        page.columnconfigure((0, 1), weight=1, uniform="collection")
        page.columnconfigure(2, weight=0)
        page.rowconfigure(2, weight=1)

        ttk.Label(page, text="Manage collection", style="Section.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(page, text=f"Employee · {name}", style="Muted.TLabel", wraplength=330).grid(
            row=0, column=1, columnspan=2, sticky="e"
        )

        filter_bar = ttk.Frame(page)
        filter_bar.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(8, 8))
        ttk.Label(filter_bar, text="Filter by item or location").pack(side="left", padx=(0, 10))
        filter_text = tk.StringVar(page)
        filter_entry = ttk.Entry(filter_bar, textvariable=filter_text, font=self.body_font)
        filter_entry.pack(side="left", fill="x", expand=True)

        table_frame = ttk.Frame(page)
        table_frame.grid(row=2, column=0, columnspan=3, sticky="nsew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        table = ttk.Treeview(table_frame, columns=ITEM_FIELDS, show="headings", selectmode="browse",
                             height=5)
        for field in ITEM_FIELDS:
            table.heading(field, text=field, anchor="w")
            table.column(field, width=270)
        table.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=table.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        table.configure(yscrollcommand=scrollbar.set)

        name_text = tk.StringVar(page)
        location_text = tk.StringVar(page)
        name_entry = ttk.Entry(page, textvariable=name_text, font=self.body_font)
        location_entry = ttk.Entry(page, textvariable=location_text, font=self.body_font)
        for column, (label, entry) in enumerate((("Item name", name_entry), ("Location", location_entry))):
            ttk.Label(page, text=label, style="Brand.TLabel").grid(
                row=3, column=column, sticky="w", pady=(10, 4)
            )
            entry.grid(row=4, column=column, sticky="ew", padx=(0, 10))

        status = tk.StringVar(page, value="Select an item to edit its name or location.")
        ttk.Label(page, textvariable=status, style="Muted.TLabel", wraplength=690).grid(
            row=5, column=0, columnspan=3, sticky="w", pady=(8, 0)
        )
        items = []

        def show_selection(event=None):
            selection = table.selection()
            item = items[int(selection[0])] if selection else {}
            name_text.set(item.get("Item", ""))
            location_text.set(item.get("Location", ""))
            state = ["!disabled"] if selection else ["disabled"]
            for widget in (name_entry, location_entry, save_button):
                widget.state(state)

        def refresh_table(selected=None):
            query = filter_text.get().strip().casefold()
            table.delete(*table.get_children())
            for index, item in enumerate(items):
                values = tuple(item[field] for field in ITEM_FIELDS)
                if any(query in value.casefold() for value in values):
                    table.insert("", "end", iid=str(index), values=values)
            if selected is not None and table.exists(selected):
                table.selection_set(selected)
                table.focus(selected)
                table.see(selected)
            show_selection()

        def load_items(message):
            nonlocal items
            try:
                _, items = read_collection()
            except (OSError, UnicodeError, csv.Error):
                items = []
                message = "Could not read museum.csv."
            refresh_table()
            status.set(message)

        def save_changes(event=None):
            nonlocal items
            selection = table.selection()
            if not selection:
                return
            selected = selection[0]
            index = int(selected)
            try:
                items = update_item(index, items[index], name_text.get(), location_text.get())
            except CollectionChangedError:
                load_items("The collection changed on disk. Select the item again to make your edits.")
            except (UnicodeError, OSError, csv.Error):
                status.set("Could not save changes to museum.csv.")
            except ValueError as error:
                status.set(str(error))
            else:
                refresh_table(selected)
                status.set(f"Saved changes to {items[index]['Item']}.")

        save_button = ttk.Button(page, text="Save changes", style="Primary.TButton", command=save_changes)
        save_button.grid(row=4, column=2, sticky="ew")
        table.bind("<<TreeviewSelect>>", show_selection)
        filter_text.trace_add("write", lambda *_: refresh_table())
        for entry in (name_entry, location_entry):
            entry.bind("<Return>", save_changes)
        load_items(status.get())
        filter_entry.focus_set()

    def show_search(self, role, name):
        panel = self.form_page("Find an item", "← Sign out")
        ttk.Label(panel, text=f"{role} · {name}", style="Panel.TLabel", wraplength=420).grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(7, 0)
        )
        ttk.Label(panel, text="Item name", style="Field.Panel.TLabel").grid(
            row=2, column=0, sticky="w", pady=(22, 6)
        )
        entry = ttk.Entry(panel, font=self.body_font)
        entry.grid(row=3, column=0, sticky="ew", padx=(0, 10))
        result = ttk.Label(panel, style="Status.Panel.TLabel", wraplength=420)
        result.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(16, 0))
        result.grid_remove()

        def show_result(event=None):
            item_name = entry.get()
            if item_name.strip():
                try:
                    message = search_item(item_name)
                except (OSError, UnicodeError, csv.Error, KeyError):
                    message = "Could not read museum.csv."
            else:
                message = "Enter the name of the item you want to find."
            result.configure(text=message)
            result.grid()

        ttk.Button(panel, text="Search", style="Primary.TButton", command=show_result).grid(row=3, column=1)
        entry.bind("<Return>", show_result)
        entry.focus_set()


def main():
    root = tk.Tk()
    MuseumApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
