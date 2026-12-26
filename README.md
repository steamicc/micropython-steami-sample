# micropython-steami-sample

MicroPython programs for the [STeaMi](https://github.com/steamicc) board, in French. They are
the twins of the sketches of
[arduino-steami-sample](https://github.com/steamicc/arduino-steami-sample): each example
carries the same `page/example` identifier as its twin sketch. The examples that belong to one
driver stay next to it in
[micropython-steami-lib](https://github.com/steamicc/micropython-steami-lib/tree/main/lib), in
each `lib/<driver>/examples/` folder.

Three pages have no twin sketch yet:

- `examples/bases/`: 18 very short programs, one notion of Python each, explained in
  [Bases de Python](https://wiki.steami.cc/docs/software/micropython/apprendre/bases/);
- `examples/projets/`: 30 small games, tools and models that need no wiring, explained in
  [Petits projets](https://wiki.steami.cc/docs/software/micropython/projets/);
- `examples/exao/`: experiments for science teachers (ExAO), one activity per folder, most
  adapted from The Dexter Lab and SteamCity; each records its measures with the shared module
  `releve` (and `suivi` for the recordings that last hours).

The wiki gives a challenge and its solution for each program of `bases` and `projets`: when one of
these programs changes, check that its solution there still applies.

## Layout

```text
examples/
  <page>/
    <example>/
      main.py
modules/        reference copy of the modules shared by several examples
scripts/        the repository checks
```

- One folder per example, with a `main.py`. The documentation of the example is the docstring
  at the top of that file: what it does, the hardware it needs, how it works. An example may
  also have a `main-vittascience.py`, the version that converts to Vittascience blocks (the
  `blocs` job checks that the example, as the wiki shows it, opens in the editor without a
  generic block and converts back to the same program or an equivalent one; the examples built on features without
  blocks are listed in `blocs-exemptes.txt`).
- An example is standalone: it runs from its own folder and needs nothing outside it. The
  modules it imports (a BLE helper, the software servo...) are copied next to its `main.py`.
  The Jacdac programs and `exao/co2-aeration` are the exception: they import the `jacdac` or the
  `scd4x` library, installed once on the board (see [Requirements](#requirements)), and
  `scripts/check-imports.py` checks that their docstring gives the command that installs it.
- An example that needs such a library declares it in a `package.json` next to its `main.py`,
  in the format of `mip`:
  `{"deps": [["github:steamicc/micropython-steami-lib/lib/jacdac", "latest"]]}`. The wiki and
  the online editor read it from the release archive to install the library in one click, and
  `scripts/check-imports.py` checks that it matches the imports of the example.
- The example is identified as `page/example` (for example `io/leds-boutons`): both parts are
  in lower case kebab case, matching
  `^[a-z0-9]+(-[a-z0-9]+)*/[a-z0-9]+(-[a-z0-9]+)*$`, and the identifier is the one of the twin
  sketch in arduino-steami-sample.
- `modules/` holds the **reference copy** of each shared module (see
  [`modules/README.md`](modules/README.md)). Edit it there only, then run
  `python scripts/sync-modules.py` to copy it into every example that holds a file of the same
  name; the CI checks that the copies are identical.
- A project that runs on several boards has one folder per board, for example
  `scenario-1-peripheral-1`, `scenario-1-peripheral-2` and `scenario-1-relay`: each folder is
  copied to its own board.

## Classification

`classement.json` says where each example goes in the
[editor](https://python.steami.cc) and in the wiki. It sorts the examples by what one wants to
do, not by component or by origin: learn, explore the board, make a project, follow a course.

- A new example goes in one list (`programmes`), at the place where it should show. When it is
  too close to another one, it goes in `variantes` instead, with that other one: the lists leave
  it out, the search and its own address still find it.
- When it needs more than one board, `materiel` says what, in a few words of French.
- A sketch of arduino-steami-sample that has no twin here goes in `arduino`, with its group.

`python scripts/check-classement.py` names what is missing.

## Conventions

- Code, comments and identifiers are in French. The API of the shared modules in `modules/` is
  in English, in `snake_case`, like the `steami` layer.
- The documentation of an example is the docstring of its `main.py`, not a README.
- Use the [`steami` layer](https://github.com/steamicc/micropython-steami-lib/tree/main/lib/steami)
  (`Screen`, `Led`, `Buttons`, `Microphone`, `tone`...) rather than the pins: it picks the right
  chip for the board release.
- Create the screen and call `begin()` before the big imports (BLE, for example): the frame of
  the screen needs one large block of RAM.
- The twin Arduino sketch is the reference (texts, thresholds), unless a bug tracked by an
  issue says otherwise.

## Requirements

- **Board**: STeaMi, any release (V1a, V1b or V1c).
- **Firmware**: the STeaMi MicroPython firmware **v0.63.3 or later**
  (`steami-micropython-firmware-vX.Y.Z.hex`), from the
  [micropython-steami-lib releases](https://github.com/steamicc/micropython-steami-lib/releases).
  It includes the drivers, the `steami` layer and `aioble`.
- **Jacdac programs** (`communication/jacdac-*`): firmware v0.74.0 or later (v0.85.0 or later for
  the modules of the kit B, v0.87.0 or later for those of the
  Climate Action Kit, v0.88.0 for its Line Sensor), and the `jacdac`
  library, which is not frozen in the firmware. Install it once on the board, and again after each
  firmware flash:
  `mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.
- **CO2 program** (`exao/co2-aeration`): the `scd4x` library, not frozen either and installed the
  same way: `mpremote mip install github:steamicc/micropython-steami-lib/lib/scd4x`.
- **Tooling**: [mpremote](https://docs.micropython.org/en/latest/reference/mpremote.html), the
  official MicroPython tool.

### Hardware releases

The examples read the sensors through the `steami` layer, which detects the board release and
picks the right chip: temperature and humidity come from the WSEN-HIDS on a V1a/V1b and from
the BME280 on a V1c. A sensor missing on the board (for example the APDS-9960 light sensor on a
V1c) reads as 0 or `nan`, with a one-time `[STeaMi] ... (E20)` message on the console.

The examples draw through `steami.Screen`, which offers the drawing API of
[`steami_screen`](https://github.com/steamicc/micropython-steami-lib/tree/main/lib/steami_screen)
and picks the screen of the release:

| Release | Screen |
| --- | --- |
| V1c | GC9A01 round TFT, 240x240, 16-colour palette |
| V1a, V1b | SSD1327 OLED, 128x128, 16 grey levels |

The layouts are designed for 128 px and scaled on the 240 px screen, and the text stays inside
the circle of the V1c.

## Run an example

1. Install mpremote and check that the board is detected:

   ```bash
   pip install mpremote
   mpremote connect list
   ```

2. Run the example without copying it. Mount its folder, which makes the modules next to
   `main.py` importable, open the REPL and import `main`:

   ```bash
   cd examples/activites/led-blink
   mpremote soft-reset mount . repl
   ```

   ```text
   >>> import main
   ```

   `soft-reset` clears the modules already imported: without it, mpremote 1.30 and later run the
   previous version of a file changed since.

   `Ctrl+C` stops the program, `Ctrl+]` quits mpremote. Do not use
   `mpremote soft-reset mount . run main.py` for a program that never ends: `Ctrl+C` then hangs
   mpremote, which tries to unmount the folder while the board is still running the program.
   If it hangs, close the terminal or press RESET on the board.

3. Or install it, so that it runs on every boot:

   ```bash
   cd examples/activites/led-blink
   mpremote cp *.py :
   mpremote reset
   ```

4. Open a REPL (optional) with `mpremote`; `Ctrl+C` stops the program, `Ctrl+D` soft resets the
   board. A program started with `mpremote run main.py` keeps running on the board after
   `Ctrl+C`, which only closes mpremote: the next mpremote command, `mpremote exec "pass"` for
   example, stops it.

## Examples

`activites`

- `battery-*` (9) — measure the current drawn by the BLE modes, the buzzer, the distance sensor,
  the LEDs, the screen and the temperature and humidity sensor
- `ble-beacon` — a BLE beacon
- `ble-hot-cold` — a "hot / cold" treasure hunt with BLE
- `ble-room-mapper` — record the RSSI in a room
- `ble-rssi-proximity` — a BLE proximity detector
- `ble-steami-adv` — boards that share their distance by BLE advertising
- `ble-steami-talk-central`, `ble-steami-talk-peripheral` — two boards talking over a BLE connection
- `ble-thermometer-scanner` — read Xiaomi thermo-hygrometers over BLE
- `ble-trilateration` — indoor positioning by BLE trilateration
- `buzzer-self-test` — the board listens to its own buzzer
- `calibration-accelerometre`, `calibration-boussole`, `calibration-microphone`,
  `calibration-temperature` — calibrate a sensor step by step against a reference (gravity, the
  Earth's field, a sound level meter, a thermometer); they write nothing to the board
- `calibration-temperature-reference` — teacher tool: store the correction of the reference
  temperature sensor measured against a thermometer (it writes to the config zone)
- `calibration-verifier-cap` — check the heading after the compass calibration (Vittascience blocks)
- `clap-led` — a clap switches the blue LED
- `demo` — a menu that tours the board
- `dino-steam` — an endless runner game
- `led-basic-toggle` — light the three LEDs one after the other, once
- `led-blink` — blink every combination of the RGB LED, with the screen
- `pwm-servo-sweep` — sweep a servo motor from 0 to 180 degrees with the Jacdac Servo module
- `robot-ks4034f-*` (6) — drive the Keyestudio KS4034F robot car (basic moves, motors, line
  follower, ultrasonic obstacle avoidance, servo radar, full test bench)
- `scenario-1-*`, `scenario-2-*`, `scenario-3-*` (3 + 4 + 6 folders) — multi-board BLE scenarios
  (sensor, actuator and relays; a mesh of 3 peripherals and 3 relays), one folder per board
- `snake` — Snake in a circle
- `sound-meter` — the sound level on a gauge, in dB SPL (estimate)
- `tic-tac-toe` — Connect Four in a circle (the folder keeps the name `tic-tac-toe`)
- `tuner` — the frequency of a sound and the nearest note

`apds9960`

- `color-lamp` — the dominant colour and the RGBC values on the screen, with a calibration of the
  ambient light (V1a and V1b only)
- `light-theremin` — the ambient light plays the notes of a pentatonic scale on the buzzer (V1a
  and V1b only)

`avance`

- `memoire-libre` — the free memory of the heap, before and after the screen and a sensor
- `timer` — a software `machine.Timer` that blinks the green LED
- `interruption` — count the falling edges of button A with `Pin.irq`
- `duree-boucle` — the duration of a loop in bytecode, `native` and `viper`
- `trois-taches` — three `asyncio` tasks at once: LED, screen and button A

`ble`

- `reference-xiaomi` — compare the temperature and humidity of the board with a Xiaomi sensor

`batterie`

- `niveau` — the charge, the voltage and the current of the battery

`bme280`

- `weather-station` — temperature, pressure, humidity and altitude every 5 s, appended to the file
  of the USB disk (V1c only; it writes)

`boussole`

- `cap` — a compass rose that follows the heading of the board
- `inclinee` — the heading of a tilted board, flat and tilt-compensated

`bq27441`

- `battery-logger` — log the battery every minute to the file of the USB disk (it writes)
- `charging-monitor` — the charge state, the percentage, the current and the time left on the screen
- `low-battery-alert` — blink the LED at 20 % and sound the buzzer at 5 %
- `tamagotchi` — a creature that ages with the battery and is fed or played with using the D-PAD

`carte`

- `toutes-les-cartes` — temperature, pressure, altitude and distance with the classes of `steami`
- `drivers-partages` — the temperature read by hand with the shared drivers (`claim()`)
- `mes-drivers` — create the drivers of the USB disk file on the internal bus
- `premier-programme` — the first program: the temperature on the screen and in the console
  (Vittascience blocks)
- `version` — the board release and whether it has a distance sensor, on the screen

`communication`

- `ble-voisins` — list the Bluetooth devices around, from the strongest signal to the weakest
- `ble-temperature` — a Bluetooth thermometer (Environmental Sensing service)
- `ble-telephone` — send the temperature to a phone every second over a Bluetooth serial link (Nordic UART Service, module `stm32_ble_uart.py`)
- `i2c-interne` — the board release and the addresses on the internal I2C bus
- `i2c-externe` — the addresses of the modules on the external I2C bus (STEMMA QT / Qwiic)
- `bme280-externe` — read an external BME280 module on the external I2C bus
- `spi2` — check the external SPI bus with a wire between P14 and P15
- `jacdac` — send a text on the Jacdac line and read it back
- `jacdac-lumiere`, `jacdac-anneau`, `jacdac-bouton`, `jacdac-bouton-rotatif`, `jacdac-curseur`,
  `jacdac-aimant` — one module of the KittenBot Jacdac kit A: the light level, the RGB ring, the
  presses of the keycap button, the rotary button, the slider on the ring, the magnet sensor
- `jacdac-accelerometre`, `jacdac-environnement`, `jacdac-relais`, `jacdac-vibreur`, `jacdac-servo`,
  `jacdac-bande`, `jacdac-alimentation` — one module of the KittenBot Jacdac kit B: the forces and
  gestures, the temperature and humidity, the relay, the vibration motor, a servo, an LED strip, the
  Power module. The relay, the servo and the strip need the Power module and its charger
- `jacdac-humidite-sol`, `jacdac-soleil`, `jacdac-sonar`, `jacdac-ligne` — one sensor of the Climate
  Action Kit (Forward Education): the moisture of the soil, the light, the distance, a line on the
  ground. Its Dial Button, Touch Sensor and LED Lights run the programs `jacdac-bouton-rotatif`,
  `jacdac-bouton` and `jacdac-anneau`
- `jacdac-ph` — the pH of a liquid, with the pH Sensor of Forward Education and its probe
- `jacdac-lumiere-anneau` — the more light, the bluer the RGB ring
- `jacdac-deux-boutons` — two keycap buttons, bound by pressing them (`choose()`)
- `jacdac-modules` — list the Jacdac modules on the bus every two seconds
- Jacdac demos, several modules combined, most of them with the screen:
  `jacdac-lampe-animee` (five ring animations: the button picks one, the slider sets the speed, a
  hand over the light sensor dims the ring), `jacdac-plug-and-play` (each module plugged in adds
  its effect, the screen lists the modules live), `jacdac-coffre-fort` (a safe opened with the
  rotary button and a magnet key), `jacdac-roue-chance` (stop the spinning light on the target),
  `jacdac-course` (a two-player race), `jacdac-theremine` (the slider plays, the hand adds
  vibrato), `jacdac-simon`, `jacdac-un-deux-trois-soleil` (turn on green, freeze on red),
  `jacdac-chasse-tresor` (the magnet sensor finds a hidden magnet), `jacdac-pong` (one player),
  `jacdac-pong-duel` (two players, best with two sliders), `jacdac-pong-moities` (two sliders, each
  player defends one half of the round edge), `jacdac-pong-rond` (two players, the bats turn along
  the edge; best with two rotary buttons), `jacdac-telecran` (two sliders draw),
  `jacdac-boite-rythmes` (an 8-step sequencer),
  `jacdac-partition` (compose 8 notes), `jacdac-melangeur` (mix red, green and blue),
  `jacdac-vote` (a yes/no vote with a histogram)
- Jacdac demos of the kit B: `jacdac-niveau` (a spirit level with the module on the end of its
  cable), `jacdac-de` (shake the module to roll a die, the motor counts the points),
  `jacdac-ventilation` (the relay starts a fan above a set temperature),
  `jacdac-thermometre-aiguille` (a servo is the needle of a thermometer)
- Jacdac demos of the Climate Action Kit: `jacdac-plante` (a plant that asks for water),
  `jacdac-radar` (a parking radar), `jacdac-chasse-soleil` (find the brightest direction),
  `jacdac-cuve` (the level of a rainwater tank, a beep when it runs low), `jacdac-code-barres`
  (roll the Line Sensor over a paper barcode to read a number from 0 to 15)
- Jacdac projects that combine the Climate Action Kit and the kit B: `jacdac-arrosage` (waters a
  plant in short doses, stops when the tank seems empty; never leave it unattended),
  `jacdac-canne` (a cane that vibrates faster near an obstacle, a game for two)
- Jacdac demos that combine modules of the KittenBot kits A and B; the servos, the LED strip and
  the relay need the Power module and its charger:
  `jacdac-barriere` (a car park barrier: the light sensor sees the car pass), `jacdac-serre` (a
  greenhouse window opens with the heat), `jacdac-bras` (a two-servo arm records a gesture and
  replays it), `jacdac-antivol` (an alarm for an object that is moved, a magnet is the key),
  `jacdac-oeuf` (carry an egg without shaking it), `jacdac-tresor-aveugle` (find a magnet with
  your eyes closed, guided by the vibrations), `jacdac-tir-corde` (a two-player tug of war on a
  LED strip), `jacdac-baguette` (a magic wand: one gesture, one light effect),
  `jacdac-minuterie` (a stairwell light that switches off by itself; 5 V at most, never the mains)
- `console` — write to the console and send the temperature to the Vittascience graph every
  second (Vittascience blocks)

`daplink-flash`

- `sensor-log` — write 200 simulated rows to `SENSORS.CSV` on the USB drive (erases the file), then read them back and print the statistics

`distance`

- `mesure` — the distance of the object in front of the sensor, in mm, on the screen and in the
  console
- `proximite` — the red LED lights when an object is closer than 10 cm

`ecran`

- `premier-programme` — a title, a value and a subtitle on the screen
- `formes`, `texte`, `couleurs` — shapes, centred text and colour bands
- `humidite` — the humidity as a title, a value and a bar
- `deux-valeurs` — the temperature and the humidity side by side, with a comfort verdict
- `jauge` — the distance on a ring gauge
- `graphe` — the last 30 distances as a curve
- `menu` — a menu whose selection moves by itself
- `boussole` — a compass rose
- `montre` — an analogue watch
- `visages` — the sixteen built-in faces and signs, then a custom 8x8 drawing
- `titre-valeur-barre` — the distance as a title, a value and a bar

`environnement`

- `meteo` — temperature, humidity, pressure and altitude
- `rosee` — the dew point in the console, every 2 seconds

`exao`

- `ensoleillement` — follow the sunlight over a day with the Jacdac Light Sensor, one measure
  every 2 minutes recorded in the file of the USB disk (it writes; the `jacdac` library is not in
  the firmware)
- `acceleration-corps` — measure the acceleration of the body (jump, walk, lift), series of 2 s at
  50 Hz recorded in the file of the USB disk (it writes; the board alone)
- `pendule` — the period of a pendulum over 10 periods, a magnet on the bob passing the Jacdac
  Magnet Sensor, one line per series in the file of the USB disk (it writes)
- `eolienne-tours` — the speed of a wind turbine or an anemometer in turns per minute, with a magnet
  and the Jacdac Magnet Sensor, every 5 s in the file of the USB disk (it writes)
- `position-temps` — record the distance of a moving object for 5 s with the distance sensor and give
  its mean speed in the middle of the way (it writes the file of the USB disk; the board alone)
- `ressort` — record the motion of a mass on a spring for 10 s with the distance sensor and give its
  period (it writes the file of the USB disk; a spring and a mass)
- `temps-reaction` — measure one's reaction time to a sound or a light, with or without a
  distraction, series of 5 trials recorded in the file of the USB disk (it writes; the board alone)
- `eolienne-levage` — measure the power of a wind turbine that lifts a mass: height from the distance
  sensor, turns from a Jacdac Magnet Sensor (it writes to the file of the USB disk)
- `niveau-sonore` — record the noise level of a place for hours, or compare several places: mean and
  loudest second of every 5 minutes, in the file of the USB disk (it writes; the board alone)
- `confort-pieces` — temperature and humidity of a room every 10 minutes for about five
  days, corrected for the heat of the board, recorded in the file of the USB disk (it writes; one
  board per room)
- `chambre-nuit` — light, estimated sound level, temperature and humidity of a bedroom every 2 minutes
  for a whole night, with a black screen and no sound recorded, in the file of the USB disk (it
  writes; Jacdac Light Sensor)
- `agitation-nuit` — count the movements of a mattress every minute for a whole night with the
  accelerometer, with a black screen, in the file of the USB disk (it writes; a second board)
- `co2-aeration` — CO2, temperature and humidity of a classroom every minute, to measure how fast an
  open window renews the air, in the file of the USB disk (it writes; SCD41 or SCD40 module on the
  Qwiic port; the `scd4x` library is not in the firmware; not tried on a real sensor yet)
- `isolation-maquette` — compare how well several insulations keep the heat of a miniature house, with
  one or two Jacdac Env Sensors, one measure every 10 s and one series per insulation, recorded in the
  file of the USB disk (it writes; the `jacdac` library is not in the firmware)
- `station-meteo` — a weather station for several days: temperature and humidity from the Jacdac Env
  Sensor, air pressure from the board, mean wind and light if a Magnet Sensor and a Light Sensor are
  plugged in, every 10 minutes in the file of the USB disk (it writes)
- `panneau-oriente` — compare a panel that follows the light with a fixed one: two Jacdac Light
  Sensors on an arm turned by the Jacdac Servo and Power modules, one line every 2 s in the file of
  the USB disk (it writes)
- `assechement-sol` — follow the drying of a soil for several days with the Jacdac Moisture Sensor
  (Climate Action Kit), and the temperature and humidity of the air, every 10 minutes in the file of
  the USB disk (it writes; the `jacdac` library is not in the firmware)
- `inverse-carre` — how the light of a lamp decreases with the distance: one point per press, light
  from the Jacdac Solar Sensor of the Climate Action Kit and distance from the board, in the file of
  the USB disk (it writes)
- `arrosage` — keep a soil moist without drowning it: the Moisture Sensor of the Climate Action Kit and
  a small pump switched by the Jacdac Relay, in short doses between two thresholds, one line a minute
  in the file of the USB disk (it writes)

`gc9a01`

- `cube-3d` — a 3D cube turning on the screen, round colour (V1c) or grey (V1a and V1b)

`imp34dt05`

- `sound-logger` — log the sound level to the file of the USB disk (it writes)
- `voice-activity-detector` — light the green LED while someone speaks

`io`

- `attendre-un-appui` — wait for a press and print the name of the button
- `appuis-boucle-lente` — count the presses of A and UP between two slow reads
- `callbacks-dpad` — count the presses of UP with an expander callback and with `Buttons`
- `sept-couleurs` — the seven colours of the RGB LED, with the pins
- `au-clair-de-la-lune` — a tune on the buzzer
- `sortie-numerique` — blink an external LED on P0
- `entree-numerique` — read a contact on P1
- `entree-analogique` — read a voltage on P2
- `pwm` — fade an external LED on P10 with a PWM signal
- `compteur-de-tapes` — count the taps of the seven buttons for 20 s, live on the screen
- `leds-boutons` — A, B and MENU toggle the red, green and blue LEDs
- `led` — blink the blue LED
- `pads` — read the pad P24 with a pull-up
- `clignoter-led` — blink the RGB LED in three colours (Vittascience blocks)
- `lire-boutons` — each button lights a colour of the LED while it is pressed (Vittascience blocks)
- `jouer-son` — play a 440 Hz note while A is pressed (Vittascience blocks)

`ism330dl`

- `falling-blocks` — a falling-block game played by tilting and shaking the board
- `maze-game` — roll a ball through a random maze by tilting the board, with a score
- `spirit-level` — a bubble level on the screen, with a zero set at the start

`lis2mdl`

- `compass-display` — a flat compass with a 2D calibration, on the console and the screen
- `field-logger` — the magnetic field logged for 60 s in the file of the USB disk (it writes)
- `metal-detector` — a beep that rises with the disturbance of the magnetic field

`lumiere`

- `couleur` — the light and the red, green and blue components (V1a and V1b only)
- `gestes` — the gesture that the sensor sees above the board, on the screen

`mcp23009e`

- `combination-lock` — a combination lock opened by a D-PAD sequence
- `dpad-piano` — the D-PAD buttons play notes on the buzzer
- `i2c-scan` — scan the internal and external I2C buses, after a reset of the expander
- `menu-navigation` — a three-line menu on the screen, moved with the D-PAD
- `morse-code` — type text in Morse code with the D-PAD, on the screen
- `music-player` — a D-PAD button plays a video-game tune
- `reaction-timer` — a reflex game timed by the interrupt of the expander
- `simon` — a memory game on the D-PAD

`microphone`

- `claquements` — count the claps
- `frequence` — the dominant frequency of a sound
- `echantillons` — read the raw samples of the microphone
- `niveau` — the sound level in dB, on the screen and in the console

`mouvement`

- `imu` — the acceleration and the rotation speed, with a shake detector
- `chute` — a note on the buzzer when the board falls (free fall)

`ssd1327`

- `blink-animation` — a blinking eye drawn from four bitmaps

`steami-board`

- `weather-station` — temperature, humidity, pressure and compass on four screen pages

`steami-screen`

- `station-env` — temperature, humidity and pressure with a comfort verdict

`stockage`

- `fichier-disque-usb` — write 31 lines in the file of the USB disk (it writes: renames and appends)
- `lire-configuration` — read the name and the revision code of the configuration zone
- `modifier-configuration-v1a`, `modifier-configuration-v1b`, `modifier-configuration-v1c` —
  rewrite the configuration zone (revision code and name), one program per release (it writes)
- `echec-enregistrement` — save the configuration and handle the failure (it writes)
- `calibration-appliquee` — the calibrations of the configuration zone applied by `steami`
- `usb` — the temperature in the file of the USB disk (it writes: renames and erases the file)

`vl53l1x`

- `parking-sensor` — beep faster as an object gets closer
- `proximity-alert` — sound the buzzer below 200 mm, higher as the object gets closer
- `radar-screen` — a ring gauge of the proximity on the screen

`wsen-hids`

- `data-logger` — the humidity and the temperature every 5 s, appended to the file of the USB
  disk (V1a and V1b only; it writes)
- `humidity-alert` — the buzzer beeps twice when the humidity goes above 70 %RH (V1a and V1b only)

`wsen-pads`

- `weather-station` — the pressure and the temperature every 5 s, appended to the file of the USB
  disk (V1a and V1b only; it writes)

## Checks

The CI runs these checks on every pull request:

- `lint`: `ruff check`, `ruff format --check`, `mpy-cross` on every `.py` outside `scripts/`
  (the file must compile for the firmware), `scripts/check-layout.py` (the layout and the
  identifiers of the examples), `scripts/check-classement.py` (every example has a place in
  `classement.json`), `scripts/check-imports.py` (every import resolves on the board), `scripts/sync-modules.py --check` (the copies of the shared modules).
- `tests`: `pytest` (the tests of the scripts).
- `blocs`: which examples convert to Vittascience blocks (`scripts/check-vittascience.py`).
- `ci-ok`: green when the three jobs above are.
- `check-commit-messages`: the name of the branch and the messages of the commits.
- `pr-title`: the title follows Conventional Commits (`scripts/check-pr-title.sh`), with a scope of
  `commitlint.config.js`.

To run them locally (the tool versions are pinned in `pyproject.toml`):

```bash
python -m pip install --group dev
ruff check . && ruff format --check .
find . -name '*.py' -not -path './scripts/*' -not -path './node_modules/*' -not -path './.*' -print0 \
  | xargs -0 -n1 mpy-cross -march=armv7m -o /dev/null
python scripts/check-layout.py
python scripts/check-classement.py
python scripts/check-imports.py
python scripts/sync-modules.py --check
python -m pytest -q
```

## Contributing

- Open an issue, then a branch, then a pull request that references the issue.
- Branch names are `<type>/<kebab-case>`, with a type among `feat`, `fix`, `docs`, `tooling`,
  `ci`, `test`, `style`, `chore` and `refactor`; never push to `main`.
- Commits follow [Conventional Commits](https://www.conventionalcommits.org/), checked by
  commitlint (`commitlint.config.js` lists the scopes): `type(scope): Description.`, with an
  uppercase first letter, a final period and a header of at most 78 characters. The pull request
  is squash-merged, so its title is the commit message and follows the same format.
- A new folder of `examples/` is also a new scope: add it to `commitlint.config.js`.
- [husky](https://typicode.github.io/husky/) runs the checks of the branch name and of the
  commit message on your machine: run `npm ci` once after cloning.

## Releases

Each merge to `main` is released by [semantic-release](https://semantic-release.gitbook.io/)
from the [Conventional Commits](https://www.conventionalcommits.org/) messages (`feat` gives a
minor version, `fix`, `perf` and `refactor` a patch; `docs`, `ci`, `chore`, `style`, `test` and
`build` give no release, except `chore(blocs)`, which gives a patch). The first release is `v1.0.0`; the tags are `vX.Y.Z`. The pull
requests are squash-merged, so their title is the commit message that semantic-release reads:
never write `!` or `BREAKING CHANGE`, which would give an unexpected major version.

The release `vX.Y.Z` carries the asset `steami-micropython-exemples-vX.Y.Z.zip`: every file of
every `examples/<page>/<example>/` folder, at its path in the repository, and `SHA256SUMS`.
Releases are immutable, so the asset cannot be added once the release is published: the release
is first created as a draft, the archive is built and compared with the tree of the tag, attached,
downloaded back and compared again, and only then is the release published
(`.github/workflows/release.yml` and `examples-archive.yml`). Nothing is pushed to `main`, and no
other repository is triggered. To build and check the archive locally:

```bash
python scripts/build-examples-archive.py build --tag v1.0.0 --out /tmp/examples.zip
python scripts/build-examples-archive.py verify --zip /tmp/examples.zip
```

## Funding

The development of this project was funded as part of the I-NOVMICRO #2 project.

> Opération soutenue par l'État dans le cadre de l'AMI Compétences et Métiers d'Avenir du Programme France 2030, opéré par la Caisse des Dépôts, avec le soutien de la Région Sud.

_Operation supported by the French State under the AMI Compétences et Métiers d'Avenir (Skills and Jobs of the Future) call of the France 2030 programme, operated by the Caisse des Dépôts, with the support of the Région Sud._

<p>
  <img src="https://raw.githubusercontent.com/steamicc/assets/main/financeurs/france-2030.png" alt="France 2030" height="80">
  <img src="https://raw.githubusercontent.com/steamicc/assets/main/financeurs/banque-des-territoires-caisse-des-depots.png" alt="Banque des Territoires – Caisse des Dépôts" height="80">
  <img src="https://raw.githubusercontent.com/steamicc/assets/main/financeurs/region-sud.png" alt="Région Sud" height="80">
  <img src="https://raw.githubusercontent.com/steamicc/assets/main/financeurs/campus-excellence-industrie-du-futur.png" alt="Campus d'excellence Industrie du Futur Sud" height="80">
</p>

---

## License

The samples are licensed under the [GNU General Public License v3.0 or later](LICENSE) (`GPL-3.0-or-later`), like [micropython-steami-lib](https://github.com/steamicc/micropython-steami-lib).

`examples/activites/robot-ks4034f-*/` are a MicroPython driver for the Keyestudio KS4034F robot car, inspired by the Keyestudio MakeCode library, which is cited as a reference (it is not a port of it). It is GPL-3.0-or-later like the rest of the samples.
