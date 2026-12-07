"""Read and maintain the local collection catalog."""

import csv
from pathlib import Path
from stat import S_IMODE
from tempfile import TemporaryDirectory

MUSEUM_FILE = Path(__file__).resolve().parent.parent / "data" / "museum.csv"
ITEM_FIELDS = ("Item", "Category", "Location", "Description", "OnView", "Source")
CATEGORIES = (
    "Printed Books", "Literary & Historical Manuscripts", "Music", "Drawings",
    "Prints", "Incunables", "Medieval & Renaissance Manuscripts", "Photography",
    "Archives", "Bindings", "Seals and Tablets", "Paintings & Art Objects",
    "Press", "Exhibitions", "New Exhibitions", "Videos", "Digital Facsimile", "Online Exhibitions",
    "About the Morgan", "Visitor Information",
)


class CollectionChangedError(Exception):
    """The selected row no longer matches the row on disk."""


class MuseumCollection:
    def __init__(self, path=MUSEUM_FILE):
        self.path = Path(path)

    def read_items(self):
        with self.path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file, strict=True)
            fields = reader.fieldnames
            if not fields or "Item" not in fields or len(fields) != len(set(fields)):
                raise csv.Error("Invalid collection columns")
            rows = list(reader)
        if any(None in row or None in row.values() for row in rows):
            raise csv.Error("Invalid collection row")
        return [
            {**{field: str(row.get(field) or "").strip() for field in ITEM_FIELDS},
             "Category": row.get("Category") or "Uncategorized",
             "OnView": row.get("OnView") or "No"}
            for row in rows
        ]

    def find_item(self, item_name):
        name = item_name.strip().casefold()
        return next((item for item in self.read_items() if item["Item"].casefold() == name), None)

    def add_item(self, item):
        item = self._validated(item)
        items = self.read_items()
        self._check_name(items, item["Item"])
        self._check_category_limit(items, item["Category"])
        items.append(item)
        self._write_csv(items)
        return items

    def update_item(self, index, original, name, location=None):
        if isinstance(name, dict):
            item = name
        else:
            if not location or not location.strip():
                raise ValueError("Enter an item name and a location.")
            item = {**original, "Item": name, "Location": location}
        item = self._validated(item)
        items = self.read_items()
        self._check_selected(items, index, original)
        self._check_name(items, item["Item"], exclude=index)
        self._check_category_limit(items, item["Category"], exclude=index)
        items[index] = item
        self._write_csv(items)
        return items

    def delete_item(self, index, original):
        items = self.read_items()
        self._check_selected(items, index, original)
        del items[index]
        self._write_csv(items)
        return items

    @staticmethod
    def _validated(item):
        item = {field: str(item.get(field, "")).strip() for field in ITEM_FIELDS}
        if not item["Item"] or not item["Category"]:
            raise ValueError("Enter an item name and category.")
        if item["Category"] not in CATEGORIES:
            raise ValueError("Choose a category from the list.")
        if item["OnView"] not in ("Yes", "No"):
            raise ValueError("Choose whether the item is on view.")
        from museum_kiosk.museum_routes import ROOM_FLOORS
        if item["Location"] not in ROOM_FLOORS:
            raise ValueError("Choose a documented public room for this item.")
        if not item["Source"].startswith(("https://", "http://")):
            raise ValueError("Add a source URL for the item's room assignment.")
        return item

    @staticmethod
    def _check_selected(items, index, original):
        if not 0 <= index < len(items) or items[index] != original:
            raise CollectionChangedError

    @staticmethod
    def _check_name(items, name, exclude=None):
        if any(index != exclude and row["Item"].casefold() == name.casefold()
               for index, row in enumerate(items)):
            raise ValueError("An item with that name already exists.")

    @staticmethod
    def _check_category_limit(items, category, exclude=None):
        if sum(index != exclude and row["Category"] == category
               for index, row in enumerate(items)) >= 10:
            raise ValueError("Each category can contain up to 10 items.")

    def _write_csv(self, items):
        with TemporaryDirectory(dir=self.path.parent) as directory:
            updated_file = Path(directory) / self.path.name
            with updated_file.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=ITEM_FIELDS, lineterminator="\n")
                writer.writeheader()
                writer.writerows(items)
            updated_file.chmod(S_IMODE(self.path.stat().st_mode))
            updated_file.replace(self.path)
