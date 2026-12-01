"""Single source of truth for the circuit (Ihor Melnyk's OpenTherm adapter, master side).

Each part: ref -> (lib, symbol, value, {pin_number: net}).
Pin numbers follow the KiCad symbols:
  diodes/zeners/LEDs: 1 = K (cathode, band), 2 = A (anode)
  Q1 (Transistor_BJT:Q_PNP_EBC symbol, E-B-C like the 2N3906): 1 = E, 2 = B, 3 = C
  PC817: 1 = LED anode, 2 = LED cathode, 3 = emitter, 4 = collector
  J2 = ESP32 right pin row (D23 at pin 1, antenna end ... 3V3 at pin 15)
  J3 = ESP32 left pin row (EN at pin 1 ... VIN at pin 15), mechanical only
"""

ESP_RIGHT = ["D23", "D22", "TX0", "RX0", "D21", "D19", "D18", "D5",
             "TX2", "RX2", "D4", "D2", "D15", "GND", "3V3"]
ESP_LEFT = ["EN", "VP", "VN", "D34", "D35", "D32", "D33", "D25",
            "D26", "D27", "D14", "D12", "D13", "GND", "VIN"]

R, D, Z, L = ("Device", "R"), ("Device", "D"), ("Device", "D_Zener"), ("Device", "LED")

PARTS = {
    # ---- boiler side (isolated) ----
    "J1":   (("Connector", "Screw_Terminal_01x02"), "OT (boiler)", {"1": "OT1", "2": "OT2"}),
    "D1":   (D, "1N4148", {"2": "OT1", "1": "VB+"}),
    "D2":   (D, "1N4148", {"2": "OT2", "1": "VB+"}),
    "D3":   (D, "1N4148", {"2": "VB-", "1": "OT1"}),
    "D4":   (D, "1N4148", {"2": "VB-", "1": "OT2"}),
    "Q1":   (("Transistor_BJT", "Q_PNP_EBC"), "2N3906", {"1": "VB+", "2": "NODE_B", "3": "NODE_C"}),
    "R1":   (R, "330", {"1": "VB+", "2": "NODE_B"}),
    "D6":   (Z, "15V", {"1": "NODE_B", "2": "VB-"}),
    "D7":   (Z, "4.3V", {"1": "NODE_U1E", "2": "VB-"}),
    "D5":   (Z, "4.7V", {"1": "NODE_C", "2": "VB-"}),
    "R2":   (R, "220", {"1": "NODE_C", "2": "NODE_D"}),
    "R3":   (R, "100", {"1": "NODE_D", "2": "VB-"}),
    "TP1":  (("Connector", "TestPoint"), "VB+", {"1": "VB+"}),
    "TP2":  (("Connector", "TestPoint"), "VB-", {"1": "VB-"}),
    # ---- optocouplers (straddle the gap) ----
    "U1":   (("Isolator", "PC817"), "PC817 (send)", {"1": "U1_A", "2": "GND", "3": "NODE_U1E", "4": "NODE_B"}),
    "U2":   (("Isolator", "PC817"), "PC817 (receive)", {"1": "NODE_D", "2": "VB-", "3": "GPIO21", "4": "3V3"}),
    # ---- ESP32 side ----
    "R4":   (R, "330", {"1": "GPIO22", "2": "U1_A"}),
    "R5":   (R, "1.5k", {"1": "GPIO21", "2": "GND"}),
    "R6":   (R, "1k", {"1": "GPIO22", "2": "LED1_A"}),
    "R7":   (R, "2.2k", {"1": "GPIO21", "2": "LED2_A"}),
    "LED1": (L, "green TX", {"2": "LED1_A", "1": "GND"}),
    "LED2": (L, "yellow RX", {"2": "LED2_A", "1": "GND"}),
    # DS18B20 temperature sensor (TO-92, flat face toward you: GND DQ VDD)
    "U3":   (("Sensor_Temperature", "DS18B20"), "DS18B20", {"1": "GND", "2": "GPIO18", "3": "3V3"}),
    "R8":   (R, "2.4k", {"1": "GPIO18", "2": "3V3"}),
    "J2":   (("Connector_Generic", "Conn_01x15"), "ESP32 right row",
             {"2": "GPIO22", "5": "GPIO21", "7": "GPIO18", "14": "GND", "15": "3V3"}),
    "J3":   (("Connector_Generic", "Conn_01x15"), "ESP32 left row", {}),
}

BOILER_NETS = {"OT1", "OT2", "VB+", "VB-", "NODE_B", "NODE_C", "NODE_D", "NODE_U1E"}
ESP_NETS = {"GPIO22", "GPIO21", "GPIO18", "GND", "3V3", "U1_A", "LED1_A", "LED2_A"}


def nets():
    out = {}
    for ref, (_, _, pins) in PARTS.items():
        for pin, net in pins.items():
            out.setdefault(net, []).append(f"{ref}.{pin}")
    return out


if __name__ == "__main__":
    for n, p in sorted(nets().items()):
        print(f"{n:9s} {' '.join(sorted(p))}")
