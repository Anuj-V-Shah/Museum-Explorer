"""Employee collection browser and item editor."""

import csv
import tkinter as tk
from tkinter import messagebox, ttk

from museum_kiosk.museum_collection import CATEGORIES, CollectionChangedError
from museum_kiosk.museum_routes import ROOM_FLOORS
from museum_kiosk.museum_style import THEMES


class CollectionPage(ttk.Frame):
    def __init__(self, parent, collection, employee_name, body_font, theme="Light"):
        super().__init__(parent)
        self.collection = collection
        self.items = []
        self.creating = False
        self.edit_index = None
        self.edit_original = None
        self.filter_text = tk.StringVar(self)
        self.category_filter = tk.StringVar(self, value="All categories")
        self.name_text = tk.StringVar(self)
        self.category_text = tk.StringVar(self, value=CATEGORIES[0])
        self.location_text = tk.StringVar(self)
        self.on_view = tk.BooleanVar(self)
        self.source_text = tk.StringVar(self)
        self.status = tk.StringVar(self)
        self.editor_status = tk.StringVar(self)
        self.result_count = tk.StringVar(self)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.list_page = ttk.Frame(self)
        self.list_page.grid(row=0, column=0, sticky="nsew")
        self.list_page.columnconfigure(0, weight=1)
        self.list_page.rowconfigure(2, weight=1)

        heading = ttk.Frame(self.list_page)
        heading.grid(row=0, column=0, sticky="ew")
        heading.columnconfigure(0, weight=1)
        ttk.Label(heading, text="Manage collection", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(heading, text=f"Employee · {employee_name}", style="Muted.TLabel").grid(row=0, column=1, sticky="e")
        ttk.Label(heading, text="Find an item to edit, or add a new one.", style="Muted.TLabel").grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(4, 0))

        filter_bar = ttk.Frame(self.list_page)
        filter_bar.grid(row=1, column=0, sticky="ew", pady=(18, 10))
        filter_bar.columnconfigure(1, weight=1)
        ttk.Label(filter_bar, text="Find item").grid(row=0, column=0, padx=(0, 8))
        self.filter_entry = ttk.Entry(filter_bar, textvariable=self.filter_text, font=body_font)
        self.filter_entry.grid(row=0, column=1, sticky="ew", padx=(0, 8))
        self.filter_category_box = ttk.Combobox(filter_bar, textvariable=self.category_filter, state="readonly",
                                                values=("All categories", *CATEGORIES), width=24)
        self.filter_category_box.grid(row=0, column=2, sticky="ew")

        table_frame = ttk.Frame(self.list_page)
        table_frame.grid(row=2, column=0, sticky="nsew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        columns = ("Item", "Category", "Location", "OnView")
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        for field, width in (("Item", 240), ("Category", 210), ("Location", 190), ("OnView", 75)):
            self.table.heading(field, text="On view" if field == "OnView" else field, anchor="w")
            self.table.column(field, width=width, minwidth=60)
        self.table.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.bind("<<TreeviewSelect>>", self._show_selection)
        self.table.bind("<Double-Button-1>", self._edit_item)
        self.table.bind("<Return>", self._edit_item)

        actions = ttk.Frame(self.list_page)
        actions.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        ttk.Button(actions, text="+ Add new item", style="Primary.TButton", command=self._new_item).pack(side="left", padx=(0, 8))
        self.edit_button = ttk.Button(actions, text="Edit selected", command=self._edit_item)
        self.edit_button.pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Reload", command=lambda: self._load_items("Collection reloaded.")).pack(side="left")
        ttk.Label(self.list_page, textvariable=self.result_count, style="Muted.TLabel").grid(row=4, column=0, sticky="e", pady=(8, 0))
        ttk.Label(self.list_page, textvariable=self.status, style="Muted.TLabel", wraplength=800).grid(
            row=5, column=0, sticky="w", pady=(4, 0))

        self.editor_page = ttk.Frame(self)
        self.editor_page.grid(row=0, column=0, sticky="nsew")
        self.editor_page.columnconfigure(0, weight=1)
        self.editor_heading = ttk.Label(self.editor_page, style="Section.TLabel")
        self.editor_heading.grid(row=0, column=0, sticky="w")
        ttk.Label(self.editor_page, text="Name, category, room, and source URL are required.", style="Muted.TLabel").grid(
            row=1, column=0, sticky="w", pady=(4, 16))
        editor = ttk.Frame(self.editor_page)
        editor.grid(row=2, column=0, sticky="new")
        editor.columnconfigure((0, 1), weight=1, uniform="item_fields")
        ttk.Label(editor, text="Item name").grid(row=0, column=0, sticky="w")
        ttk.Label(editor, text="Category").grid(row=0, column=1, sticky="w")
        self.name_entry = ttk.Entry(editor, textvariable=self.name_text, font=body_font)
        self.name_entry.grid(row=1, column=0, sticky="ew", padx=(0, 12), pady=(4, 0))
        ttk.Combobox(editor, textvariable=self.category_text, values=CATEGORIES, state="readonly").grid(
            row=1, column=1, sticky="ew", pady=(4, 0))
        ttk.Label(editor, text="Documented room").grid(row=2, column=0, sticky="w", pady=(14, 0))
        ttk.Combobox(editor, textvariable=self.location_text, values=tuple(ROOM_FLOORS), state="readonly").grid(
            row=3, column=0, sticky="ew", padx=(0, 12), pady=(4, 0))
        ttk.Checkbutton(editor, text="Currently on view", variable=self.on_view).grid(row=3, column=1, sticky="w")
        ttk.Label(editor, text="Description").grid(row=4, column=0, sticky="w", pady=(14, 0))
        self.description = tk.Text(editor, height=4, wrap="word", font=body_font, relief="solid", borderwidth=1)
        self.description.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        ttk.Label(editor, text="Source URL").grid(row=6, column=0, sticky="w", pady=(14, 0))
        self.source_entry = ttk.Entry(editor, textvariable=self.source_text, font=body_font)
        self.source_entry.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        editor_actions = ttk.Frame(self.editor_page)
        editor_actions.grid(row=3, column=0, sticky="w", pady=(20, 0))
        ttk.Button(editor_actions, text="Save item", style="Primary.TButton", command=self._save_item).pack(side="left", padx=(0, 8))
        ttk.Button(editor_actions, text="Cancel", command=self._show_list).pack(side="left", padx=(0, 8))
        self.delete_button = ttk.Button(editor_actions, text="Delete item", command=self._delete_item)
        ttk.Label(self.editor_page, textvariable=self.editor_status, style="Error.Panel.TLabel", wraplength=800).grid(
            row=4, column=0, sticky="w", pady=(8, 0))
        self.editor_page.grid_remove()

        self.filter_text.trace_add("write", self._refresh_table)
        self.category_filter.trace_add("write", self._refresh_table)
        self._load_items("Select an item to edit it.")
        self.set_theme(theme)
        self.filter_entry.focus_set()

    def set_theme(self, theme):
        colors = THEMES[theme]
        self.description.configure(background=colors["surface"], foreground=colors["text"],
                                   insertbackground=colors["text"], highlightbackground=colors["border"],
                                   highlightcolor=colors["accent"])

    def set_scale(self, styles):
        for widget in (self.filter_entry, self.name_entry, self.source_entry, self.description):
            widget.configure(font=styles.body_font)

    def _load_items(self, message):
        try:
            self.items = self.collection.read_items()
        except (OSError, UnicodeError, csv.Error):
            self.items = []
            message = "Could not read museum.csv."
        self.table.selection_remove(self.table.selection())
        self._refresh_table()
        self.status.set(message)

    def _refresh_table(self, *_):
        query = self.filter_text.get().strip().casefold()
        category = self.category_filter.get()
        selected = self.table.selection()
        self.table.delete(*self.table.get_children())
        for index, item in enumerate(self.items):
            if category != "All categories" and item["Category"] != category:
                continue
            if query and not any(query in value.casefold() for value in item.values()):
                continue
            self.table.insert("", "end", iid=str(index),
                              values=(item["Item"], item["Category"], item["Location"], item["OnView"]))
        if selected and self.table.exists(selected[0]):
            self.table.selection_set(selected[0])
            self.table.see(selected[0])
        self.result_count.set(f"{len(self.table.get_children())} items")
        self._show_selection()

    def _show_selection(self, event=None):
        state = ["!disabled"] if self.table.selection() else ["disabled"]
        self.edit_button.state(state)

    def _show_list(self):
        self.editor_page.grid_remove()
        self.list_page.grid()
        self.filter_entry.focus_set()

    def _show_editor(self, heading):
        self.editor_heading.configure(text=heading)
        self.editor_status.set("")
        if self.creating:
            self.delete_button.pack_forget()
        else:
            self.delete_button.pack(side="left")
        self.list_page.grid_remove()
        self.editor_page.grid()
        self.name_entry.focus_set()

    def _new_item(self):
        self.creating = True
        self.edit_index = self.edit_original = None
        self.name_text.set("")
        self.category_text.set(CATEGORIES[0])
        self.location_text.set("")
        self.on_view.set(False)
        self.source_text.set("")
        self.description.delete("1.0", "end")
        self._show_editor("Add new item")

    def _edit_item(self, event=None):
        selection = self.table.selection()
        if not selection:
            return "break"
        self.creating = False
        self.edit_index = int(selection[0])
        self.edit_original = dict(self.items[self.edit_index])
        item = self.edit_original
        self.name_text.set(item["Item"])
        self.category_text.set(item["Category"])
        self.location_text.set(item["Location"])
        self.on_view.set(item["OnView"] == "Yes")
        self.source_text.set(item["Source"])
        self.description.delete("1.0", "end")
        self.description.insert("1.0", item["Description"])
        self._show_editor("Edit item")
        return "break"

    def _form_item(self):
        return {"Item": self.name_text.get(), "Category": self.category_text.get(),
                "Location": self.location_text.get(), "Description": self.description.get("1.0", "end-1c"),
                "OnView": "Yes" if self.on_view.get() else "No", "Source": self.source_text.get()}

    def _save_item(self):
        try:
            if self.creating:
                self.items = self.collection.add_item(self._form_item())
                saved_index = len(self.items) - 1
            else:
                saved_index = self.edit_index
                self.items = self.collection.update_item(saved_index, self.edit_original, self._form_item())
        except CollectionChangedError:
            self._load_items("The collection changed on disk. Select the item again.")
            self._show_list()
            return
        except (OSError, UnicodeError, csv.Error, ValueError) as error:
            self.editor_status.set(f"Could not save item. {error}")
            return
        self._refresh_table()
        if self.table.exists(str(saved_index)):
            self.table.selection_set(str(saved_index))
            self.table.see(str(saved_index))
        self._show_selection()
        self.status.set(f"Saved {self.items[saved_index]['Item']}.")
        self._show_list()

    def _delete_item(self):
        if self.creating or self.edit_original is None:
            return
        index = self.edit_index
        name = self.edit_original["Item"]
        if not messagebox.askyesno("Delete item", f"Delete {name} from the catalog?", parent=self):
            return
        try:
            self.items = self.collection.delete_item(index, self.edit_original)
        except CollectionChangedError:
            self._load_items("The collection changed on disk. Select the item again.")
            self._show_list()
            return
        except (OSError, UnicodeError, csv.Error) as error:
            self.editor_status.set(f"Could not delete item. {error}")
            return
        self.table.selection_remove(self.table.selection())
        self._refresh_table()
        self.status.set(f"Deleted {name}.")
        self._show_list()
