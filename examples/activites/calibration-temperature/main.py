"""Activité « Calibrer le capteur de température » : un thermomètre comme référence.

Le programme affiche la température du capteur de la carte, moyennée sur les 10 dernières
secondes. Un thermomètre posé à côté de la carte donne la référence : après un appui sur MENU,
A et B règlent sa valeur (pas de 0,1 °C), MENU la valide. Le programme affiche l'écart
(écart = mesure - référence), puis la valeur corrigée en continu (valeur corrigée = mesure -
écart).

Pour le lycée, un second appui sur MENU, une fois la carte et le thermomètre placés dans un
lieu nettement plus chaud ou plus froid (au moins 5 °C d'écart), donne un second point : le
programme calcule alors un gain et un décalage, valeur corrigée = mesure x gain + décalage.
Un troisième appui recommence avec un seul point.

Attendre une dizaine de minutes avant de mesurer, carte et thermomètre loin d'une main, d'une
lampe ou d'un ordinateur. La carte chauffe : son capteur mesure la carte, plus chaude que l'air
de quelques degrés. L'écart trouvé contient cet échauffement ; il ne vaut que pour la même
utilisation de la carte (écran allumé, radio, alimentation).

Le programme lit le capteur par son pilote, sans la calibration que la carte a peut-être
enregistrée (clé `tc` de la zone de configuration) : il dit au démarrage si elle existe, et
mesure quand même l'écart du capteur seul. Il ne modifie rien sur la carte. Pour enregistrer
la correction, le programme d'enseignant `activites/calibration-temperature-reference` le fait.

Matériel : le capteur de température de la carte (BME280 sur une V1c, WSEN-HIDS sur une V1a ou
une V1b), son écran et un thermomètre.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from calibration import ask_value, mean, number, two_point
from show_lines import show_lines
from steami import Buttons, Screen, Steami

NB_MESURES = 10  # mesures de la moyenne glissante, une par seconde
PERIODE_MS = 1000
PAS_C = 0.1  # pas de réglage de la référence
ECART_MIN_C = 5.0  # écart minimal entre les deux points du lycée

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()


def afficher(lignes):
    ecran.clear()
    show_lines(ecran, lignes)
    ecran.show()


# Le capteur de référence de la carte, lu par son pilote partagé (sans la calibration).
if Steami.is_v1c():
    nom, capteur = 'bme280', Steami.bme280()
else:
    nom, capteur = 'wsen_hids', Steami.wsen_hids()
if capteur is None:
    print('Pas de capteur de température : le', nom, 'ne répond pas.')
    afficher(['Pas de capteur', 'de température'])
    while True:
        sleep_ms(1000)

config = Steami.config()
cle = nom
enregistree = config.get_temperature_calibration(nom) if config is not None else None
neutre = enregistree is None or (enregistree['gain'] == 1 and enregistree['offset'] == 0)
if neutre and config is not None and nom == 'wsen_hids':
    # Ancienne clé, que la carte applique encore au WSEN-HIDS quand l'entrée wsen_hids
    # manque ou est neutre (gain 1, décalage 0).
    ancienne = config.get_temperature_calibration('hts221')
    if ancienne is not None:
        cle, enregistree = 'hts221', ancienne
if enregistree is None:
    print("Aucune calibration de température n'est enregistrée pour le", nom, 'sur la carte.')
else:
    print(
        'Calibration enregistrée ({}) : gain={:.4f} décalage={:.2f} °C.'.format(
            cle, enregistree['gain'], enregistree['offset']
        )
    )
    print("Ce programme ne l'applique pas : il mesure le capteur seul.")
    afficher(['Calibration', 'enregistrée', 'non appliquée'])
    sleep_ms(2000)
print("La carte chauffe : son capteur mesure la carte, plus chaude que l'air.")


def lire():
    try:
        return capteur.temperature()
    except OSError:
        return float('nan')


mesures = []
points = []  # (mesure, référence), un ou deux
gain, decalage = 1.0, 0.0  # valeur corrigée = mesure x gain + décalage
dernier = ticks_ms() - PERIODE_MS


def corriger(mesure):
    return mesure * gain + decalage


while True:
    if ticks_diff(ticks_ms(), dernier) >= PERIODE_MS:
        dernier = ticks_ms()
        mesures.append(lire())
        mesures = mesures[-NB_MESURES:]
        moyenne = mean(mesures)
        if moyenne != moyenne:  # nan
            afficher(['Mesure', 'impossible'])
        elif not points:
            print('Mesure : {:.2f} °C'.format(moyenne))
            afficher(['Carte (C)', number(moyenne, 1), 'MENU : référence'])
        else:
            print('Mesure : {:.2f} °C, corrigée : {:.2f} °C'.format(moyenne, corriger(moyenne)))
            afficher(
                [
                    'Carte ' + number(moyenne, 1),
                    'Corrigé (C)',
                    number(corriger(moyenne), 1),
                    'MENU : point',
                ]
            )

    if boutons.was_pressed('MENU'):
        moyenne = mean(mesures)
        if moyenne != moyenne:
            continue
        if len(points) == 2:
            points = []
        reference = ask_value(ecran, boutons, 'Thermomètre', round(moyenne, 1), PAS_C, 'C', 1)
        points.append((moyenne, reference))
        if len(points) == 1:
            ecart = moyenne - reference
            gain, decalage = 1.0, -ecart
            print(
                'Mesure {:.2f} °C, référence {:.1f} °C : écart = {:.2f} °C.'.format(
                    moyenne, reference, ecart
                )
            )
            afficher(['Écart (C)', number(ecart, 2)])
        else:
            (m1, r1), (m2, r2) = points
            resultat = two_point(m1, r1, m2, r2, ECART_MIN_C)
            if resultat is None:
                points = points[:1]
                print("Points trop proches : au moins 5 °C d'écart entre les deux mesures.")
                afficher(['Points trop', 'proches', '5 C au moins'])
            else:
                gain, decalage = resultat
                print('Deux points : gain={:.4f} décalage={:.2f} °C.'.format(gain, decalage))
                afficher(['Gain {:.4f}'.format(gain), 'Dec. ' + number(decalage, 2)])
        sleep_ms(3000)

    sleep_ms(50)
