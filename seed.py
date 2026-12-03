#!/usr/bin/env python3
"""
ECWMS - demo data seeder.

Creates a realistic lab inventory (categories, suppliers, locations,
~55 real electronic components) plus two weeks of sample stock
movements so the dashboard, alerts and history pages have content.

Usage:
    python seed.py            # create tables if needed, then insert demo data
    python seed.py --reset    # DROP all tables first and rebuild
"""
import random
import sys
from datetime import timedelta

from app import create_app, db
from app.models import (Category, Component, Location, StockTransaction,
                        Supplier, utcnow)

# ----------------------------------------------------------------- #
# Master data
# ----------------------------------------------------------------- #
CATEGORIES = [
    ("MCU & SoC", "Microcontrollers, processors and system-on-chip"),
    ("Interface & Converter", "USB-UART bridges, level shifters, IO expanders, CAN"),
    ("Module & Wireless", "WiFi / Bluetooth / RF ready-made modules"),
    ("Resistor", "Chip and through-hole resistors"),
    ("Capacitor", "MLCC, tantalum and aluminium electrolytic"),
    ("Inductor & Ferrite", "Power inductors and EMI suppression beads"),
    ("Diode", "Switching, rectifier, Schottky, Zener, TVS"),
    ("Transistor & MOSFET", "BJTs, small-signal and power MOSFETs"),
    ("Power Management", "LDOs, buck/boost converters, chargers"),
    ("Sensor", "Temperature, humidity, motion, current sensing"),
    ("Connector", "Board-to-board, wire-to-board, USB"),
    ("Display & LED", "OLED/TFT modules, addressable and chip LEDs"),
    ("Crystal & Oscillator", "Quartz crystals and MEMS oscillators"),
    ("Memory & Storage", "EEPROM and serial NOR flash"),
    ("Electromechanical", "Relays, switches, buzzers, fans"),
]

SUPPLIERS = [
    ("LCSC Electronics", "Zhang Wei", "sales@lcsc.example", "+86 755 1234 5678", "https://lcsc.example"),
    ("DigiKey", "Anna Larsen", "orders@digikey.example", "+1 218 555 0134", "https://digikey.example"),
    ("Mouser Electronics", "Peter Novak", "support@mouser.example", "+1 800 555 0179", "https://mouser.example"),
    ("TME Electronic Components", "Kasia Nowak", "info@tme.example", "+48 46 555 0122", "https://tme.example"),
    ("Arrow Electronics", "Marco Bianchi", "emea@arrow.example", "+39 02 555 0166", "https://arrow.example"),
]

# zones A-E, shelves 01-06, bins A-F
LOCATIONS = [(f"{z}-{s:02d}-{b}", z, f"ESD cabinet {z}, shelf {s:02d}, bin {b}")
             for z in "ABCDE" for s in range(1, 7) for b in "ABCDEF"][:40]

# (part_number, name, cat, supplier_idx, location_idx, qty, min_stock, price, package, description)
COMPONENTS = [
    ("STM32F103C8T6", "MCU ARM Cortex-M3 72MHz 64KB", "MCU & SoC", 0, 0, 120, 30, 3.15, "LQFP-48", "Workhorse MCU for lab prototypes; 64 KB flash, 20 KB RAM, 37 GPIO."),
    ("ATMEGA328P-AU", "MCU AVR 8-bit 32KB TQFP-32", "MCU & SoC", 1, 1, 65, 20, 2.85, "TQFP-32", "Arduino-compatible 8-bit MCU, 20 MIPS at 20 MHz."),
    ("RP2040", "MCU dual Cortex-M0+ 133MHz", "MCU & SoC", 2, 1, 38, 15, 0.85, "QFN-56", "Raspberry Pi Pico silicon; 264 KB SRAM, dual-core."),
    ("ESP32-WROOM-32E", "WiFi+BT module 4MB flash", "Module & Wireless", 0, 2, 45, 15, 3.50, "Module", "Dual-core Xtensa LX6, 802.11 b/g/n + BLE, PCB antenna."),
    ("HC-05", "Bluetooth SPP module 3.3V", "Module & Wireless", 0, 2, 12, 10, 4.20, "Module", "Classic Bluetooth 2.0 SPP bridge, 6-pin breakout."),
    ("NRF24L01+", "2.4GHz RF transceiver module", "Module & Wireless", 1, 3, 20, 10, 2.10, "Module", "SPI interface, up to 2 Mbps, Enhanced ShockBurst."),
    ("CH340G", "USB to UART bridge", "Interface & Converter", 0, 4, 90, 25, 0.45, "SOP-16", "USB 2.0 full-speed to async serial, 5V tolerant RX."),
    ("MAX3232ESE", "RS-232 transceiver", "Interface & Converter", 1, 4, 40, 15, 1.30, "SOIC-16", "Dual driver/receiver, 120 kbps, 3.0-5.5 V."),
    ("SN74HC595N", "8-bit shift register", "Interface & Converter", 1, 5, 150, 40, 0.18, "DIP-16", "Serial-in parallel-out with storage register."),
    ("PCF8574T", "I2C 8-bit IO expander", "Interface & Converter", 2, 5, 60, 20, 1.05, "SOIC-16", "Quasi-bidirectional IO, 100 kHz I2C, 3 addresses."),
    ("MCP2515-I/SO", "CAN controller with SPI", "Interface & Converter", 2, 6, 18, 10, 2.45, "SOIC-18", "CAN 2.0B controller, SPI up to 10 MHz."),
    ("RC-0402-10K-1%", "Resistor 10 kOhm 1% 1/16W", "Resistor", 0, 6, 3200, 1000, 0.002, "0402", "Thick film chip resistor, X7R body."),
    ("RC-0402-100R-1%", "Resistor 100 Ohm 1% 1/16W", "Resistor", 0, 7, 2800, 1000, 0.002, "0402", "Series termination for high-speed lines."),
    ("RC-0805-1K-1%", "Resistor 1 kOhm 1% 1/8W", "Resistor", 0, 7, 1900, 500, 0.003, "0805", "General purpose LED/limit resistor."),
    ("RC-0805-4K7-1%", "Resistor 4.7 kOhm 1% 1/8W", "Resistor", 2, 8, 2200, 500, 0.003, "0805", "I2C pull-up standard value."),
    ("RT-025W-220R-5%", "Resistor 220 Ohm 5% 1/4W", "Resistor", 1, 8, 800, 200, 0.01, "AXIAL", "Carbon film through-hole, breadboard friendly."),
    ("CC-0402-100N-X7R", "Cap MLCC 100nF 25V X7R", "Capacitor", 0, 9, 4000, 1500, 0.004, "0402", "Decoupling standard for every IC."),
    ("CC-0603-1U-25V", "Cap MLCC 1uF 25V X5R", "Capacitor", 0, 9, 1500, 600, 0.02, "0603", "Local bulk decoupling for regulators."),
    ("CC-0805-10U-16V", "Cap MLCC 10uF 16V X5R", "Capacitor", 2, 10, 900, 400, 0.06, "0805", "DC-link / low-ESR output cap."),
    ("CE-ALU-100U-25V", "Cap electrolytic 100uF 25V", "Capacitor", 1, 10, 350, 150, 0.11, "RADIAL-6.3", "Aluminium electrolytic, 2000 h at 105 C."),
    ("CE-ALU-470U-16V", "Cap electrolytic 470uF 16V", "Capacitor", 1, 11, 120, 80, 0.16, "RADIAL-8", "Input bulk cap for buck converter boards."),
    ("CD-0805-10UH", "Inductor 10uH 700mA", "Inductor & Ferrite", 0, 11, 600, 250, 0.05, "0805", "Chip inductor for LDO noise filtering."),
    ("CD75-33UH", "Power inductor 33uH 3A", "Inductor & Ferrite", 2, 12, 140, 60, 0.35, "CD75", "Shielded drum core for LM2596 designs."),
    ("FB-0603-600R", "Ferrite bead 600R @100MHz", "Inductor & Ferrite", 0, 12, 1200, 400, 0.02, "0603", "Power rail EMI suppression."),
    ("1N4148W", "Diode switching 100V 300mA", "Diode", 0, 13, 1500, 500, 0.01, "SOD-123", "Fast small-signal switching diode."),
    ("1N4007", "Diode rectifier 1A 1000V", "Diode", 1, 13, 800, 300, 0.02, "DO-41", "General purpose mains rectifier."),
    ("SS34", "Schottky 40V 3A SMA", "Diode", 0, 14, 400, 150, 0.08, "SMA", "Low Vf 0.5 V, buck converter freewheel."),
    ("BAT54C", "Schottky dual common cathode", "Diode", 2, 14, 300, 120, 0.03, "SOT-23", "Clamping and OR-ing applications."),
    ("ZMM5V1", "Zener 5.1V 500mW", "Diode", 0, 15, 450, 150, 0.02, "MINI-MELF", "Voltage reference / clamp."),
    ("2N7002", "MOSFET N-ch 60V 300mA", "Transistor & MOSFET", 0, 15, 1000, 300, 0.03, "SOT-23", "Small-signal level shifter and load switch."),
    ("S8050", "BJT NPN 25V 500mA", "Transistor & MOSFET", 0, 16, 700, 250, 0.02, "SOT-23", "Low-side driver for relays and buzzers."),
    ("AO3400A", "MOSFET N-ch 30V 5.7A", "Transistor & MOSFET", 0, 16, 320, 120, 0.09, "SOT-23", "High-current low-side switch in SOT-23."),
    ("IRLZ44N", "MOSFET N-ch 55V 47A logic", "Transistor & MOSFET", 1, 17, 90, 40, 0.85, "TO-220", "Logic-level gate, heatsink power switching."),
    ("AMS1117-3.3", "LDO 3.3V 1A", "Power Management", 0, 17, 500, 150, 0.09, "SOT-223", "Fixed 3.3 V LDO, dropout 1.3 V."),
    ("LM7805CT", "Regulator 5V 1A linear", "Power Management", 1, 18, 200, 60, 0.35, "TO-220", "Classic 7805; up to 35 V input."),
    ("LM2596S-5.0", "Buck converter 5V 3A", "Power Management", 2, 18, 85, 40, 0.75, "TO-263", "150 kHz step-down, 92% efficiency typ."),
    ("TP4056", "Li-ion charger 1A", "Power Management", 0, 19, 60, 40, 0.12, "SOP-8", "Single-cell CC/CV charger with standby."),
    ("MT2492", "Buck converter 2A 1.4MHz", "Power Management", 0, 19, 25, 20, 0.18, "SOT-23-6", "Synchronous buck, 4.5-16 V input."),
    ("DS18B20", "Temp sensor 1-Wire", "Sensor", 0, 20, 150, 50, 0.85, "TO-92", "-55..+125 C, 9-12 bit resolution."),
    ("DHT22", "Temp/humidity sensor", "Sensor", 0, 20, 8, 15, 4.10, "MODULE", "Capacitive humidity + thermistor, 1-wire."),
    ("MPU-6050", "IMU 3-axis gyro+accel", "Sensor", 2, 21, 35, 15, 3.60, "QFN-24", "MotionTrack 6-axis with DMP."),
    ("BMP280", "Barometric pressure sensor", "Sensor", 2, 21, 9, 15, 1.90, "LGA-8", "300-1100 hPa, I2C/SPI, 0.12 hPa RMS."),
    ("HC-SR04", "Ultrasonic ranger module", "Sensor", 0, 22, 24, 10, 1.10, "MODULE", "2-400 cm range, trigger/echo pins."),
    ("ACS712-20A", "Current sensor hall 20A", "Sensor", 1, 22, 15, 10, 2.60, "SOIC-8", "Hall-effect, 100 mV/A sensitivity."),
    ("JST-XH-2P", "Connector JST XH 2.54 2P", "Connector", 0, 23, 400, 150, 0.08, "VERT-2P", "Battery/charger plug, 2.5 A rating."),
    ("JST-PH-2P", "Connector JST PH 2.0 2P", "Connector", 0, 23, 350, 120, 0.07, "VERT-2P", "Li-po pack standard connector."),
    ("HDR-2.54-40P", "Pin header 2.54 1x40 male", "Connector", 1, 24, 250, 80, 0.15, "DIP-40", "Cut to size; gold flash plating."),
    ("USB-C-16P", "Receptacle USB-C 16-pin", "Connector", 2, 24, 120, 60, 0.30, "SMD-16P", "5 A rated, USB 2.0 lanes."),
    ("DUPONT-MM-20", "Jumper wire dupont 20cm M-M", "Connector", 0, 25, 100, 40, 0.20, "CABLE", "Breadboard jumpers, 40-pack."),
    ("OLED-0.96-SSD1306", "Display OLED 0.96 128x64 I2C", "Display & LED", 0, 25, 40, 15, 3.10, "MODULE", "White monochrome SSD1306, 3.3-5 V."),
    ("TFT-2.4-ILI9341", "Display TFT 2.4 240x320 SPI", "Display & LED", 2, 26, 18, 10, 6.40, "MODULE", "ILI9341 driver, resistive touch optional."),
    ("WS2812B", "LED addressable RGB 5050", "Display & LED", 0, 26, 500, 200, 0.06, "5050", "NeoPixel; single-wire cascade."),
    ("LED-0805-GREEN", "LED chip green 0805", "Display & LED", 0, 27, 2000, 800, 0.005, "0805", "572 nm, 20 mA, 600 mcd."),
    ("XTAL-8MHZ-HC49S", "Crystal 8 MHz HC-49/S", "Crystal & Oscillator", 1, 27, 200, 60, 0.12, "HC-49/S", "20 pF load, 30 ppm, for ATmega boards."),
    ("XTAL-16MHZ-3225", "Crystal 16 MHz 3225 SMD", "Crystal & Oscillator", 0, 28, 150, 50, 0.18, "3225", "STM32 HSE standard, 12 pF."),
    ("AT24C256", "EEPROM I2C 256Kbit", "Memory & Storage", 2, 28, 180, 60, 0.22, "SOIC-8", "32 KB non-volatile, 1 MHz I2C."),
    ("W25Q64JV", "SPI flash 64Mbit", "Memory & Storage", 2, 29, 100, 40, 0.55, "SOIC-8", "Quad-SPI, 104 MHz, firmware storage."),
    ("SRD-05VDC-SL-C", "Relay 5V SPDT 10A", "Electromechanical", 0, 29, 60, 25, 0.75, "THT", "Sealed 10 A contacts, coil 71 mA."),
    ("SW-TACT-6X6", "Tactile switch 6x6 4-pin", "Electromechanical", 0, 30, 300, 100, 0.04, "THT", "160 gf actuation, 100k cycles."),
    ("BUZZER-12085", "Piezo buzzer 12x8.5 5V", "Electromechanical", 0, 30, 120, 40, 0.10, "DIP-2", "Built-in oscillator, 85 dB at 10 cm."),
]

REF_IN = ["PO-2025-0101", "PO-2025-0102", "PO-2025-0103", "PO-2025-0104"]
REF_OUT = ["WO-1001", "WO-1002", "WO-1003", "PROTO-BENCH", "REPAIR-442"]
OPERATORS = ["alice", "bob", "carol", "dave"]


def seed(reset: bool = False) -> None:
    app = create_app()
    with app.app_context():
        if reset:
            print("Dropping all tables ...")
            db.drop_all()
        db.create_all()

        if Category.query.first() is not None:
            print("Database already seeded - nothing to do (use --reset to rebuild).")
            return

        print("Inserting categories / suppliers / locations ...")
        cats = {name: Category(name=name, description=desc)
                for name, desc in CATEGORIES}
        sups = [Supplier(name=n, contact_person=c, email=e, phone=p, website=w)
                for n, c, e, p, w in SUPPLIERS]
        locs = [Location(code=code, zone=zone, description=desc)
                for code, zone, desc in LOCATIONS]
        db.session.add_all(list(cats.values()) + sups + locs)
        db.session.flush()

        print(f"Inserting {len(COMPONENTS)} components ...")
        comps = []
        for (pn, name, cat, s_idx, l_idx, qty, min_qty, price, pkg, desc) in COMPONENTS:
            comp = Component(
                part_number=pn, name=name, description=desc,
                category_id=cats[cat].id, supplier_id=sups[s_idx].id,
                location_id=locs[l_idx].id,
                quantity=qty, min_stock=min_qty, unit_price=price, package=pkg,
            )
            db.session.add(comp)
            comps.append(comp)
        db.session.flush()

        print("Generating two weeks of sample movements ...")
        rng = random.Random(20251124)
        now = utcnow()
        for comp in comps:
            # Opening balance trail: an IN transaction per batch.
            base_in = rng.randint(40, max(60, comp.quantity // 2 + 1))
            if base_in <= comp.quantity:
                db.session.add(StockTransaction(
                    component_id=comp.id, txn_type="IN", quantity=base_in,
                    balance_after=comp.quantity - base_in + 0,
                    reference=rng.choice(REF_IN),
                    operator=rng.choice(OPERATORS),
                    note="initial stock load",
                    created_at=now - timedelta(days=rng.randint(10, 14)),
                ))
            # A few picks.
            for _ in range(rng.randint(1, 4)):
                out_qty = rng.randint(1, max(2, min(30, comp.quantity // 4)))
                days_ago = rng.randint(1, 9)
                db.session.add(StockTransaction(
                    component_id=comp.id, txn_type="OUT", quantity=out_qty,
                    balance_after=comp.quantity,
                    reference=rng.choice(REF_OUT),
                    operator=rng.choice(OPERATORS),
                    note="lab pick",
                    created_at=now - timedelta(days=days_ago,
                                               hours=rng.randint(0, 8)),
                ))
        db.session.commit()

        n_txns = StockTransaction.query.count()
        print(f"Done: {len(cats)} categories, {len(sups)} suppliers, "
              f"{len(locs)} locations, {len(comps)} components, {n_txns} transactions.")
        print("Start the app with:  python run.py   ->  http://127.0.0.1:5000")


if __name__ == "__main__":
    seed(reset="--reset" in sys.argv)
