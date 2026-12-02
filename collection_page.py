"""Employee screen for filtering and editing the collection."""

import csv
import tkinter as tk
from tkinter import ttk

from museum_collection import CollectionChangedError, ITEM_FIELDS


class CollectionPage(ttk.Frame):
    """Show the collection table and the editor for the selected row."""

    def __init__(self, parent, collection, employee_name, body_font):
        super().__init__(parent)
        self.collection = collection
        self.items = []
        self.filter_text = tk.StringVar(self)
        self.name_text = tk.StringVar(self)
        self.location_text = tk.StringVar(self)
        self.status = tk.StringVar(self)

        self.columnconfigure((0, 1), weight=1, uniform="collection")
        self.columnconfigure(2, weight=0)
        self.rowconfigure(2, weight=1)

        self._build_header(employee_name, body_font)
        self._build_table(body_font)
        self._build_editor(body_font)
        self.filter_trace = self.filter_text.trace_add("write", self._filter_changed)
        self._load_items("Select an item to edit its name or location.")
        self.filter_entry.focus_set()

    def destroy(self):
        self.filter_text.trace_remove("write", self.filter_trace)
        super().destroy()

    def _build_header(self, employee_name, body_font):
        ttk.Label(self, text="Manage collection", style="Section.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(self, text=f"Employee · {employee_name}", style="Muted.TLabel", wraplength=330).grid(
            row=0, column=1, columnspan=2, sticky="e"
        )

        filter_bar = ttk.Frame(self)
        filter_bar.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(8, 8))
        ttk.Label(filter_bar, text="Filter by item or location").pack(side="left", padx=(0, 10))
        self.filter_entry = ttk.Entry(filter_bar, textvariable=self.filter_text, font=body_font)
        self.filter_entry.pack(side="left", fill="x", expand=True)

    def _build_table(self, body_font):
        table_frame = ttk.Frame(self)
        table_frame.grid(row=2, column=0, columnspan=3, sticky="nsew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.table = ttk.Treeview(
            table_frame, columns=ITEM_FIELDS, show="headings", selectmode="browse", height=5
        )
        for field in ITEM_FIELDS:
            self.table.heading(field, text=field, anchor="w")
            self.table.column(field, width=270)
        self.table.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.bind("<<TreeviewSelect>>", self._show_selection)

    def _build_editor(self, body_font):
        self.name_entry = ttk.Entry(self, textvariable=self.name_text, font=body_font)
        self.location_entry = ttk.Entry(self, textvariable=self.location_text, font=body_font)
        fields = (("Item name", self.name_entry), ("Location", self.location_entry))
        for column, (label, entry) in enumerate(fields):
            ttk.Label(self, text=label, style="Brand.TLabel").grid(
                row=3, column=column, sticky="w", pady=(10, 4)
            )
            entry.grid(row=4, column=column, sticky="ew", padx=(0, 10))
            entry.bind("<Return>", self._save_changes)

        self.save_button = ttk.Button(
            self, text="Save changes", style="Primary.TButton", command=self._save_changes
        )
        self.save_button.grid(row=4, column=2, sticky="ew")
        ttk.Label(self, textvariable=self.status, style="Muted.TLabel", wraplength=690).grid(
            row=5, column=0, columnspan=3, sticky="w", pady=(8, 0)
        )

    def _show_selection(self, event=None):
        selection = self.table.selection()
        item = self.items[int(selection[0])] if selection else {}
        self.name_text.set(item.get("Item", ""))
        self.location_text.set(item.get("Location", ""))
        state = ["!disabled"] if selection else ["disabled"]
        for widget in (self.name_entry, self.location_entry, self.save_button):
            widget.state(state)

    def _filter_changed(self, *_):
        self._refresh_table()

    def _refresh_table(self, selected=None):
        query = self.filter_text.get().strip().casefold()
        self.table.delete(*self.table.get_children())
        for index, item in enumerate(self.items):
            values = tuple(item[field] for field in ITEM_FIELDS)
            if any(query in value.casefold() for value in values):
                self.table.insert("", "end", iid=str(index), values=values)
        if selected is not None and self.table.exists(selected):
            self.table.selection_set(selected)
            self.table.focus(selected)
            self.table.see(selected)
        self._show_selection()

    def _load_items(self, message):
        try:
            self.items = self.collection.read_items()
        except (OSError, UnicodeError, csv.Error):
            self.items = []
            message = "Could not read museum.csv."
        self._refresh_table()
        self.status.set(message)

    def _save_changes(self, event=None):
        selection = self.table.selection()
        if not selection:
            return
        selected = selection[0]
        index = int(selected)
        try:
            self.items = self.collection.update_item(
                index, self.items[index], self.name_text.get(), self.location_text.get()
            )
        except CollectionChangedError:
            self._load_items("The collection changed on disk. Select the item again to make your edits.")
        except (UnicodeError, OSError, csv.Error):
            self.status.set("Could not save changes to museum.csv.")
        except ValueError as error:
            self.status.set(str(error))
        else:
            self._refresh_table(selected)
            self.status.set(f"Saved changes to {self.items[index]['Item']}.")
