"""Read, search, and update the museum's CSV collection."""

import csv
from pathlib import Path
from stat import S_IMODE
from tempfile import TemporaryDirectory


MUSEUM_FILE = Path(__file__).resolve().with_name("museum.csv")
ITEM_FIELDS = ("Item", "Location")


class CollectionChangedError(Exception):
    """The selected row no longer matches the row on disk."""


class MuseumCollection:
    """Store a CSV path and provide access to the items in that file."""

    def __init__(self, path=MUSEUM_FILE):
        self.path = Path(path)

    def read_items(self):
        _, items = self._read_csv()
        return items

    def find_item(self, item_name):
        name = item_name.strip().casefold()
        with self.path.open(encoding="utf-8", newline="") as file:
            for item in csv.DictReader(file):
                if item["Item"].casefold() == name:
                    return item
        return None

    def update_item(self, index, original, name, location):
        name = name.strip()
        location = location.strip()
        if not name or not location:
            raise ValueError("Enter an item name and a location.")

        fields, items = self._read_csv()
        if not 0 <= index < len(items) or items[index] != original:
            raise CollectionChangedError

        normalized_name = name.casefold()
        if normalized_name != original["Item"].strip().casefold() and any(
            item["Item"].strip().casefold() == normalized_name for item in items
        ):
            raise ValueError("An item with that name already exists.")

        items[index].update(Item=name, Location=location)
        self._write_csv(fields, items)
        return items

    def _read_csv(self):
        with self.path.open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file, strict=True)
            fields = reader.fieldnames
            if not fields or not set(ITEM_FIELDS).issubset(fields) or len(fields) != len(set(fields)):
                raise csv.Error("Invalid collection columns")
            items = list(reader)
        if any(None in item or None in item.values() for item in items):
            raise csv.Error("Invalid collection row")
        return fields, items

    def _write_csv(self, fields, items):
        # Replace the original only after the entire new file has been written.
        with TemporaryDirectory(dir=self.path.parent) as directory:
            updated_file = Path(directory) / self.path.name
            with updated_file.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=fields)
                writer.writeheader()
                writer.writerows(items)
            updated_file.chmod(S_IMODE(self.path.stat().st_mode))
            updated_file.replace(self.path)
