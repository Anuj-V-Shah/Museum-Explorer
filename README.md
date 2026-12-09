# Museum Explorer

Museum Explorer is a software engineering class project designed to help address visitor accessibility at the Morgan Library & Museum. It explores the possibilities of Python's Tkinter GUI through an interactive kiosk for browsing the collection, exploring public floors, and finding transit routes. Features include spoken item information and directions for visitors with visual impairments, high-contrast display, Spanish interface text, and keyboard navigation for the floor tour.

## Screenshots

**Welcome screen** — visitors can start exploring; employees can sign in to manage the collection.

![Welcome screen with a visitor pass](docs/screenshots/login.png)

**Collection explorer** — browse artwork, search, and open directions.

![Collection explorer with artwork and a directions button](docs/screenshots/collection-explore.png)

**Directions popup** — see the item's location and choose a starting point.

![Directions popup showing the item location and the visitor's starting point](docs/screenshots/directions-popup.png)

**Directions** — follow a route between museum floors.

![Directions from the lower level to an item on the first floor](docs/screenshots/directions-english.png)

**Spanish interface** — search the collection and view directions with the interface in Spanish. Searches match the item titles stored in the collection.

![Directions displayed in Spanish across three museum floors](docs/screenshots/directions-spanish.png)

**Browse by location** — select a floor and room, shown here in high contrast.

![Browse by location with the high-contrast theme](docs/screenshots/browse-high-contrast.png)

## Download the project

Download the project in either of these ways:

**Clone with Git:**

```sh
git clone https://github.com/Anuj-V-Shah/Museum-Explorer.git
cd Museum-Explorer
```

**Download a ZIP:** Visit the [repository on GitHub](https://github.com/Anuj-V-Shah/Museum-Explorer), select **Code → Download ZIP**, extract the ZIP, and open a terminal in the extracted folder.

You may download and run the project for personal review and evaluation. Other copying, reuse, and redistribution require permission; see [LICENSE](LICENSE).

## Setup and run

Python 3.10 or newer and a Python installation with Tkinter are required.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 museum.py
```

On Windows, run the following in PowerShell from the project folder:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python museum.py
```

The app runs as a desktop window; an internet connection is only needed when opening Google Maps.

You can also run `museum_kiosk/museum_explorer.py` directly from your IDE.

## Using the kiosk

- Select **Explore collection** to browse or search without signing in. Select a starting location and use **Show directions** for a schematic route to an available item.
- Select **Browse by location** from the collection or Floors screen. Choose a room on the model or from the room list to see its floor and items. Select an item to preview its image and description, open it in the collection, or get directions.
- Use the circular speaker button in the header (or press **F8**) to hear the current item and its route; activate it again to stop. Item information is spoken in English. Speech uses the computer's system voice; Linux requires `espeak-ng` or `espeak`.
- The current collection records have images; records without an assigned image show an unavailable placeholder. See [image credits](assets/collection/README.md).
- Open **Floors** to explore the campus and its rooms. Scroll, use the arrow keys, or use the timeline. The regular tour moves automatically after five seconds of inactivity; location browsing stays on the selected room.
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

## Copyright

Copyright © 2026 Anuj V. Shah. All rights reserved. See [LICENSE](LICENSE) for permissions and restrictions.
