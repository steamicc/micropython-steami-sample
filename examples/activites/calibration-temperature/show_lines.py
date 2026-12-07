"""Affiche des lignes de texte centrées, empilées au milieu de l'écran.

Module commun : la version de référence est dans `modules/`, chaque exemple en
garde une copie (voir `modules/README.md`). Il s'utilise avec un écran `steami.Screen`.
"""


def _in_circle(screen, text, y, h):
    """Vrai si le texte, centré, haut de h pixels à partir de la ligne y, tient dans le cercle."""
    cy = screen.center[1]
    dy = max(abs(y - cy), abs(y + h - 1 - cy))
    w = screen.text_width(text)
    return w * w + 4 * dy * dy <= 4 * screen.radius**2


def show_lines(screen, lines, gap=2):
    """Dessine les lignes de `lines`, centrées, empilées au milieu de `screen`.

    Toutes les lignes ont la même taille (police 8x8 sur 128 px, Spleen 8x16 sur
    240 px). `gap` est l'espace entre deux lignes, en huitièmes de la hauteur du
    texte. Sur l'écran rond, il diminue jusqu'à 0 pour que toutes les lignes
    tiennent dans le cercle. L'appelant efface l'écran avant et appelle `show()`
    après.
    """
    h = screen.text_height()
    n = len(lines)
    step = h
    top = 0
    for g in range(gap, -1, -1):
        step = h + h * g // 8
        top = (screen.height - (n - 1) * step - h) // 2
        if all(_in_circle(screen, t, top + i * step, h) for i, t in enumerate(lines)):
            break
    for i, text in enumerate(lines):
        screen.text(text, ((screen.width - screen.text_width(text)) // 2, top + i * step))
