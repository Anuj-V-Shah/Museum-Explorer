"""Translations for kiosk controls and the museum tour."""
import re
import tkinter as tk

language = "en"
SPANISH = {
    "Explore the collection and discover the museum.": "Explora la colección y descubre el museo.",
    "Enter your employee name.": "Escribe tu nombre de empleado.",
    "Welcome to the Morgan. Enjoy your visit!": "Te damos la bienvenida al Morgan. ¡Disfruta tu visita!",
    "Choose a floor and room, then select an item for directions. Striped rooms are closed.": "Elige una planta y una sala; luego selecciona una obra para ver las indicaciones. Las salas rayadas están cerradas.",
    "Room closed. No exhibition right now.": "Sala cerrada. No hay exposición en este momento.",
    "Browse by location": "Explorar por ubicación",
    "Select a room to see what’s inside.": "Selecciona una sala para ver su contenido.",
    "Select a room": "Selecciona una sala",
    "Select a floor": "Selecciona una planta",
    "Item location": "Ubicación de la obra",
    "Cancel": "Cancelar",
    "← Cancel": "← Cancelar",
    "Show directions →": "Ver indicaciones →",
    "The toilet icon marks the approximate location of all-gender restrooms. Restrooms are also on the Lower Level.": "El icono de inodoro indica la ubicación aproximada de los baños para todos los géneros. También hay baños en el nivel inferior.",
    "All-gender restrooms": "Baños para todos los géneros",
    "Restrooms": "Baños",
    "Starting location": "Ubicación inicial",
    "Restrooms on Floor 1 near the Morgan Shop. Directions start from your selected location.": "Baños en la planta 1 cerca de la tienda Morgan. Las indicaciones comienzan en la ubicación seleccionada.",
    "Near the Morgan Shop. Location is approximate.": "Cerca de la tienda Morgan. La ubicación es aproximada.",
    "Head toward the Morgan Shop.": "Dirígete hacia la tienda Morgan.",
    "Floor 1 near the Morgan Shop": "Planta 1 cerca de la tienda Morgan",
    "Directions available": "Indicaciones disponibles",
    "Restrooms: Floor 1 near the Morgan Shop and on the Lower Level.": "Baños: planta 1 cerca de la tienda Morgan y en el nivel inferior.",
    "Choose a floor, then select a room on the map.": "Elige una planta y después selecciona una sala en el mapa.",
    "Items in this room": "Obras en esta sala",
    "No items in this room.": "No hay obras en esta sala.",
    "Open item": "Abrir obra",
    "Hear item and directions": "Escuchar la obra y las indicaciones",
    "Stop audio": "Detener audio",
    "No item is selected.": "No hay ninguna obra seleccionada.",
    "Audio unavailable. Check the system speech engine.": "Audio no disponible. Comprueba el sistema de voz del equipo.",
    "Playing audio. Item information is in English.": "Reproduciendo audio. La información de la obra está en inglés.",
    "Image unavailable": "Imagen no disponible",
    "Exit museum": "Salir del museo",
    "Transit": "Transporte", "Destination from the Morgan": "Destino desde el Morgan",
    "Walk + 4 or 5 train": "Caminar y tren 4 o 5",
    "Walk + 6 and E trains": "Caminar y trenes 6 y E", "Walk to Penn Station": "Caminar a Penn Station",
    "Walk north on Madison Avenue, then east on 42nd Street to Grand Central–42 St.": "Camina al norte por Madison Avenue y luego al este por la calle 42 hasta Grand Central–42 St.",
    "Take a downtown 4 or 5 train to Fulton St.": "Toma el tren 4 o 5 hacia el sur hasta Fulton St.",
    "Exit at Fulton St and follow signs west to the World Trade Center.": "Sal en Fulton St y sigue las indicaciones hacia el oeste hasta el World Trade Center.",
    "Walk south on Madison Avenue, then east on 33rd Street to the 33 St station.": "Camina al sur por Madison Avenue y luego al este por la calle 33 hasta la estación 33 St.",
    "Take an uptown 6 to 51 St and follow signs to Lexington Av/53 St.": "Toma el tren 6 hacia el norte hasta 51 St y sigue las indicaciones a Lexington Av/53 St.",
    "Take a Queens-bound E train to Court Sq–23 St.": "Toma el tren E hacia Queens hasta Court Sq–23 St.",
    "Walk south on Madison Avenue to East 34th Street.": "Camina al sur por Madison Avenue hasta East 34th Street.",
    "Turn west and continue along 34th Street to Seventh Avenue.": "Gira al oeste y sigue por la calle 34 hasta Seventh Avenue.",
    "Enter Penn Station at Seventh Avenue and 34th Street.": "Entra a Penn Station en Seventh Avenue y la calle 34.",
    "Floors": "Plantas", "3D Tour": "Recorrido 3D", "Directions": "Cómo llegar", "High contrast": "Alto contraste",
    "Contrast": "Contraste", "Standard view": "Vista estándar", "Standard": "Estándar",
    "Visitor": "Visitante", "Employee": "Personal", "Your name": "Tu nombre", "Password": "Contraseña",
    "Make a visitor pass and explore the collection.": "Crea un pase de visitante y explora la colección.",
    "Manage the museum collection.": "Administra la colección del museo.",
    "Explore collection  →": "Explorar la colección  →", "Sign in  →": "Iniciar sesión  →",
    "Enter your name to make your pass.": "Escribe tu nombre para crear tu pase.",
    "Enter your employee password.": "Escribe tu contraseña de empleado.",
    "Drag the badge or press Space": "Arrastra el pase o pulsa la barra espaciadora",
    "← End visit": "← Finalizar sesión", "Collection": "Colección", "Item name": "Nombre de la obra",
    "Search": "Buscar", "You are here": "Estás aquí", "Change location": "Cambiar ubicación",
    "Show directions": "Ver indicaciones", "1. Select a floor": "1. Elige una planta",
    "2. Select an area": "2. Elige una zona", "Done": "Listo", "← Back": "← Volver",
    "Explore the museum": "Explora el museo", "Scroll or use ↑ and ↓ to explore.": "Desplázate o usa ↑ y ↓ para explorar.",
    "Overview": "Vista general", "Street level": "Nivel de la calle", "Floor 2": "Planta 2",
    "Floor 1": "Planta 1", "Lower Level": "Nivel inferior", "Exhibition gallery": "Galería de exposiciones",
    "Library and galleries": "Biblioteca y galerías", "Performance and learning": "Espectáculos y aprendizaje",
    "See how the Morgan’s buildings connect across the campus.": "Descubre cómo se conectan los edificios del Morgan.",
    "Street-level galleries and the underground book vault.": "Galerías a nivel de calle y depósito de libros subterráneo.",
    "Starting point": "Punto de partida", "Open in Google Maps ↗": "Abrir en Google Maps ↗",
    "4 or 5 train + walk": "Tren 4 o 5 y caminar", "E to 6 train + walk": "Tren E, luego 6 y caminar",
    "Walk from Penn Station": "Caminar desde Penn Station",
    "Walk to Fulton St and take an uptown 4 or 5 to Grand Central–42 St.": "Camina hasta Fulton St y toma el tren 4 o 5 hacia el norte hasta Grand Central–42 St.",
    "Exit at East 42nd Street and walk west to Madison Avenue.": "Sal en East 42nd Street y camina hacia el oeste hasta Madison Avenue.",
    "Turn south on Madison Avenue. The entrance is between 36th and 37th Streets.": "Gira hacia el sur en Madison Avenue. La entrada está entre las calles 36 y 37.",
    "Take the Manhattan-bound E to Lexington Av/53 St.": "Toma el tren E hacia Manhattan hasta Lexington Av/53 St.",
    "Follow signs to 51 St and take the downtown 6 to 33 St.": "Sigue las indicaciones a 51 St y toma el tren 6 hacia el sur hasta 33 St.",
    "Walk west on East 33rd Street to Madison Avenue, then north to the museum.": "Camina hacia el oeste por East 33rd Street hasta Madison Avenue y luego al norte hasta el museo.",
    "Exit onto Seventh Avenue and head to West 34th Street.": "Sal a Seventh Avenue y dirígete a West 34th Street.",
    "Walk east on 34th Street to Madison Avenue.": "Camina hacia el este por la calle 34 hasta Madison Avenue.",
    "Turn north on Madison Avenue. The entrance is between 36th and 37th Streets.": "Gira hacia el norte en Madison Avenue. La entrada está entre las calles 36 y 37.",
    "Directions unavailable for this item": "No hay indicaciones disponibles para esta obra",
    "Scroll or swipe for the next step": "Desplázate para ver el siguiente paso",
    "Look for this item in the room.": "Busca esta obra en la sala.",
    "Go to the elevator or stairs by Gilbert Court.": "Ve al ascensor o a las escaleras junto a Gilbert Court.",
    "Go to the elevator or stairs.": "Ve al ascensor o a las escaleras.",
    "Swipe to browse": "Desliza para explorar", "Continue exploring": "Sigue explorando",
    "The collection is empty.": "La colección está vacía.",
    "No items in this category yet.": "Todavía no hay obras en esta categoría.",
    "Could not read museum.csv.": "No se pudo leer museum.csv.",
    "Enter the name of the item you want to find.": "Escribe el nombre de la obra que buscas.",
    "No matching items found. Try a shorter title or another word.": "No se encontraron obras. Prueba con un título más corto u otra palabra.",
    "See changing exhibitions in the Madison Avenue pavilion.": "Descubre exposiciones temporales en el pabellón de Madison Avenue.",
    "Step inside Morgan’s historic library, lined with three tiers of bookcases.": "Entra en la biblioteca histórica de Morgan, con tres niveles de estanterías.",
    "The Morgan’s first director worked here. The room now displays antiquities.": "La primera directora del Morgan trabajó aquí. Ahora se exhiben antigüedades.",
    "The domed entrance to the historic library connects its main rooms.": "La entrada abovedada conecta las salas principales de la biblioteca histórica.",
    "Visit the private study where Morgan met with guests.": "Visita el estudio privado donde Morgan recibía a sus invitados.",
    "The glass-roofed central court links the historic buildings and galleries.": "El patio central con techo de cristal conecta los edificios y galerías.",
    "This cube-shaped gallery uses filtered daylight to illuminate its exhibitions.": "Esta galería cúbica utiliza luz natural filtrada para iluminar sus exposiciones.",
    "One of two exhibition galleries adjoining Marble Hall.": "Una de las dos galerías de exposición junto a Marble Hall.",
    "The West gallery sits across Marble Hall from the East gallery.": "La galería oeste está frente a la galería este, al otro lado de Marble Hall.",
    "The auditorium hosts concerts, lectures, and other live programs.": "El auditorio acoge conciertos, conferencias y otros eventos en directo.",
    "This exhibition space is next to the entrance to Gilder Lehrman Hall.": "Este espacio expositivo está junto a la entrada de Gilder Lehrman Hall.",
    "The center hosts workshops and other museum education programs.": "El centro ofrece talleres y otros programas educativos del museo.",
    "Elevator or stairs": "Ascensor o escaleras", "East Room": "Sala Este",
    "Rotunda": "Rotonda", "Pierpont Morgan’s Study": "Estudio de Pierpont Morgan",
    "Belle da Costa Greene’s Office": "Despacho de Belle da Costa Greene",
    "Lower Gallery": "Galería inferior", "Goldsmith Education Center": "Centro educativo Goldsmith",
    "Engelhard Gallery": "Galería Engelhard", "Clare Eddy Thaw Gallery": "Galería Clare Eddy Thaw",
    "Morgan Stanley Gallery East": "Galería Morgan Stanley Este", "Morgan Stanley Gallery West": "Galería Morgan Stanley Oeste",
}
REVERSE = {value: key for key, value in SPANISH.items()}


def translate(text):
    if not isinstance(text, str):
        return text
    original = REVERSE.get(text, text)
    if language == "en":
        return original
    if original in SPANISH:
        return SPANISH[original]
    match = re.fullmatch(r"Room (\d+) of (\d+)", original)
    if match:
        return f"Sala {match[1]} de {match[2]}"
    match = re.fullmatch(r"Welcome to the Morgan, (.+)\. Enjoy your visit!", original)
    if match:
        return f"Te damos la bienvenida al Morgan, {match[1]}. ¡Disfruta tu visita!"
    if original.startswith("Take the elevator or stairs to ") and original.endswith("."):
        floor = original[len("Take the elevator or stairs to "):-1]
        return f"Toma el ascensor o las escaleras hasta {translate(floor)}."
    if original.startswith("Follow signs to ") and original.endswith("."):
        return f"Sigue las indicaciones hacia {translate(original[16:-1])}."
    return original


def translate_tree(widget):
    """Translate displayed labels without changing user-entered data or internal keys."""
    try:
        if not isinstance(widget, (tk.Entry, tk.Listbox, tk.Canvas)) and "text" in widget.keys():
            if not ("textvariable" in widget.keys() and widget.cget("textvariable")):
                current = widget.cget("text")
                # Retain the source for generated phrases and round-trip language changes.
                previous = getattr(widget, "_i18n_display", None)
                if current != previous:
                    widget._i18n_source = REVERSE.get(current, current)
                updated = translate(getattr(widget, "_i18n_source", current))
                if updated != current:
                    widget.configure(text=updated)
                widget._i18n_display = updated
        for child in widget.winfo_children():
            translate_tree(child)
    except tk.TclError:
        pass


class TranslatedCanvas(tk.Canvas):
    def create_text(self, *args, **kwargs):
        if "text" in kwargs:
            kwargs["text"] = translate(kwargs["text"])
        return super().create_text(*args, **kwargs)
