"""Fiche I-Novmicro : composer une mélodie (The Legend of Zelda).

D'après la fiche Composer une mélodie du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM,
CC BY-SA 4.0.

Joue en boucle sur le buzzer le thème principal de The Legend of Zelda (Koji Kondo, 1986),
transcrit sur 30 mesures en Sib majeur. Le son est coupé quand le programme s'arrête (Ctrl-C
avec `mpremote`).

Matériel : le buzzer de la carte, sur toutes les révisions. Aucun montage.

`tone(frequence, duree_ms)` lance la note et rend la main : la note s'arrête seule, d'où le
`sleep_ms()` qui attend la fin de sa durée. Une fréquence de 0 coupe le buzzer (silence). Un
petit silence de 30 ms sépare deux notes.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import no_tone, tone

# Fréquences des notes en hertz (Hz), 4e, 5e et 6e octaves avec bémols.
SILENCE = 0
DO_4 = 262
RE_4 = 294
MI_BEMOL_4 = 311
FA_4 = 349
SOL_BEMOL_4 = 370
SOL_4 = 392
LA_BEMOL_4 = 415
LA_4 = 440
SI_BEMOL_4 = 466
DO_5 = 523
RE_BEMOL_5 = 554
RE_5 = 587
MI_BEMOL_5 = 622
MI_5 = 659
FA_5 = 698
SOL_BEMOL_5 = 740
SOL_5 = 784
LA_BEMOL_5 = 831
LA_5 = 880
SI_BEMOL_5 = 932
DO_6 = 1047
RE_BEMOL_6 = 1109

# Durées en millisecondes (ms), exprimées relativement à CROCHE et NOIRE.
CROCHE = 250
NOIRE = 500
DOUBLE_CROCHE = CROCHE // 2  # 125 ms
TRIOLET_CROCHE = NOIRE // 3  # 166 ms — une croche dans un triolet
CROCHE_POINTEE = CROCHE + DOUBLE_CROCHE  # 375 ms
NOIRE_POINTEE = NOIRE + CROCHE  # 750 ms
BLANCHE = 2 * NOIRE  # 1000 ms
BLANCHE_POINTEE = BLANCHE + NOIRE  # 1500 ms

# fmt: off
partition = [
    # Mesures 1-4 — intro tenue, dialogue Sib-Fa et Lab-Solb-La
    (SI_BEMOL_4, BLANCHE + CROCHE), (FA_4, NOIRE), (SI_BEMOL_4, CROCHE),
    (LA_BEMOL_4, DOUBLE_CROCHE), (SOL_BEMOL_4, DOUBLE_CROCHE), (LA_4, BLANCHE + NOIRE_POINTEE),
    (SI_BEMOL_4, BLANCHE + CROCHE), (SOL_BEMOL_4, NOIRE), (SI_BEMOL_4, CROCHE),
    (LA_4, DOUBLE_CROCHE), (SOL_4, DOUBLE_CROCHE), (LA_4, BLANCHE + NOIRE_POINTEE),
    # Mesures 5-6 — silences (basse seule sur le morceau original)
    (SILENCE, 2 * BLANCHE),
    (SILENCE, 2 * BLANCHE),
    # Mesures 7-8 — motif iconique aéré + descente grave en réponse
    (SI_BEMOL_4, CROCHE_POINTEE), (SILENCE, DOUBLE_CROCHE),
    (FA_4, NOIRE), (SILENCE, CROCHE),
    (SI_BEMOL_4, CROCHE_POINTEE),
    (DO_5, DOUBLE_CROCHE), (RE_5, DOUBLE_CROCHE), (MI_BEMOL_5, DOUBLE_CROCHE),
    (FA_5, CROCHE_POINTEE), (SILENCE, CROCHE),
    (DO_4, DOUBLE_CROCHE), (RE_4, DOUBLE_CROCHE), (MI_BEMOL_4, DOUBLE_CROCHE), (FA_4, CROCHE),
    (SILENCE, NOIRE_POINTEE),
    # Mesures 9-10 — répétition du motif (avec sa réponse grave)
    (SI_BEMOL_4, CROCHE_POINTEE), (SILENCE, DOUBLE_CROCHE),
    (FA_4, NOIRE), (SILENCE, CROCHE),
    (SI_BEMOL_4, CROCHE_POINTEE),
    (DO_5, DOUBLE_CROCHE), (RE_5, DOUBLE_CROCHE), (MI_BEMOL_5, DOUBLE_CROCHE),
    (FA_5, CROCHE_POINTEE), (SILENCE, CROCHE),
    (DO_4, DOUBLE_CROCHE), (RE_4, DOUBLE_CROCHE), (MI_BEMOL_4, DOUBLE_CROCHE), (FA_4, CROCHE),
    (SILENCE, NOIRE_POINTEE),
    # Mesures 11-12 — relance vers la culmination
    (SI_BEMOL_4, NOIRE), (FA_4, NOIRE_POINTEE), (SI_BEMOL_4, CROCHE_POINTEE),
    (DO_5, DOUBLE_CROCHE), (RE_5, DOUBLE_CROCHE), (MI_BEMOL_5, DOUBLE_CROCHE),
    (FA_5, BLANCHE_POINTEE + TRIOLET_CROCHE), (SOL_BEMOL_5, TRIOLET_CROCHE),
    (LA_BEMOL_5, TRIOLET_CROCHE),
    # Mesures 13-14 — culmination Sib5 + redescente
    (SI_BEMOL_5, BLANCHE_POINTEE + TRIOLET_CROCHE), (LA_BEMOL_5, TRIOLET_CROCHE),
    (SOL_BEMOL_5, TRIOLET_CROCHE),
    (LA_BEMOL_5, 2 * TRIOLET_CROCHE), (SOL_BEMOL_5, TRIOLET_CROCHE), (FA_5, BLANCHE_POINTEE),
    # Mesures 15-17 — développement descendant Mib-Réb-Do
    (MI_BEMOL_5, CROCHE_POINTEE), (FA_5, DOUBLE_CROCHE), (SOL_BEMOL_5, BLANCHE),
    (FA_5, CROCHE), (MI_BEMOL_5, CROCHE),
    (RE_BEMOL_5, CROCHE_POINTEE), (MI_BEMOL_5, DOUBLE_CROCHE), (FA_5, BLANCHE),
    (MI_BEMOL_5, CROCHE), (RE_5, CROCHE),
    (DO_5, CROCHE_POINTEE), (RE_5, DOUBLE_CROCHE), (MI_5, BLANCHE), (SOL_5, NOIRE),
    # Mesure 18 — résolution sur Fa grave
    (FA_5, CROCHE), (FA_4, BLANCHE + NOIRE_POINTEE),
    # Mesures 19-22 — reprise + ascension vers le sommet absolu (Do6, Réb6)
    (SI_BEMOL_4, NOIRE), (FA_4, NOIRE_POINTEE), (SI_BEMOL_4, CROCHE_POINTEE),
    (DO_5, DOUBLE_CROCHE), (RE_5, DOUBLE_CROCHE), (MI_BEMOL_5, DOUBLE_CROCHE),
    (FA_5, BLANCHE_POINTEE + TRIOLET_CROCHE), (SOL_BEMOL_5, TRIOLET_CROCHE),
    (LA_BEMOL_5, TRIOLET_CROCHE),
    (SI_BEMOL_5, BLANCHE_POINTEE), (RE_BEMOL_6, NOIRE),
    (DO_6, NOIRE), (LA_5, BLANCHE), (FA_5, NOIRE),
    # Mesures 23-26 — oscillations descendantes Solb-Sib-La-Fa
    (SOL_BEMOL_5, BLANCHE_POINTEE), (SI_BEMOL_5, NOIRE),
    (LA_5, NOIRE), (FA_5, BLANCHE_POINTEE),
    (SOL_BEMOL_5, BLANCHE_POINTEE), (SI_BEMOL_5, NOIRE),
    (LA_5, NOIRE), (FA_5, BLANCHE), (RE_5, NOIRE),
    # Mesures 27-28 — descente diatonique Mib-Solb / Fa-Réb
    (MI_BEMOL_5, BLANCHE_POINTEE), (SOL_BEMOL_5, NOIRE),
    (FA_5, NOIRE), (RE_BEMOL_5, BLANCHE), (SI_BEMOL_4, NOIRE),
    # Mesures 29-30 — coda identique aux mesures 17-18, conclusion sur Fa4 grave
    (DO_5, CROCHE_POINTEE), (RE_5, DOUBLE_CROCHE), (MI_5, BLANCHE), (SOL_5, NOIRE),
    (FA_5, CROCHE), (FA_4, BLANCHE + NOIRE_POINTEE),
]
# fmt: on


def jouer_note(frequence, duree_ms):
    """Joue une note à la fréquence demandée pendant duree_ms."""
    tone(frequence, duree_ms)
    sleep_ms(duree_ms)


try:
    while True:
        for frequence, duree in partition:
            jouer_note(frequence, duree)
            sleep_ms(30)  # petit silence entre deux notes
finally:
    no_tone()
