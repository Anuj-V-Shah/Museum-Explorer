"""Theme and typography for the museum window."""

from tkinter import font, ttk


THEMES = {
    "Light": {
        "background": "#ffffff", "surface": "#ffffff", "text": "#151515",
        "muted": "#595959", "border": "#d6d6d6", "accent": "#b51224",
        "hover": "#f5e8e9", "accent_hover": "#8f0e1c", "accent_text": "#ffffff",
        "error": "#a20c1d",
    },
    "Dark": {
        "background": "#111111", "surface": "#202020", "text": "#ffffff",
        "muted": "#c5c5c5", "border": "#555555", "accent": "#ff6473",
        "hover": "#3a2023", "accent_hover": "#ff8792", "accent_text": "#18080a",
        "error": "#ff8792",
    },
}


class MuseumStyle:
    """Configure the fonts and widget colors for a Tk window."""

    def __init__(self, root):
        self.root = root
        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        available = set(font.families(root))
        sans = next((name for name in ("Kievit", "Avenir Next", "Avenir") if name in available),
                    font.nametofont("TkDefaultFont").actual("family"))
        serif = next((name for name in ("Dante", "Palatino", "Georgia") if name in available),
                     font.nametofont("TkTextFont").actual("family"))
        self.body_font = (sans, -16)
        self.label_font = (sans, -15, "bold")
        self.heading_font = (serif, -36)
        self.scale = 1.0

    def set_scale(self, scale):
        self.scale = scale
        sans = self.body_font[0]
        serif = self.heading_font[0]
        self.body_font = (sans, -round(16 * scale))
        self.label_font = (sans, -round(15 * scale), "bold")
        self.heading_font = (serif, -round(36 * scale))

    def px(self, value):
        return round(value * self.scale)

    def apply(self, theme):
        colors = THEMES[theme]
        style = self.style
        px = self.px
        self.root.configure(background=colors["background"])
        style.configure("TFrame", background=colors["background"])
        style.configure("Rule.TFrame", background=colors["border"])
        style.configure("Panel.TFrame", background=colors["surface"], padding=px(32))
        style.configure("EntryDesk.TFrame", background=colors["surface"])

        style.configure("TLabel", background=colors["background"], foreground=colors["text"],
                        font=self.body_font)
        style.configure("Brand.TLabel", font=(self.heading_font[0], -px(19)))
        style.configure("Muted.TLabel", foreground=colors["muted"])
        style.configure("ClockDate.TLabel", foreground=colors["muted"], font=(self.body_font[0], -px(12)))
        style.configure("ClockTime.TLabel", foreground=colors["text"], font=(self.heading_font[0], -px(16)))
        style.configure("Section.TLabel", font=(self.heading_font[0], -px(29)))
        style.configure("Panel.TLabel", background=colors["surface"])
        style.configure("Heading.Panel.TLabel", font=self.heading_font)
        style.configure("Field.Panel.TLabel", font=self.label_font)
        style.configure("Status.Panel.TLabel", background=colors["hover"], padding=(px(14), px(12)))
        style.configure("Intro.Panel.TLabel", foreground=colors["muted"])
        style.configure("Error.Panel.TLabel", foreground=colors["error"])

        style.configure("TButton", background=colors["surface"], foreground=colors["text"],
                        bordercolor=colors["border"], padding=(px(15), px(9)), font=self.label_font,
                        relief="flat", width=0, focusthickness=1, focuscolor=colors["accent"])
        style.map("TButton", background=[("active", colors["hover"])],
                  bordercolor=[("focus", colors["accent"])])
        style.configure("Header.TButton", background=colors["hover"], foreground=colors["text"],
                        bordercolor=colors["accent"], lightcolor=colors["accent"],
                        darkcolor=colors["accent"], relief="solid", borderwidth=1,
                        padding=(px(12), px(9)), font=(self.body_font[0], -px(14), "bold"))
        style.map("Header.TButton", background=[("active", colors["accent"])],
                  foreground=[("active", colors["accent_text"])],
                  bordercolor=[("focus", colors["accent"])])
        style.configure("Exit.TButton", background="#b51224", foreground="#ffffff",
                        bordercolor="#b51224", lightcolor="#b51224", darkcolor="#b51224",
                        relief="solid", borderwidth=1, padding=(px(12), px(9)),
                        font=(self.body_font[0], -px(14), "bold"), focuscolor="#ffffff")
        style.map("Exit.TButton", background=[("active", "#8f0e1c")],
                  foreground=[("active", "#ffffff")])
        style.configure("Pass.TButton", padding=(px(10), px(10)))
        style.configure("Selected.Pass.TButton", background=colors["hover"], bordercolor=colors["accent"])
        style.map("Selected.Pass.TButton", bordercolor=[("!disabled", colors["accent"])])
        style.configure("Primary.TButton", background=colors["accent"],
                        foreground=colors["accent_text"], bordercolor=colors["accent"],
                        focuscolor=colors["accent_text"], padding=(px(20), px(12)))
        style.map("Primary.TButton", background=[("active", colors["accent_hover"])])
        style.configure("DirectionsAction.TButton", background=colors["accent"],
                        foreground=colors["accent_text"], bordercolor=colors["accent"],
                        focuscolor=colors["accent_text"], padding=(px(32), px(16)),
                        font=(self.body_font[0], -px(18), "bold"))
        style.map("DirectionsAction.TButton", background=[("active", colors["accent_hover"])])
        style.configure("CollectionDirections.TButton", background="#ed0129", foreground="#ffffff",
                        bordercolor="#ed0129", focuscolor="#ffffff", padding=(px(32), px(16)),
                        font=(self.body_font[0], -px(18), "bold"))
        style.map("CollectionDirections.TButton", background=[("disabled", colors["hover"]),
                                                              ("active", "#ba0120")],
                  foreground=[("disabled", colors["muted"])])
        style.configure("EmployeeSignOut.TButton", background=colors["accent"],
                        foreground=colors["accent_text"], bordercolor=colors["accent"],
                        focuscolor=colors["accent_text"], padding=(px(20), px(12)),
                        font=(self.body_font[0], -px(18), "bold"))
        style.map("EmployeeSignOut.TButton", background=[("active", colors["accent_hover"])])
        style.configure("ChangeLocation.TButton", background=colors["surface"], foreground=colors["text"],
                        bordercolor=colors["accent"], lightcolor=colors["accent"],
                        darkcolor=colors["accent"], relief="solid", borderwidth=1,
                        padding=(px(15), px(9)), font=self.label_font)
        style.map("ChangeLocation.TButton", background=[("active", colors["hover"])])
        style.configure("Start.TButton", padding=(px(13), px(9)), font=self.body_font)
        style.configure("Selected.Start.TButton", padding=(px(13), px(9)), font=self.body_font,
                        background=colors["hover"], foreground=colors["accent"],
                        bordercolor=colors["accent"])
        style.map("Selected.Start.TButton", background=[("active", colors["hover"])])
        style.configure("FloorChoice.TButton", background=colors["hover"], foreground=colors["accent"],
                        bordercolor=colors["accent"], padding=(px(13), px(9)), font=self.body_font)
        style.map("FloorChoice.TButton", background=[("pressed", colors["accent"])],
                  foreground=[("pressed", colors["accent_text"])])
        style.configure("Selected.FloorChoice.TButton", background=colors["accent"],
                        foreground=colors["accent_text"], bordercolor=colors["accent"],
                        padding=(px(13), px(9)), font=self.body_font)
        style.map("Selected.FloorChoice.TButton", background=[("active", colors["accent"])],
                  foreground=[("active", colors["accent_text"])])
        style.configure("BrowseDirections.TButton", background=colors["hover"], foreground=colors["accent"],
                        bordercolor=colors["accent"], padding=(px(20), px(12)), font=self.label_font)
        style.map("BrowseDirections.TButton", background=[("pressed", "!disabled", colors["accent"])],
                  foreground=[("disabled", colors["muted"]), ("pressed", colors["accent_text"])])
        style.configure("GalleryArrow.TButton", font=(self.body_font[0], -px(24)),
                        padding=(px(15), px(11)), background=colors["surface"],
                        foreground=colors["text"], bordercolor=colors["border"])
        style.map("GalleryArrow.TButton", background=[("active", colors["hover"])])

        style.configure("Browse.TCombobox", fieldbackground=colors["surface"],
                        background=colors["surface"], foreground=colors["text"],
                        arrowcolor=colors["accent"], bordercolor=colors["border"],
                        lightcolor=colors["border"], darkcolor=colors["border"],
                        padding=(px(12), px(8)), arrowsize=px(20))
        style.map("Browse.TCombobox", fieldbackground=[("readonly", colors["surface"])],
                  foreground=[("readonly", colors["text"])],
                  bordercolor=[("focus", colors["accent"])])

        style.configure("TEntry", fieldbackground=colors["surface"], foreground=colors["text"],
                        bordercolor=colors["border"], insertcolor=colors["text"],
                        selectbackground=colors["accent"], selectforeground=colors["accent_text"],
                        padding=(px(12), px(10)))
        style.map("TEntry", bordercolor=[("focus", colors["accent"])],
                  lightcolor=[("focus", colors["accent"])],
                  darkcolor=[("focus", colors["accent"])])
        style.map("TEntry", fieldbackground=[("disabled", colors["background"])])

        style.configure("Treeview", background=colors["surface"], fieldbackground=colors["surface"],
                        foreground=colors["text"], bordercolor=colors["border"],
                        font=self.body_font, rowheight=px(29))
        style.map("Treeview", background=[("selected", colors["accent"])],
                  foreground=[("selected", colors["accent_text"])])
        style.configure("Treeview.Heading", background=colors["hover"], foreground=colors["text"],
                        font=self.label_font, relief="flat", padding=(px(8), px(5)))
        style.map("Treeview.Heading", background=[("active", colors["hover"])])
