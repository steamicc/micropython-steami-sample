"""Calculs et saisie aux boutons des activités de calibration.

Module commun : la version de référence est dans `modules/`, chaque exemple en
garde une copie (voir `modules/README.md`). Il s'utilise avec un écran
`steami.Screen` et des boutons `steami.Buttons`, et demande aussi une copie de
`show_lines.py` dans le dossier de l'exemple.

Convention des activités : écart = mesure - référence, et valeur corrigée =
mesure - écart. Au lycée, avec deux points : valeur corrigée = mesure x gain +
décalage.
"""

import math

from show_lines import show_lines


def _valid(values):
    return [v for v in values if not math.isnan(v)]


def mean(values):
    """Moyenne des valeurs qui ne sont pas `nan` ; `nan` s'il n'y en a aucune."""
    kept = _valid(values)
    if not kept:
        return float('nan')
    return sum(kept) / len(kept)


def two_point(measured_1, reference_1, measured_2, reference_2, min_gap):
    """Gain et décalage tels que mesure x gain + décalage = référence, aux deux points.

    Renvoie `(gain, offset)`, ou `None` quand une valeur est `nan` ou quand les deux
    mesures sont à moins de `min_gap` l'une de l'autre (le gain serait absurde).
    """
    if any(math.isnan(v) for v in (measured_1, reference_1, measured_2, reference_2)):
        return None
    if abs(measured_2 - measured_1) < min_gap:
        return None
    gain = (reference_2 - reference_1) / (measured_2 - measured_1)
    return gain, reference_1 - gain * measured_1


def center(minimum, maximum, min_span):
    """Milieu de [minimum, maximum] ; `None` si l'étendue est inférieure à `min_span`."""
    if maximum - minimum < min_span:
        return None
    return (minimum + maximum) / 2


def number(value, decimals, sign=False):
    """Texte de `value` avec `decimals` décimales (et son signe si `sign`).

    Une valeur qui s'arrondit à zéro s'écrit « 0.000 » ou « +0.000 », jamais « -0.000 ».
    """
    # Pas de format imbriqué ("{:.{}f}") : MicroPython ne le connaît pas.
    text = ('{:' + ('+' if sign else '') + '.' + str(decimals) + 'f}').format(value)
    if float(text) == 0:
        text = text.replace('-', '+' if sign else '')
    return text


def _text(steps, step, unit, decimals):
    value = steps * step
    if decimals == 0:
        return '{:d} {}'.format(round(value), unit)
    # Pas de format imbriqué ("{:.{}f}") : MicroPython ne le connaît pas.
    return ('{:.' + str(decimals) + 'f} {}').format(value, unit)


def ask_value(screen, buttons, title, start, step, unit, decimals):
    """Fait régler une valeur aux boutons : A retire `step`, B ajoute `step`, MENU valide.

    La valeur part de `start`. Elle est gardée comme un nombre entier de pas, pour que
    0,1 ajouté trois fois donne bien 0,3. Renvoie la valeur validée, arrondie à
    `decimals` décimales.
    """
    steps = round(start / step)
    while True:
        screen.clear()
        show_lines(screen, [title, _text(steps, step, unit, decimals), 'A- B+ MENU ok'])
        screen.show()
        name = buttons.wait_for_press()
        if name == 'A':
            steps -= 1
        elif name == 'B':
            steps += 1
        elif name == 'MENU':
            return round(steps * step, decimals)
