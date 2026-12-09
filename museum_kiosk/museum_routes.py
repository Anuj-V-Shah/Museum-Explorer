"""Schematic visitor routes aligned with the Morgan's published floor map."""

from dataclasses import dataclass

from museum_kiosk.museum_floors import FLOORS, FLOOR_ONE_FACILITIES


COURT = "Gilbert Court"
SOUTH = "South Court"
MARBLE = "Marble Hall"
FLOOR_CHANGE = "Elevator or stairs"
RESTROOM = "All-gender restrooms"
RESTROOM_ITEM = {"Item": RESTROOM, "Category": "Restrooms", "Location": RESTROOM,
                 "Description": "On Floor 1 near the Morgan Shop. The location is approximate.",
                 "OnView": "Yes", "Source": ""}
ROOM_POINTS = {
    room.name: (index, room.marker)
    for index, floor in enumerate(FLOORS)
    for room in floor.rooms
}
ROOM_POINTS[RESTROOM] = (1, FLOOR_ONE_FACILITIES[0][2])
ROOM_FLOORS = {name: FLOORS[index].name for name, (index, _) in ROOM_POINTS.items()}
ONLINE_CATEGORIES = {"Press", "Videos", "Digital Facsimile", "Online Exhibitions"}


@dataclass(frozen=True)
class RoutePoint:
    name: str
    floor: int
    marker: tuple[int, int]


@dataclass(frozen=True)
class ModelRoute:
    item_name: str
    destination: str
    on_view: bool
    points: tuple[RoutePoint, ...]


START_POINTS = {
    "Engelhard Gallery · Floor 2": RoutePoint("Engelhard Gallery", 0, (174, 365)),
    "Central landing · Floor 2": RoutePoint("Central landing", 0, (205, 344)),
    "East elevator · Floor 2": RoutePoint("East elevator", 0, (245, 365)),
    "Gilbert Court · Floor 1": RoutePoint(COURT, 1, (222, 212)),
    "South Court · Floor 1": RoutePoint(SOUTH, 1, (222, 310)),
    "Marble Hall · Floor 1": RoutePoint(MARBLE, 1, (270, 365)),
    "West landing · Lower Level": RoutePoint("West landing", 2, (175, 250)),
    "Central elevator · Lower Level": RoutePoint("Central elevator", 2, (220, 255)),
    "Lower Gallery entrance · Lower Level": RoutePoint("Lower Gallery entrance", 2, (225, 230)),
}
LOCATIONS = tuple(START_POINTS)
COURT_POINT = START_POINTS["Gilbert Court · Floor 1"]
SOUTH_POINT = START_POINTS["South Court · Floor 1"]
MARBLE_POINT = START_POINTS["Marble Hall · Floor 1"]
FLOOR_ENTRIES = (
    START_POINTS["Central landing · Floor 2"],
    SOUTH_POINT,
    START_POINTS["Central elevator · Lower Level"],
)
LIFT_POINTS = (
    RoutePoint(FLOOR_CHANGE, 0, (218, 344)),
    RoutePoint(FLOOR_CHANGE, 1, (194, 307)),
    RoutePoint(FLOOR_CHANGE, 2, (184, 258)),
)
HISTORIC_ROOMS = {"East Room", "Belle da Costa Greene’s Office", "Rotunda",
                  "Pierpont Morgan’s Study"}
SOUTH_GALLERIES = {"Clare Eddy Thaw Gallery", "Morgan Stanley Gallery East",
                   "Morgan Stanley Gallery West"}


def route_for(start, item):
    """Return a route for a listed room with visitor directions enabled."""
    destination = item.get("Location", "")
    if item.get("OnView") != "Yes" or destination not in ROOM_POINTS:
        return None

    origin = START_POINTS.get(start, COURT_POINT)
    target_floor, marker = ROOM_POINTS[destination]
    points = [origin]

    def add(point):
        if point != points[-1]:
            points.append(point)

    if origin.floor != target_floor:
        direction = 1 if target_floor > origin.floor else -1
        for floor in range(origin.floor, target_floor, direction):
            add(LIFT_POINTS[floor])
            add(LIFT_POINTS[floor + direction])
        add(FLOOR_ENTRIES[target_floor])

    if target_floor == 1:
        if destination in HISTORIC_ROOMS or destination == COURT:
            if points[-1].name == MARBLE:
                add(SOUTH_POINT)
            if points[-1].name != COURT:
                add(COURT_POINT)
            if destination in HISTORIC_ROOMS and destination != "Rotunda":
                add(RoutePoint("Rotunda", 1, (300, 119)))
        elif destination in SOUTH_GALLERIES:
            if points[-1].name == COURT or (points[-1].name == MARBLE
                                            and destination != "Morgan Stanley Gallery West"):
                add(SOUTH_POINT)
            if destination == "Morgan Stanley Gallery West":
                add(MARBLE_POINT)
        elif destination == RESTROOM and points[-1].name != SOUTH:
            add(SOUTH_POINT)
    elif target_floor == 2 and destination == "Gilder Lehrman Hall":
        add(START_POINTS["West landing · Lower Level"])

    add(RoutePoint(destination, target_floor, marker))
    return ModelRoute(item.get("Item", "Item"), destination, True, tuple(points))


def directions(start, item):
    """Summarize the same room route used by the model."""
    route = route_for(start, item)
    if route is None:
        return "A display route has not been assigned for this item."
    target_floor = ROOM_FLOORS[route.destination]
    origin = route.points[0]
    if FLOORS[origin.floor].name == target_floor:
        return f"From {origin.name}, follow the route to {route.destination}."
    return (f"From {origin.name}, take the elevator or stairs to {target_floor}. "
            f"Follow the route to {route.destination}.")
