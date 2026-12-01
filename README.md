# ESP32 OpenTherm adapter on perfboard

A hand-solderable OpenTherm **master** adapter for an ESP32 DevKit, built on a plain
perfboard with through-hole parts only. With [ESPHome](https://esphome.io/components/opentherm/)
and Home Assistant, it controls a gas boiler, reads its temperatures and adds a room
temperature sensor (DS18B20).

The circuit is [Ihor Melnyk's OpenTherm Adapter](http://ihormelnyk.com/opentherm_adapter),
redrawn for a 24 × 15 hole perfboard. The ESP32 plugs on top through two female headers.
It has been built and tested on a **Baxi Duo-Tec Compact E 20**.

<p align="center">
  <img src="photos/board-with-esp32.jpg" width="640" alt="Finished adapter with the ESP32 DevKit plugged in">
</p>

| Top (parts) | Bottom (wiring) |
|---|---|
| <img src="photos/board-top.jpg" width="380" alt="Top of the board without the ESP32"> | <img src="photos/board-bottom.jpg" width="380" alt="Solder side of the board"> |

**Full build guide (PDF):** [`docs/OpenTherm-adapter.pdf`](docs/OpenTherm-adapter.pdf).
This one PDF (14 pages) has everything: circuit, placement, bottom wiring drawing and wire list, parts list,
soldering order, meter checklists, tests, ESPHome setup, troubleshooting and photos.

## Why build this

- **Easy to repair.** Every part is through-hole and common. Ready-made shields use tiny SMD
  transistors that die from one wiring mistake.
- **Isolated.** The boiler side and the ESP32 side are joined only by two PC817 optocouplers.
  The boiler's minus and the ESP32 ground never touch.
- **Two LEDs** show traffic: green blinks when the ESP32 sends, yellow when the boiler answers.
- **No firmware tricks.** It works with ESPHome's built-in `opentherm` component.

## Pins

| ESP32 | Use |
|---|---|
| GPIO22 | send to the boiler (ESPHome `out_pin`) |
| GPIO21 | receive from the boiler (ESPHome `in_pin`) |
| GPIO18 | DS18B20 room sensor (2.4 kΩ pull-up on the board) |
| GPIO2 | status LED on the DevKit |
| 3V3, GND | power for the ESP32 side |

The boiler side is powered by the boiler itself through the two OpenTherm wires.
The ESP32 needs its own 5 V USB supply.

## Circuit

![circuit diagram](docs/circuit.png)

- **D1–D4:** a bridge, so the two boiler wires can go either way round.
- **Q1 (2N3906), R1, D6 (15 V):** hold the line at its idle level (about 15–17 V).
- **U1:** the ESP32 pulls the line down through it to send bits.
- **R2/R3, D5, U2:** the boiler answers by changing the current, and U2 passes that to GPIO21.
- **D7 (4.3 V):** sets the low level while sending.

KiCad schematic: [`kicad/`](kicad/) ([PDF](kicad/schematic.pdf), ERC clean).

## Parts

| Qty | Part | Ref |
|---|---|---|
| 1 | Perfboard, cut to 24 × 15 holes (from a 7 × 9 cm board) | |
| 1 | ESP32 DevKit, 30 pins (ESP-WROOM-32) | |
| 2 | Female header 1×15 | J2, J3 |
| 2 | PC817 optocoupler | U1, U2 |
| 1 | 2N3906 PNP transistor | Q1 |
| 4 | 1N4148 diode | D1–D4 |
| 1 each | Zener 4.7 V / 15 V / 4.3 V | D5 / D6 / D7 |
| 2 | 330 Ω | R1, R4 |
| 1 each | 220 Ω, 100 Ω, 1.5 kΩ, 1 kΩ, 2.2 kΩ, 2.4 kΩ | R2, R3, R5, R6, R7, R8 |
| 1 each | Green LED, yellow LED | LED1, LED2 |
| 1 | DS18B20 (TO-92) | U3 |
| 1 | 2-pin screw terminal or 2-pin plug | J1 |
| | Bare tinned wire, some insulated wire | |

## Build it

1. Print [`docs/OpenTherm-adapter.pdf`](docs/OpenTherm-adapter.pdf). The same steps are also in [`BUILD.md`](BUILD.md).
2. Holes are named like chess squares: letter = column (A–X), number = row (1–15), seen from the top.
3. Rows 1–8 are the boiler side and rows 11–15 the ESP32 side. **Nothing except U1 and U2 goes in rows 9–10.**
4. Fit the low parts first, then the bare wires on the bottom, then the 4 insulated wires.

| Placement | Bottom, mirrored (what you solder) |
|---|---|
| ![placement](layout/placement.png) | ![bottom](layout/bottom.png) |

### Check before powering

Set the meter to beep, with the ESP32 out and the boiler not connected. All of these must stay **silent**:

- VB- (A5) ↔ ESP32 GND: this is the isolation, the most important check
- VB+ ↔ VB-
- 3V3 ↔ GND
- the two boiler wires
- GPIO21 ↔ GPIO22

**First power:** connect the boiler with the ESP32 still out. Between VB+ (Q5) and VB- (A5) you
should read about 15–17 V. Then plug in the ESP32: both LEDs should blink about once a second.

## ESPHome

A full example is in [`esphome/boiler-ot.yaml`](esphome/boiler-ot.yaml):

```yaml
opentherm:
  in_pin: GPIO21
  out_pin: GPIO22
  sync_mode: true   # keeps the DS18B20 from disturbing OpenTherm timing

one_wire:
  - platform: gpio
    pin: GPIO18
```

It creates:
- switches: **Heating** and **Hot water**;
- numbers: heating water setpoint and hot water setpoint;
- sensors: boiler, return and hot water temperatures, flame modulation, water pressure, room temperature;
- binary sensors: flame, heating active, hot water active, fault.

Copy [`esphome/secrets.yaml.example`](esphome/secrets.yaml.example) to `secrets.yaml` and fill in your own Wi-Fi and keys.
Which values a boiler reports differs by model. Values it doesn't support simply don't appear.

## Troubleshooting

- **The ESP32 doesn't start after a power cut** (only the red LED is on), but it starts when you
  press EN or open the serial monitor: the USB power supply is too weak or rises too slowly.
  Use a good 5 V / 1 A or better charger with a short cable. A 10 µF capacitor between EN and GND
  on the DevKit also helps.
- **No answer from the boiler (yellow LED never blinks):** check the line voltage (15–17 V idle),
  the direction of U2, the zeners, and R2/R3.
- **Random invalid-response errors:** keep `sync_mode: true`.
- **The boiler ignores commands:** make sure no other thermostat is on the OpenTherm wires.
  Only one OpenTherm master can be on the line.

## Regenerating the drawings

The layout, drawings, KiCad schematic and PDF are generated from Python data in [`scripts/`](scripts/):

```bash
cd scripts
python3 render_layout.py   # layout/*.svg, *.png
python3 draw_circuit.py    # docs/circuit.svg, .png
python3 gen_build.py       # BUILD.md (build steps, wiring list, checklists)
python3 gen_pdf.py         # docs/OpenTherm-adapter.pdf, the one complete guide (uses headless Google Chrome)
```

`layout.py` holds where every part and wire goes, and `netlist.py` holds the circuit.
`check_layout.py` and `check_netlist.py` check the two against each other.

## Safety

The OpenTherm line is low voltage, but you are connecting to a gas boiler. Turn the boiler off
before wiring and follow its manual. You use this at your own risk.

## Credits and license

- Circuit: [Ihor Melnyk, OpenTherm Adapter](http://ihormelnyk.com/opentherm_adapter).
- Firmware: [ESPHome OpenTherm component](https://esphome.io/components/opentherm/).
- This repository (layout, drawings, scripts, docs, config) is released under the [MIT License](LICENSE).
