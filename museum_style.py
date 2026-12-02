"""Theme and typography for the museum window."""

from tkinter import font, ttk


THEMES = {
    "Light": {
        "background": "#f4f0e7", "surface": "#fffdf8", "text": "#202b24",
        "muted": "#505e53", "border": "#cecbbf", "accent": "#28513f",
        "hover": "#e5ebdf", "accent_hover": "#386a54", "accent_text": "#ffffff",
        "error": "#983a26",
    },
    "Dark": {
        "background": "#151e19", "surface": "#222e27", "text": "#f5efe3",
        "muted": "#bbc9bf", "border": "#46584c", "accent": "#bfd8bf",
        "hover": "#304438", "accent_hover": "#d2e7d1", "accent_text": "#15251c",
        "error": "#ffa38d",
    },
}
HERO_BACKGROUND = "#233c31"


class MuseumStyle:
    """Configure the fonts and widget colors for a Tk window."""

    def __init__(self, root):
        self.root = root
        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        sans = font.nametofont("TkDefaultFont").actual("family")
        serif = "Georgia" if "Georgia" in font.families(root) else "TkHeadingFont"
        self.body_font = (sans, -16)
        self.label_font = (sans, -15, "bold")
        self.heading_font = (serif, -36)

    def apply(self, theme):
        colors = THEMES[theme]
        style = self.style
        self.root.configure(background=colors["background"])
        style.configure("TFrame", background=colors["background"])
        style.configure("Rule.TFrame", background=colors["border"])
        style.configure("Panel.TFrame", background=colors["surface"], padding=32)
        style.configure("EntryDesk.TFrame", background=colors["surface"])

        style.configure("TLabel", background=colors["background"], foreground=colors["text"],
                        font=self.body_font)
        style.configure("Brand.TLabel", font=self.label_font)
        style.configure("Muted.TLabel", foreground=colors["muted"])
        style.configure("Section.TLabel", font=(self.heading_font[0], -29))
        style.configure("Panel.TLabel", background=colors["surface"])
        style.configure("Heading.Panel.TLabel", font=self.heading_font)
        style.configure("Field.Panel.TLabel", font=self.label_font)
        style.configure("Status.Panel.TLabel", background=colors["hover"], padding=(14, 12))
        style.configure("Intro.Panel.TLabel", foreground=colors["muted"])
        style.configure("Error.Panel.TLabel", foreground=colors["error"])

        style.configure("TButton", background=colors["surface"], foreground=colors["text"],
                        bordercolor=colors["border"], padding=(15, 9), font=self.label_font,
                        relief="flat", width=0, focusthickness=1, focuscolor=colors["accent"])
        style.map("TButton", background=[("active", colors["hover"])],
                  bordercolor=[("focus", colors["accent"])])
        style.configure("Pass.TButton", padding=(10, 10))
        style.configure("Selected.Pass.TButton", background=colors["hover"], bordercolor=colors["accent"])
        style.map("Selected.Pass.TButton", bordercolor=[("!disabled", colors["accent"])])
        style.configure("Primary.TButton", background=colors["accent"],
                        foreground=colors["accent_text"], bordercolor=colors["accent"],
                        focuscolor=colors["accent_text"], padding=(20, 12))
        style.map("Primary.TButton", background=[("active", colors["accent_hover"])])

        style.configure("TEntry", fieldbackground=colors["surface"], foreground=colors["text"],
                        bordercolor=colors["border"], insertcolor=colors["text"],
                        selectbackground=colors["accent"], selectforeground=colors["accent_text"],
                        padding=(12, 10))
        style.map("TEntry", bordercolor=[("focus", colors["accent"])],
                  lightcolor=[("focus", colors["accent"])],
                  darkcolor=[("focus", colors["accent"])])
        style.map("TEntry", fieldbackground=[("disabled", colors["background"])])

        style.configure("Treeview", background=colors["surface"], fieldbackground=colors["surface"],
                        foreground=colors["text"], bordercolor=colors["border"],
                        font=self.body_font, rowheight=29)
        style.map("Treeview", background=[("selected", colors["accent"])],
                  foreground=[("selected", colors["accent_text"])])
        style.configure("Treeview.Heading", background=colors["hover"], foreground=colors["text"],
                        font=self.label_font, relief="flat", padding=(8, 5))
        style.map("Treeview.Heading", background=[("active", colors["hover"])])
