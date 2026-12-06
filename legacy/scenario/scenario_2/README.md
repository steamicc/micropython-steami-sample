# 🛰️ STeaMi - BLE Distance Relay (2 Relay Scenario)

This MicroPython project extends the previous **1-relay BLE distance network** into a **2-relay topology**.  
It demonstrates how BLE advertising and scanning can be chained to form a simple **multi-hop mesh**, allowing data to propagate even when the sensor and actuator are not directly reachable.


---

## 📦 Features

* **2 relays** creating a bridge between sensor and actuator
* **Multi-hop BLE advertising** — data flows across multiple nodes
* **Three-level LED activation** (distance below 300 mm, 300 to 600 mm, beyond 600 mm)
* **Real-time display** of device names and distances
* Fully asynchronous architecture using `uasyncio`

---

## 🧠 System Architecture

1. `Sensor Node` → (advertising distance)
1. `Relay Node 1` → (advertising command)
1. `Relay Node 2` → (advertising command)
1. `Actuator Node` → (red, green or blue LED)

---

## 🔁 How It Works

1. **Sensor Node (STeaMi-S)**
   * Continuously measures distance via `DISTANCE.read()`.
   * Advertises the measured value via BLE manufacturer data (`struct.pack("h", distance)`).

2. **First Relay (STeaMi-R1)**
   * Scans for `STeaMi-S` advertisements.
   * On reception, classifies the distance in three levels:
     * `0 <= distance < 300 mm` → command `0` (red LED)
     * `300 <= distance < 600 mm` → command `1` (green LED)
     * 600 mm or more, or `-1` when no target is seen → command `2` (blue LED)
   * Forwards this command to the second relay using BLE advertising.

3. **Second Relay (STeaMi-R2)**
   * Scans for `STeaMi-R1` advertisements.
   * Extracts and retransmits the control signal to the actuator node.

4. **Actuator Node (STeaMi-A)**
   * Scans for relay commands (`0`, `1` or `2`, one byte).
   * Lights **LED_RED** for `0` (within 300 mm), **LED_GREEN** for `1` (300 to 600 mm) and
     **LED_BLUE** for `2` (beyond 600 mm or no target) for a short moment.
   * Displays received relay data for debugging or visualization.

---

## 🛠️ Requirements

* 4 MicroPython boards with BLE support:
  * 1 Sensor node (STeaMi-S)
  * 2 Relay nodes (STeaMi-R1, STeaMi-R2)
  * 1 Actuator node (STeaMi-A)
* OLED display on each board (optional but recommended)
* Distance sensor on the Sensor node
* Proper `pins.py` definitions for each board
* `aioble` and `uasyncio` libraries

---

## ⚙️ BLE Flow Summary

| Node | Receives From | Advertises To | Data Type |
|------|----------------|---------------|------------|
| `STeaMi-S` | — | `STeaMi-R1` | distance (2 bytes) |
| `STeaMi-R1` | `STeaMi-S` | `STeaMi-R2` | processed command (1 byte) |
| `STeaMi-R2` | `STeaMi-R1` | `STeaMi-A` | forwarded command (1 byte) |
| `STeaMi-A` | `STeaMi-R2` | — | executes LED control |

---

## 📋 Example Serial Output

Device name: STeaMi-R1
BLE Task: Scanning...
Received from STeaMi-S: 145 mm
STeaMi-R1 advertising distance: 145 mm
BLE Task: Advertising...
Advertisement done.

Device name: STeaMi-R2
Received presence from STeaMi-R1: 0
STeaMi-R2 advertising presence: 0

--- 

## 💡 Notes

* This setup illustrates a **BLE mesh-like topology** built purely from advertisements — no BLE connections required.
* Relays can be chained indefinitely to extend range, at the cost of propagation delay.
* All timing (`SCAN_DURATION`, `ADV_TIMEOUT`) can be tuned to balance responsiveness and energy consumption.

---

## 🧭 Tips

* For debugging, use unique device names (`STeaMi-S`, `STeaMi-R1`, `STeaMi-R2`, `STeaMi-A`).
* Use the display task to visualize nearby devices and data.
* Test in sequence: start the sensor → relay 1 → relay 2 → actuator.