"""Schematic public floors based on the Morgan's published visitor map."""

from dataclasses import dataclass


def rectangle(left, top, right, bottom):
    return ((left, top), (right, top), (right, bottom), (left, bottom))


# Approximate positions translated from the supplied Floor 1 visitor plan into
# the schematic's coordinates. Repeated entries represent separate facilities.
FLOOR_ONE_FACILITIES = (
    ("WC", "All-gender restrooms", (137, 358)),
)

@dataclass(frozen=True)
class Building:
    footprint: tuple[int, int, int, int]
    height: int
    glazed: bool = False


WEST_WING = Building((77, 265, 151, 433), 65)
CENTRAL_PAVILION = Building((157, 282, 222, 406), 58, True)
GLAZED_LINK = Building((226, 268, 276, 378), 33, True)
EAST_WING = Building((282, 288, 384, 437), 46)

# Draw the far buildings first when viewed from the southwest.
BUILDINGS = (
    Building((270, 25, 356, 215), 52),
    Building((177, 184, 267, 262), 38, True),
    EAST_WING, GLAZED_LINK, CENTRAL_PAVILION, WEST_WING,
)
SITE = rectangle(47, 8, 418, 452)
ROAD = rectangle(47, 452, 418, 474)


@dataclass(frozen=True)
class Room:
    name: str
    description: str
    outline: tuple[tuple[int, int], ...]
    marker: tuple[int, int]


@dataclass(frozen=True)
class Floor:
    name: str
    title: str
    outline: tuple[tuple[int, int], ...]
    spaces: tuple[tuple[tuple[int, int], ...], ...]
    rooms: tuple[Room, ...]


# The plans share an approximate origin at Madison Avenue, at the bottom of the drawing.
FLOORS = (
    Floor(
        "Floor 2", "Exhibition gallery",
        ((164, 243), (206, 243), (206, 313), (225, 313), (225, 342), (279, 342),
         (279, 386), (206, 386), (206, 406), (149, 406), (149, 274), (164, 274)),
        (rectangle(166, 246, 188, 282), rectangle(222, 352, 269, 379)),
        (Room("Engelhard Gallery", "See changing exhibitions in the Madison Avenue pavilion.",
              ((153, 298), (172, 298), (172, 287), (198, 287), (198, 350), (207, 350),
               (207, 400), (153, 400)), (174, 365)),),
    ),
    Floor(
        "Floor 1", "Library and galleries",
        ((89, 183), (240, 183), (240, 148), (232, 148), (232, 93), (268, 93), (268, 25),
         (356, 25), (356, 16), (405, 16), (405, 338), (384, 338), (384, 437),
         (285, 437), (285, 387), (245, 387), (245, 406), (194, 406), (194, 387),
         (151, 387), (151, 395), (159, 400), (163, 409), (162, 420), (153, 429),
         (119, 429), (119, 433), (74, 433), (74, 316), (70, 316), (70, 309),
         (63, 303), (63, 284), (75, 271), (75, 245), (89, 245)),
        (rectangle(91, 185, 143, 241), rectangle(76, 264, 119, 353),
         rectangle(122, 284, 159, 330), rectangle(153, 189, 178, 243),
         rectangle(184, 246, 203, 280), rectangle(222, 245, 240, 285),
         rectangle(178, 351, 240, 388),
         rectangle(357, 20, 399, 284), rectangle(310, 339, 351, 385)),
        (
            Room("East Room", "Step inside Morgan’s historic library, lined with three tiers of bookcases.",
                 ((271, 29), (352, 29), (352, 73), (335, 73), (335, 91), (293, 91),
                  (293, 76), (271, 76)), (312, 55)),
            Room("Belle da Costa Greene’s Office", "The Morgan’s first director worked here. The room now displays antiquities.",
                 rectangle(235, 96, 266, 146), (250, 121)),
            Room("Rotunda", "The domed entrance to the historic library connects its main rooms.",
                 ((279, 95), (323, 95), (323, 145), (303, 145), (303, 160), (271, 160),
                  (271, 145), (281, 136), (281, 121), (269, 117)), (300, 119)),
            Room("Pierpont Morgan’s Study", "Visit the private study where Morgan met with guests.",
                 ((295, 166), (335, 166), (335, 146), (352, 146), (352, 214), (295, 214)),
                 (324, 190)),
            Room("Gilbert Court", "The glass-roofed central court links the historic buildings and galleries.",
                 ((183, 188), (251, 188), (251, 168), (268, 168), (268, 221), (254, 243),
                  (245, 295), (242, 244), (183, 244)), (222, 212)),
            Room("Clare Eddy Thaw Gallery", "This cube-shaped gallery uses filtered daylight to illuminate its exhibitions.",
                 rectangle(269, 228, 312, 275), (290, 251)),
            Room("Morgan Stanley Gallery East", "One of two exhibition galleries adjoining Marble Hall.",
                 rectangle(279, 291, 380, 334), (328, 312)),
            Room("Morgan Stanley Gallery West", "The West gallery sits across Marble Hall from the East gallery.",
                 rectangle(288, 390, 380, 433), (334, 411)),
        ),
    ),
    Floor(
        "Lower Level", "Performance and learning",
        ((83, 183), (257, 183), (257, 230), (302, 230), (302, 271), (258, 271),
         (258, 319), (165, 319), (165, 233), (83, 233)),
        (rectangle(175, 248, 194, 274), rectangle(209, 246, 224, 279),
         rectangle(169, 285, 239, 315)),
        (
            Room("Gilder Lehrman Hall", "The auditorium hosts concerts, lectures, and other live programs.",
                 ((90, 190), (145, 190), (145, 186), (199, 186), (199, 229), (145, 229),
                  (145, 224), (90, 224)), (139, 208)),
            Room("Lower Gallery", "This exhibition space is next to the entrance to Gilder Lehrman Hall.",
                 rectangle(202, 189, 236, 232), (219, 207)),
            Room("Goldsmith Education Center", "The center hosts workshops and other museum education programs.",
                 rectangle(253, 234, 298, 267), (277, 250)),
        ),
    ),
)
