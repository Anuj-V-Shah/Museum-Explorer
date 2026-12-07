"""Employee catalog editor."""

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
        self.filter_text = tk.StringVar(self)
        self.category_filter = tk.StringVar(self, value="All categories")
        self.name_text = tk.StringVar(self)
        self.category_text = tk.StringVar(self, value=CATEGORIES[0])
        self.location_text = tk.StringVar(self)
        self.on_view = tk.BooleanVar(self)
        self.source_text = tk.StringVar(self)
        self.status = tk.StringVar(self)

        self.columnconfigure((0, 1), weight=1, uniform="collection")
        self.rowconfigure(2, weight=1)
        ttk.Label(self, text="Manage collection", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(self, text=f"Employee · {employee_name}", style="Muted.TLabel").grid(
            row=0, column=1, sticky="e"
        )

        filter_bar = ttk.Frame(self)
        filter_bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 8))
        filter_bar.columnconfigure(1, weight=1)
        ttk.Label(filter_bar, text="Find item").grid(row=0, column=0, padx=(0, 8))
        self.filter_entry = ttk.Entry(filter_bar, textvariable=self.filter_text, font=body_font)
        self.filter_entry.grid(row=0, column=1, sticky="ew", padx=(0, 8))
        ttk.Combobox(filter_bar, textvariable=self.category_filter, state="readonly",
                     values=("All categories", *CATEGORIES), width=30).grid(row=0, column=2)

        table_frame = ttk.Frame(self)
        table_frame.grid(row=2, column=0, columnspan=2, sticky="nsew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        columns = ("Item", "Category", "Location", "OnView")
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        for field, width in (("Item", 240), ("Category", 240), ("Location", 170), ("OnView", 75)):
            self.table.heading(field, text="On view" if field == "OnView" else field, anchor="w")
            self.table.column(field, width=width)
        self.table.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.bind("<<TreeviewSelect>>", self._show_selection)

        editor = ttk.Frame(self)
        editor.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        editor.columnconfigure((0, 1), weight=1)
        ttk.Label(editor, text="Item name").grid(row=0, column=0, sticky="w")
        ttk.Label(editor, text="Category").grid(row=0, column=1, sticky="w")
        self.name_entry = ttk.Entry(editor, textvariable=self.name_text, font=body_font)
        self.name_entry.grid(row=1, column=0, sticky="ew", padx=(0, 8))
        ttk.Combobox(editor, textvariable=self.category_text, values=CATEGORIES,
                     state="readonly").grid(row=1, column=1, sticky="ew")
        ttk.Label(editor, text="Documented room").grid(row=2, column=0, sticky="w", pady=(7, 0))
        ttk.Combobox(editor, textvariable=self.location_text, values=tuple(ROOM_FLOORS),
                     state="readonly").grid(row=3, column=0, sticky="ew", padx=(0, 8))
        ttk.Checkbutton(editor, text="Currently on view", variable=self.on_view).grid(row=3, column=1, sticky="w")
        ttk.Label(editor, text="Description").grid(row=4, column=0, sticky="w", pady=(7, 0))
        self.description = tk.Text(editor, height=3, wrap="word", font=body_font, relief="solid", borderwidth=1)
        self.description.grid(row=5, column=0, columnspan=2, sticky="ew")
        ttk.Label(editor, text="Source URL").grid(row=6, column=0, sticky="w", pady=(7, 0))
        self.source_entry = ttk.Entry(editor, textvariable=self.source_text, font=body_font)
        self.source_entry.grid(row=7, column=0, columnspan=2, sticky="ew")

        actions = ttk.Frame(self)
        actions.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        ttk.Button(actions, text="Add new", command=self._new_item).pack(side="left", padx=(0, 7))
        ttk.Button(actions, text="Save item", style="Primary.TButton", command=self._save_item).pack(
            side="left", padx=(0, 7)
        )
        ttk.Button(actions, text="Delete selected", command=self._delete_item).pack(side="left", padx=(0, 7))
        ttk.Button(actions, text="Reload", command=lambda: self._load_items("Collection reloaded.")).pack(side="left")
        ttk.Label(self, textvariable=self.status, style="Muted.TLabel", wraplength=800).grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(8, 0)
        )

        self.filter_text.trace_add("write", self._refresh_table)
        self.category_filter.trace_add("write", self._refresh_table)
        self._load_items("Select an item to edit, or choose Add new.")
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

    def _show_selection(self, event=None):
        selection = self.table.selection()
        if not selection:
            return
        self.creating = False
        item = self.items[int(selection[0])]
        self.name_text.set(item["Item"])
        self.category_text.set(item["Category"])
        self.location_text.set(item["Location"])
        self.on_view.set(item["OnView"] == "Yes")
        self.source_text.set(item["Source"])
        self.description.delete("1.0", "end")
        self.description.insert("1.0", item["Description"])

    def _new_item(self):
        self.table.selection_remove(self.table.selection())
        self.creating = True
        self.name_text.set("")
        self.category_text.set(CATEGORIES[0])
        self.location_text.set("")
        self.on_view.set(False)
        self.source_text.set("")
        self.description.delete("1.0", "end")
        self.status.set("Enter the new item, then choose Save item.")

    def _form_item(self):
        return {
            "Item": self.name_text.get(),
            "Category": self.category_text.get(),
            "Location": self.location_text.get(),
            "Description": self.description.get("1.0", "end-1c"),
            "OnView": "Yes" if self.on_view.get() else "No",
            "Source": self.source_text.get(),
        }

    def _save_item(self):
        selection = self.table.selection()
        if not self.creating and not selection:
            self.status.set("Select an item or choose Add new.")
            return
        try:
            if self.creating:
                self.items = self.collection.add_item(self._form_item())
                saved_index = len(self.items) - 1
            else:
                saved_index = int(selection[0])
                self.items = self.collection.update_item(
                    saved_index, self.items[saved_index], self._form_item()
                )
        except CollectionChangedError:
            self._load_items("The collection changed on disk. Select the item again.")
            return
        except (OSError, UnicodeError, csv.Error, ValueError) as error:
            self.status.set(f"Could not save item. {error}")
            return
        self.creating = False
        self._refresh_table()
        if self.table.exists(str(saved_index)):
            self.table.selection_set(str(saved_index))
            self.table.see(str(saved_index))
        self.status.set(f"Saved {self.items[saved_index]['Item']}.")

    def _delete_item(self):
        selection = self.table.selection()
        if not selection:
            self.status.set("Select an item to delete.")
            return
        index = int(selection[0])
        name = self.items[index]["Item"]
        if not messagebox.askyesno("Delete item", f"Delete {name} from the catalog?", parent=self):
            return
        try:
            self.items = self.collection.delete_item(index, self.items[index])
        except CollectionChangedError:
            self._load_items("The collection changed on disk. Select the item again.")
            return
        except (OSError, UnicodeError, csv.Error) as error:
            self.status.set(f"Could not delete item. {error}")
            return
        self._new_item()
        self._refresh_table()
        self.status.set(f"Deleted {name}.")
