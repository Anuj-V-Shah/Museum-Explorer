# Museum App

A Python and Tkinter kiosk for exploring the Morgan Library & Museum collection, navigating its public floors, and finding transit from the museum.

## Setup and run

Python 3.10 or newer and a Python installation with Tkinter are required.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 museum.py
```

On Windows, activate the environment with `.venv\Scripts\activate` instead. The app runs as a desktop window; an internet connection is only needed when opening Google Maps.

You can also run `museum_kiosk/museum_app.py` directly from your IDE.

## Using the kiosk

- Enter a name as a visitor to browse or search the collection. Select a starting location and use **Show directions** for a schematic route to an available item.
- Open **Floors** to explore the campus and its rooms. Scroll, use the arrow keys, or use the timeline. After five seconds of inactivity the tour moves automatically.
- Open **Transit** for routes from the Morgan to selected destinations. **High contrast** changes the display theme, and **Español** switches supported interface text to Spanish. Collection records and some filters remain in English.
- **Exit museum** ends the visitor session, plays the closing animation, and returns the kiosk to its entry screen.

## Collection and employee access

Collection data is stored in `data/museum.csv`. Employees can sign in to manage the collection. To add an employee or reset a password, run:

```sh
python3 -m museum_kiosk.museum_employees "Employee Name"
```

The command prompts for a password and stores a salted password hash in `data/employees.csv`. That file is tracked in this repository; avoid committing real employee records or password hashes. The map data is in `data/museum_map.json`, and the museum artwork and branding are in `assets/`.

## Project layout

- `museum.py` starts the kiosk.
- `museum_kiosk/` contains the app and its supporting modules; `museum_kiosk/pages/` contains the screens.
- `data/` contains collection, employee, and map data.
- `assets/` contains artwork and branding; `docs/` contains the museum floor plan.
