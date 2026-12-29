"""Palette et écart visuel (distance CIELAB) entre deux teintes."""

COLORS = {
    "rouge": "#e3000f", "bleu": "#1d3fbf", "jaune": "#ffd500",
    "vert": "#00873c", "noir": "#1a1a1a", "rose": "#ff77c8",
    "cyan": "#00c2e0", "marron": "#8b5a2b", "violet": "#8b1fa9",
    "vert clair": "#9be000", "orange": "#ff8200", "gris": "#9a9a9a",
}

# Teintes ajoutées pour le réseau complet (18 couleurs) : choisies une à une,
# la plus éloignée possible (CIELAB) de toutes les précédentes.
COLORS_18 = {
    **COLORS,
    "bleu vif": "#0000ff", "bordeaux": "#771144", "lavande": "#aaaaff",
    "kaki": "#cccc77", "magenta": "#ff00ff", "vert menthe": "#00ee77",
}


def lab(hex_color):
    """Conversion sRGB vers CIELAB."""
    def linear(u):
        return u / 12.92 if u <= 0.04045 else ((u + 0.055) / 1.055) ** 2.4
    r, g, b = (linear(int(hex_color[i:i + 2], 16) / 255) for i in (1, 3, 5))
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    fx, fy, fz = (t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
                  for t in (x, y, z))
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def gap(c1, c2):
    return sum((a - b) ** 2 for a, b in zip(lab(c1), lab(c2))) ** 0.5
