"""Verify employee passwords and maintain the local employee CSV."""

import argparse
import csv
import hashlib
import hmac
import secrets
from getpass import getpass
from pathlib import Path
from tempfile import TemporaryDirectory


EMPLOYEE_FILE = Path(__file__).resolve().parent.parent / "data" / "employees.csv"
EMPLOYEE_FIELDS = ("Name", "Salt", "PasswordHash")
PASSWORD_ITERATIONS = 600_000


class MuseumEmployees:
    def __init__(self, path=EMPLOYEE_FILE):
        self.path = Path(path)

    def authenticate(self, name, password):
        """Return the employee's registered name after a successful sign-in."""
        employee = self._read().get(name.strip().casefold())
        salt = bytes.fromhex(employee["Salt"]) if employee else bytes(16)
        expected_hash = bytes.fromhex(employee["PasswordHash"]) if employee else bytes(32)
        matches = hmac.compare_digest(self._password_hash(password, salt), expected_hash)
        return employee["Name"] if employee and matches else None

    def set_password(self, name, password):
        name = name.strip()
        if not name or not password:
            raise ValueError("Enter an employee name and a password.")

        try:
            employees = self._read()
        except FileNotFoundError:
            employees = {}

        salt = secrets.token_bytes(16)
        employees[name.casefold()] = {
            "Name": name,
            "Salt": salt.hex(),
            "PasswordHash": self._password_hash(password, salt).hex(),
        }
        with TemporaryDirectory(dir=self.path.parent) as directory:
            updated_file = Path(directory) / self.path.name
            with updated_file.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=EMPLOYEE_FIELDS)
                writer.writeheader()
                writer.writerows(employees.values())
            updated_file.chmod(0o600)
            updated_file.replace(self.path)

    def _read(self):
        employees = {}
        with self.path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file, strict=True)
            if tuple(reader.fieldnames or ()) != EMPLOYEE_FIELDS:
                raise csv.Error("Invalid employee CSV columns")
            for row in reader:
                if None in row or None in row.values():
                    raise csv.Error("Invalid employee CSV row")
                name = row["Name"].strip()
                key = name.casefold()
                try:
                    salt = bytes.fromhex(row["Salt"])
                    password_hash = bytes.fromhex(row["PasswordHash"])
                except ValueError as error:
                    raise csv.Error("Invalid employee credentials") from error
                if not name or key in employees or len(salt) != 16 or len(password_hash) != 32:
                    raise csv.Error("Invalid employee credentials")
                row["Name"] = name
                employees[key] = row
        return employees

    @staticmethod
    def _password_hash(password, salt):
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS)


def main():
    parser = argparse.ArgumentParser(description="Add an employee or reset their museum password.")
    parser.add_argument("name", help="Employee name, as entered on the sign-in screen")
    args = parser.parse_args()
    password = getpass("Employee password: ")
    if getpass("Confirm password: ") != password:
        parser.exit(1, "Passwords do not match.\n")
    try:
        MuseumEmployees().set_password(args.name, password)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        parser.exit(1, f"Could not save employee credentials: {error}\n")
    print(f"Employee sign-in is ready for {args.name.strip()}.")


if __name__ == "__main__":
    main()
