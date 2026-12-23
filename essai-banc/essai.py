"""Lance chaque programme du sample sur une carte, et note les erreurs.

    PY=~/.local/share/pipx/venvs/mpremote/bin/python
    $PY essai-banc/essai.py --port /dev/ttyACM0 --seulement projets/de      # un premier essai
    $PY essai-banc/essai.py --port /dev/ttyACM0 --photos photos              # tout, environ 25 min

Chaque programme tourne quelques secondes avec des appuis simulés (appuis.py), puis il est interrompu.
Rien n'est écrit dans la flash de la carte. Les programmes du disque USB ne partent qu'avec --disque.
Résultat : essai-banc/resultats.md, à pousser sur cette branche.
"""

import argparse
import pathlib
import re
import subprocess
import time

from mpremote.transport_serial import SerialTransport

RACINE = pathlib.Path(__file__).resolve().parent.parent
DISQUE = ('battery-logger', 'data-logger', 'field-logger', 'sound-logger')
PILOTES = (
    'bq27441 imp34dt05 ism330dl lis2mdl mcp23009e steami-board steami-screen vl53l1x wsen-hids'
).split()
FIN = (
    'import gc\ngc.collect()\n'
    'print("\\n@@", gc.mem_free(), {k: v for k, v in globals().items() '
    'if type(v) in (int, float, bool, str) and k[0] != "_"})\n'
    'from steami import Led, no_tone\nLed().off()\nno_tone()\n'
)

a = argparse.ArgumentParser()
a.add_argument('--port', default='/dev/ttyACM0')
a.add_argument('--duree', type=float, default=9)
a.add_argument('--seulement', nargs='*')
a.add_argument('--photos', help='dossier des photos de la webcam')
a.add_argument('--webcam', default='/dev/video4')
a.add_argument('--disque', action='store_true', help='renomme aussi le fichier du disque USB')
a = a.parse_args()


def programmes():
    for f in sorted(RACINE.glob('examples/*/*/main*.py')):
        page, exemple = f.parts[-3], f.parts[-2]
        blocs = f.name == 'main-vittascience.py'
        if not (page in ('bases', 'projets') or (page in PILOTES and blocs)):
            continue
        if f.name not in ('main.py', 'main-vittascience.py'):
            continue
        if exemple in DISQUE and not a.disque:
            continue
        nom = f'{page}/{exemple}'
        if a.seulement and nom not in a.seulement:
            continue
        yield nom + (' (blocs)' if blocs else ''), f.read_text()


def lire(serie, secondes, fini=None):
    recu = b''
    fin = time.time() + secondes
    while time.time() < fin:
        n = serie.in_waiting
        if n:
            recu += serie.read(n)
            if fini and fini in recu:
                break
        else:
            time.sleep(0.02)
    return recu


carte = SerialTransport(a.port, 115200)
appuis = (RACINE / 'essai-banc/appuis.py').read_text()
lignes = []
if a.photos:
    pathlib.Path(a.photos).mkdir(exist_ok=True)
for nom, source in programmes():
    carte.enter_raw_repl(soft_reset=True)
    carte.exec_raw(appuis)
    carte.exec_raw_no_follow(source)
    photo = None
    if a.photos:
        time.sleep(1.5)
        cible = pathlib.Path(a.photos) / (re.sub(r'\W+', '-', nom).strip('-') + '.jpg')
        photo = subprocess.Popen(
            ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'v4l2', '-input_format', 'mjpeg']
            + ['-video_size', '1600x1200', '-i', a.webcam]
            + ['-vf', r'select=gte(n\,60),hflip,vflip,scale=800:-1', '-frames:v', '1', str(cible)]
        )
    recu = lire(carte.serial, a.duree, b'\x04')
    seul = b'\x04' in recu
    if photo:
        photo.wait(timeout=30)
    if not seul:
        for _ in range(3):
            carte.serial.write(b'\x03')
            suite = lire(carte.serial, 3, b'\x04')
            recu += suite
            if b'\x04' in suite:
                break
    recu += lire(carte.serial, 1, b'\x04>')
    texte = recu.decode('utf-8', 'replace')
    erreur = ''
    trace = re.search(r'Traceback.*', texte, re.S)
    if trace and 'KeyboardInterrupt' not in trace.group(0):
        erreur = trace.group(0).replace('\x04', '').replace('>', '').strip()
    try:
        carte.enter_raw_repl(soft_reset=False)
        bilan = carte.exec_raw(FIN)[0].decode('utf-8', 'replace').split('@@')[-1].strip()
    except Exception as e:  # la carte ne répond plus : à noter, puis redémarrer
        bilan = f'SANS RÉPONSE {e}'
        erreur = erreur or 'la carte ne répond plus après l’interruption'
        carte.serial.break_condition = True
        time.sleep(1)
        carte.serial.break_condition = False
        time.sleep(3)
    sortie = [x for x in texte.split('Traceback')[0].replace('\x04', '').splitlines() if x.strip()]
    print('ERREUR' if erreur else 'ok    ', nom, '| s’arrête seul' if seul else '', flush=True)
    lignes.append(
        f'## {"ERREUR" if erreur else "ok"} : {nom}{" (s’arrête seul)" if seul else ""}\n\n```text\n'
        + '\n'.join(sortie[:4] + (['...'] if len(sortie) > 8 else []) + sortie[4:][-4:])
        + (f'\n{erreur}' if erreur else '')
        + f'\n[mémoire libre, variables] {bilan[:600]}\n```\n'
    )
    (RACINE / 'essai-banc/resultats.md').write_text('# Essais sur carte\n\n' + '\n'.join(lignes))
carte.enter_raw_repl(soft_reset=True)
carte.exit_raw_repl()
carte.close()
print(len(lignes), 'programmes')
