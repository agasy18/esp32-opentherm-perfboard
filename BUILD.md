# OpenTherm adapter on perfboard: build guide

Hand-built version of Ihor Melnyk's OpenTherm master adapter
(<http://ihormelnyk.com/opentherm_adapter>), plus a DS18B20 temperature sensor.
The ESP32 DevKit (30 pins) plugs on top. The pins match the ESPHome firmware as it is:
**GPIO22 = send, GPIO21 = receive, GPIO18 = DS18B20**, status LED on GPIO2 (on the ESP32 board itself).

Files:
- `layout/top.png`: where every part goes (component side)
- `layout/bottom.png`: the solder side, **mirrored** (what you see after flipping the board left to right)
- `docs/circuit.png`: easy-to-read circuit diagram
- `docs/schematic.pdf`: the same circuit in KiCad (electrical check clean)

**Holes are named like a chessboard: a letter for the column (A–X, left to right as seen from the top) and a number for the row (1–15, top to bottom).**
Cut your 7 × 9 cm board down to **15 rows** (about 4 × 9 cm). Score a line along a row of holes with a craft knife and snap it.
On the bottom view the letters run backwards because the board is flipped.

![all parts](layout/parts.png)

![bottom view, mirrored](layout/bottom.png)

## 1. The one rule: two separate halves

The **boiler side** (rows 1–8) and the **ESP32 side** (rows 11–15) must never touch.
Only the two optocouplers U1/U2 bridge the pink gap (rows 9–10), and nothing else may sit or be soldered in those two rows.
The boiler's minus (`VB-`) and the ESP32's `GND` are **never** connected.

## 2. Parts

You already have everything except the items marked **buy**.

| Qty | Part | Used as | Notes |
|---|---|---|---|
| 1 | Perfboard 7 × 9 cm, 24 × 15 holes | | |
| 2 | Female header 1×15 | J2, J3 | |
| 2 | PC817 (no sockets — soldered flat) | U1, U2 | fits under ESP32 |
| 1 | 2N3906 PNP (TO-92) | Q1 | flat face toward you, legs down: E B C |
| 4 | 1N4148 | D1–D4 | |
| 1 | Zener 4.7 V | D5 | |
| 1 | Zener 15 V | D6 | |
| 1 | Zener 4.3 V | D7 | |
| 2 | 330 Ω | R1, R4 | orange-orange-brown |
| 1 | 220 Ω | R2 | red-red-brown |
| 1 | 100 Ω | R3 | brown-black-brown |
| 1 | 1.5 kΩ | R5 | brown-green-red |
| 1 | 1 kΩ | R6 | brown-black-red |
| 1 | 2.2 kΩ | R7 | red-red-red |
| 1 | 2.4 kΩ | R8 | red-yellow-red; DS18B20 pull-up |
| 1 | Green LED | LED1 | blinks when the ESP32 sends |
| 1 | Yellow LED | LED2 | blinks when the boiler answers |
| 1 | DS18B20 (TO-92), from the old shield | U3 | flat face toward you, legs down: GND DQ VDD |
| 1 | Screw terminal 2-pin 5.08 mm | J1 | boiler wires |
| — | Bare tinned wire ~0.5 mm (or cut component legs) | | bottom wiring |
| — | Insulated wire, about 30 cm | | 4 links on the bottom |

No fuse and no surge protector on this build: the boiler wires go straight from J1 to the D1–D4 bridge.

## 3. Where every part goes

Pin numbers follow the schematic. Check each part's direction **before** soldering.

| Part | Value | Holes | Direction |
|---|---|---|---|
| **R1** | 330 | O3 K3 | either way |
| **R2** | 220 | H6 D6 | either way |
| **R3** | 100 | C7 C3 | either way |
| **R4** | 330 | Q13 U13 | either way |
| **R5** | 1.5k | B12 F12 | either way |
| **R6** | 1k | R15 V15 | either way |
| **R7** | 2.2k | O13 K13 | either way |
| **R8** | 2.4k | E14 A14 | either way |
| **D1** | 1N4148 | S5 W5 | black band (cathode) at **S5** |
| **D2** | 1N4148 | Q4 U4 | black band (cathode) at **Q4** |
| **D3** | 1N4148 | W6 T6 | black band (cathode) at **W6** |
| **D4** | 1N4148 | V3 S3 | black band (cathode) at **V3** |
| **D5** | 4.7V | J5 F5 | black band (cathode) at **J5** |
| **D6** | 15V | H3 E3 | black band (cathode) at **H3** |
| **D7** | 4.3V | V7 R7 | black band (cathode) at **V7** |
| **U1** | PC817 (send) | U8 V8 U11 V11 | dot (pin 1) at **U11** |
| **U2** | PC817 (receive) | B8 C8 B11 C11 | dot (pin 1) at **C8** |
| **Q1** | 2N3906 | L5 M5 N5 | E→N5, B→M5, C→L5; **flat face points up** (towards J3 / row 1); laid flat so it fits under the ESP32 |
| **U3** | DS18B20 | D13 E13 F13 | GND→F13, DQ→E13, VDD→D13; **flat face points up** (towards the board centre); outside the ESP32 outline |
| **LED1** | green TX | W14 V14 | long leg (A) in **V14**, short leg / flat edge in W14 |
| **LED2** | yellow RX | I13 J13 | long leg (A) in **J13**, short leg / flat edge in I13 |
| **TP1** | VB+ | Q5 | small loop of wire for the meter probe |
| **TP2** | VB- | A5 | small loop of wire for the meter probe |
| **J1** | OT (boiler) | X4 X6 | wire openings face the right board edge |
| **J2** | 1×15 female | row 11, E11…S11 | ESP32 pins 3V3 (E11), GND (F11), D18 (M11), D21 (O11), D22 (R11) are wired; the rest only hold the board |
| **J3** | 1×15 female | row 1, E1…S1 | mechanical only: holds the other side of the ESP32 |

## 4. Bottom wiring (solder side)

Every grey bar on the bottom view is one bare wire. Lay it flat on the pads and
solder it to **every** pad it crosses. Use the cut-off legs of the resistors and
diodes where they reach. The first runs go under where the ESP32 will sit; that's
fine, they are on the bottom of the board.

| # | Net | Run (hole → hole) |
|---|---|---|
| 1 | 3V3 | E11 → C11 |
| 2 | 3V3 | D11 → D13 |
| 3 | 3V3 | D13 → C13 → C14 → A14 |
| 4 | GND | F11 → F12 |
| 5 | GND | F12 → F13 |
| 6 | GND | F13 → I13 |
| 7 | GND | V11 → W11 → W14 |
| 8 | GPIO18 | M11 → M15 → E15 → E14 |
| 9 | GPIO18 | E14 → E13 |
| 10 | GPIO21 | O11 → O13 |
| 11 | GPIO21 | B11 → B12 |
| 12 | GPIO22 | R11 → R15 |
| 13 | GPIO22 | R13 → Q13 |
| 14 | LED1_A | V14 → V15 |
| 15 | LED2_A | J13 → K13 |
| 16 | NODE_B | H3 → K3 |
| 17 | NODE_B | K3 → M3 → M5 |
| 18 | NODE_C | J5 → L5 |
| 19 | NODE_C | J5 → J6 → H6 |
| 20 | NODE_D | C8 → C7 |
| 21 | NODE_D | C7 → C6 → D6 |
| 22 | NODE_U1E | V8 → V7 |
| 23 | OT1 | W5 → W6 |
| 24 | OT1 | W6 → X6 |
| 25 | OT2 | U4 → U3 → V3 |
| 26 | OT2 | V3 → X3 → X4 |
| 27 | U1_A | U11 → U13 |
| 28 | VB+ | S5 → Q5 |
| 29 | VB+ | Q5 → Q4 |
| 30 | VB+ | Q5 → N5 |
| 31 | VB+ | O5 → O3 |
| 32 | VB- | B8 → A8 → A5 |
| 33 | VB- | A5 → A3 → C3 |
| 34 | VB- | C3 → E3 |
| 35 | VB- | E3 → E5 → F5 |
| 36 | VB- | F5 → F8 → R8 → R7 |
| 37 | VB- | R7 → T7 → T6 |
| insulated | GND | **insulated wire on the bottom**, H13 → W13, laid across the bare wires, soldered at both ends |
| insulated | GPIO21 | **insulated wire on the bottom**, O12 → B12, laid across the bare wires, soldered at both ends |
| insulated | NODE_B | **insulated wire on the bottom**, U8 → M4, laid across the bare wires, soldered at both ends |
| insulated | VB- | **insulated wire on the bottom**, S7 → S3, laid across the bare wires, soldered at both ends |

## 5. Soldering order

Do one step, check it, then go on. Low parts first, tall parts last.

1. **Resistors R1–R8.** Bend the legs to the hole spacing, push them in, bend the legs out a little underneath so they stay put, solder, and keep the cut-off legs for wiring.
2. **Diodes D1–D4 and zeners D5–D7.** Band = cathode. Check every band against the table **before** soldering.
3. **Q1** (laid flat so it fits under the ESP32) and the two test loops **VB+ / VB-**.
4. **Bottom wires** (table in section 4). Longest runs first, then the short links. The runs under the ESP32 must be flat — if a solder blob sticks up, press it down with the iron.
5. **Optocouplers U1/U2** (soldered directly, no sockets — there's not enough room under the ESP32). Dot = pin 1. The body fits in the gap.
6. **The two female headers.** Push both onto the ESP32's pins and set the ESP32 with its headers on the board: J2 in row 11, J3 in row 1. Solder the two end pins of each header, pull the ESP32 off, then solder the rest.
7. **DS18B20 (U3)** (flat face up, away from the ESP32), then the **LEDs** (long leg = A), then screw terminal **J1** at the right edge.
8. **4 insulated wires on the bottom, last**: GND: H13→W13, GPIO21: O12→B12, NODE_B: U8→M4, VB-: S7→S3. Lay each one across the bare wires and solder only its two ends; keep the iron away from the insulation.
9. Look at the whole bottom with a light behind it for solder bridges. Section 7 lists the tight spots.

## 6. Meter checklist: should beep

Meter on continuity (beep). **ESP32 not plugged in, boiler not connected.** Put one probe on the first hole and touch each of the others.

- [ ] **NODE_B** (boiler side): H3 (D6.1) · K3 (R1.2) · M5 (Q1.2) · U8 (U1.4)
- [ ] **NODE_C** (boiler side): H6 (R2.1) · J5 (D5.1) · L5 (Q1.3)
- [ ] **NODE_D** (boiler side): C7 (R3.1) · C8 (U2.1) · D6 (R2.2)
- [ ] **NODE_U1E** (boiler side): V7 (D7.1) · V8 (U1.3)
- [ ] **OT1** (boiler side): W5 (D1.2) · W6 (D3.1) · X6 (J1.1)
- [ ] **OT2** (boiler side): U4 (D2.2) · V3 (D4.1) · X4 (J1.2)
- [ ] **VB+** (boiler side): N5 (Q1.1) · O3 (R1.1) · Q4 (D2.1) · Q5 (TP1.1) · S5 (D1.1)
- [ ] **VB-** (boiler side): A5 (TP2.1) · B8 (U2.2) · C3 (R3.2) · E3 (D6.2) · F5 (D5.2) · R7 (D7.2) · S3 (D4.2) · T6 (D3.2)
- [ ] **3V3** (ESP32 side): A14 (R8.2) · C11 (U2.4) · D13 (U3.3) · E11 (J2.15)
- [ ] **GND** (ESP32 side): F11 (J2.14) · F12 (R5.2) · F13 (U3.1) · I13 (LED2.1) · V11 (U1.2) · W14 (LED1.1)
- [ ] **GPIO18** (ESP32 side): E13 (U3.2) · E14 (R8.1) · M11 (J2.7)
- [ ] **GPIO21** (ESP32 side): B11 (U2.3) · B12 (R5.1) · O11 (J2.5) · O13 (R7.1)
- [ ] **GPIO22** (ESP32 side): Q13 (R4.1) · R11 (J2.2) · R15 (R6.1)
- [ ] **LED1_A** (ESP32 side): V14 (LED1.2) · V15 (R6.2)
- [ ] **LED2_A** (ESP32 side): J13 (LED2.2) · K13 (R7.2)
- [ ] **U1_A** (ESP32 side): U11 (U1.1) · U13 (R4.2)

## 7. Meter checklist: must NOT beep

These pairs must be **silent**. A beep means a solder bridge or a wrong wire.

- [ ] **VB- (TP2, A5) ↔ ESP32 GND (F11)**: the isolation. Most important.
- [ ] **VB+ (TP1, Q5) ↔ VB- (TP2, A5)**
- [ ] **3V3 (E11) ↔ GND (F11)**
- [ ] **OT1 (X6) ↔ OT2 (X4)**
- [ ] **NODE_B (U8) ↔ NODE_U1E (V8)**: a bridge here holds the boiler line low
- [ ] **GPIO21 (O11) ↔ GPIO22 (R11)**, **GPIO18 (M11) ↔ GND (F11)**
- [ ] Any boiler-side hole (rows 1–8) ↔ any ESP32-side hole (rows 11–15)

Spots where pads of **different** nets sit right next to each other (only a part's own neighbouring legs). Look at each one closely:

| Hole | next to | Nets |
|---|---|---|
| B8 | C8 | VB- / NODE_D |
| B11 | C11 | GPIO21 / 3V3 |
| D13 | E13 | 3V3 / GPIO18 |
| E11 | F11 | 3V3 / GND |
| E13 | F13 | GPIO18 / GND |
| F11 | G11 | GND / (unused J2.13) |
| I13 | J13 | GND / LED2_A |
| L5 | M5 | NODE_C / NODE_B |
| L11 | M11 | (unused J2.8) / GPIO18 |
| M5 | N5 | NODE_B / VB+ |
| M11 | N11 | GPIO18 / (unused J2.6) |
| N11 | O11 | (unused J2.6) / GPIO21 |
| O11 | P11 | GPIO21 / (unused J2.4) |
| Q11 | R11 | (unused J2.3) / GPIO22 |
| R11 | S11 | GPIO22 / (unused J2.1) |
| U8 | V8 | NODE_B / NODE_U1E |
| U11 | V11 | U1_A / GND |
| V14 | W14 | LED1_A / GND |

## 8. Tests once built

Take them one at a time and don't skip ahead.

0. **Before connecting anything:** the "must NOT beep" checks in section 7, above all VB- ↔ GND and VB+ ↔ VB-.
1. **Boiler connected, ESP32 unplugged.** Meter on DC volts, black probe on **VB-** (A5 loop), red on **VB+** (Q5 loop): expect **about 15–17 V**.
   - About **0 V**: no power from the boiler. Check J1 and the bridge diode directions.
   - About **3–5 V steady**: the line is held low (Q1 the wrong way round, U1 stuck on, or a bridge between V8 and U8).
2. **ESP32 plugged in and running.** Still about 15–17 V, now flickering. Both LEDs blink about once a second (green = ESP32 sends, yellow = boiler answers). Then go back to the Home Assistant session: boiler readings should fill in, the **E83** error should clear, and the DS18B20 temperature should show a sensible room value.
   - Green blinks, yellow never does: the boiler isn't answering. Check U2's direction, R2/R3, D5.
   - Neither blinks: check that the ESP32 sits the right way round (USB to the left) and that ESPHome is running.
   - Temperature missing or −127 °C: check the DS18B20 direction and R8.

## What each part does

- **D1–D4**: bridge, so the two boiler wires can go either way round.
- **D6 (15 V) + R1 + Q1**: hold the line at its idle level of about 15–17 V.
- **U1 + D7 (4.3 V)**: when the ESP32 sends a bit (GPIO22 high, green LED on), U1 pulls Q1's base down and the line drops to about 5–7 V. That's how the boiler hears us.
- **R2/R3 + U2**: the boiler answers by drawing more current. That current lights U2's LED, U2 pulls GPIO21 high against R5, and the yellow LED shows it. **D5 (4.7 V)** protects this branch.
- **U3 + R8**: DS18B20 temperature sensor on GPIO18; R8 is the pull-up its data line needs.
