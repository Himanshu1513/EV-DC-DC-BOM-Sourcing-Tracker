"""Generate the SIMULATED sample data set in data/.

Manufacturer part numbers are real catalogue-style parts chosen for a 2.5 kW EV
auxiliary DC-DC converter (HV battery 250-450 V -> 13.5 V LV bus), but every price,
stock level, MOQ and lead time below is SIMULATED for demonstration. Verify parts and
prices on distributor websites before using them for any real purchase.

Run:  python scripts/generate_sample_data.py
"""
from __future__ import annotations

import csv
import random
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
rng = random.Random(1513)

# (item_id, parent, mpn, manufacturer, description, category, spec, ref_des, qty, uom, lifecycle, base_price_inr, profile)
ASSEMBLIES = [
    ("A0", "", "EV-DCDC-2K5", "In-house", "EV auxiliary DC-DC converter 2.5 kW", "Assembly", "250-450 V in, 13.5 V / 185 A out", "", 1, "pcs", "Active"),
    ("A1", "A0", "PCBA-PWR-01", "In-house", "Power stage PCBA", "Assembly", "Phase-shifted full bridge + synchronous rectifier", "", 1, "pcs", "Active"),
    ("A2", "A0", "PCBA-CTL-01", "In-house", "Control and communication PCBA", "Assembly", "MCU control, sensing, CAN", "", 1, "pcs", "Active"),
    ("A3", "A0", "MAG-SET-01", "In-house", "Magnetics set", "Assembly", "Main transformer, inductors, chokes", "", 1, "set", "Active"),
    ("A4", "A0", "HAR-01", "In-house", "HV/LV wire harness", "Assembly", "HV input, LV output, signal", "", 1, "set", "Active"),
    ("A5", "A0", "MECH-01", "In-house", "Mechanical kit", "Assembly", "Housing, cover, hardware", "", 1, "set", "Active"),
]
P = [
 # --- Power stage PCBA (A1)
 ("P001","A1","IPW65R048CFDA","Infineon","MOSFET N-ch 650 V 63 A CoolMOS CFDA","MOSFET","650 V, 48 mOhm, TO-247, AEC-Q101","Q1-Q4",4,"pcs","Active",820,"auto_lowstock"),
 ("P002","A1","IPB017N10N5","Infineon","MOSFET N-ch 100 V 180 A OptiMOS 5","MOSFET","100 V, 1.7 mOhm, D2PAK","Q5-Q12",8,"pcs","Active",410,"catalog"),
 ("P003","A1","UCC21520QDWRQ1","Texas Instruments","Isolated dual-channel gate driver","Gate Driver","4 A/6 A, 5.7 kVrms, SOIC-16, AEC-Q100","U1-U2",2,"pcs","Active",330,"auto_backorder"),
 ("P004","A1","UCC27524AQDRQ1","Texas Instruments","Dual low-side gate driver","Gate Driver","5 A, SOIC-8, AEC-Q100","U3-U4",2,"pcs","Active",115,"auto"),
 ("P005","A1","STTH8R06D","STMicroelectronics","Ultrafast rectifier diode","Diode","600 V, 8 A, TO-220AC","D1-D4",4,"pcs","NRND",95,"catalog"),
 ("P006","A1","BAT54SLT1G","onsemi","Dual Schottky diode series","Diode","30 V, 200 mA, SOT-23","D5-D6",2,"pcs","Active",6,"catalog"),
 ("P007","A1","ES1J-E3/61T","Vishay","Fast recovery diode (bootstrap)","Diode","600 V, 1 A, SMA","D7-D10",4,"pcs","Active",9,"catalog"),
 ("P008","A1","SMCJ440CA","Littelfuse","TVS diode bidirectional HV input","TVS","440 V standoff, 1500 W, SMC","TVS1",1,"pcs","Active",48,"catalog"),
 ("P009","A1","SMBJ18A","Littelfuse","TVS diode LV output","TVS","18 V standoff, 600 W, SMB","TVS2",1,"pcs","Active",14,"catalog"),
 ("P010","A1","B32776G4406K000","TDK","Film capacitor DC-link","Capacitor","40 uF, 450 VDC, polypropylene","C1-C4",4,"pcs","Active",1150,"catalog_long"),
 ("P011","A1","C3216X7R2J103K160AA","TDK","MLCC snubber","Capacitor","10 nF, 630 V, X7R, 1206","C5-C10",6,"pcs","Active",12,"catalog"),
 ("P012","A1","EEU-FR1E102","Panasonic","Aluminium electrolytic output capacitor","Capacitor","1000 uF, 25 V, low ESR, radial","C11-C16",6,"pcs","Active",58,"catalog"),
 ("P013","A1","GRM188R71H104KA93D","Murata","MLCC decoupling","Capacitor","100 nF, 50 V, X7R, 0603","C19-C30",12,"pcs","Active",2.5,"passive"),
 ("P014","A1","GRM21BR61E106KA73L","Murata","MLCC bulk","Capacitor","10 uF, 25 V, X5R, 0805","C31-C36",6,"pcs","Active",7,"passive"),
 ("P015","A1","GRM31CR72A105KA01L","Murata","MLCC bootstrap","Capacitor","1 uF, 100 V, X7R, 1206","C37-C40",4,"pcs","Active",11,"passive"),
 ("P016","A1","RC0603FR-074R7L","Yageo","Gate resistor","Resistor","4.7 Ohm, 1 %, 0603","R1-R8",8,"pcs","Active",1.2,"passive"),
 ("P017","A1","RC0603FR-0710KL","Yageo","Gate pull-down resistor","Resistor","10 kOhm, 1 %, 0603","R9-R16",8,"pcs","Active",1.2,"passive"),
 ("P018","A1","WSLP2512R0010FEA","Vishay","Current sense shunt","Resistor","1 mOhm, 1 %, 3 W, 2512","R17-R18",2,"pcs","Active",95,"catalog"),
 ("P019","A1","CRCW1206100KFKEA","Vishay","HV divider resistor","Resistor","100 kOhm, 1 %, 1206","R19-R22",4,"pcs","Active",3.5,"passive"),
 ("P020","A1","0505015.MXP","Littelfuse","HV input fuse","Fuse","15 A, 500 VDC, 505 series","F1",1,"pcs","Active",640,"catalog"),
 ("P021","A1","NCP18XH103F03RB","Murata","NTC thermistor (heatsink)","Sensor","10 kOhm, B=3380, 0603","NTC1-NTC2",2,"pcs","Active",9,"passive"),
 ("P022","A1","BLM18KG601SN1D","Murata","Ferrite bead","Inductor","600 Ohm @100 MHz, 0603","FB1-FB4",4,"pcs","Active",3,"passive"),
 ("P023","A1","PCB-PWR-01-R2","Local PCB vendor","Bare PCB power stage","PCB","4-layer, 2 oz Cu, FR4 Tg170, 160x120 mm","",1,"pcs","Active",1650,"custom_pcb"),
 # --- Control PCBA (A2)
 ("P024","A2","STM32G474RET6","STMicroelectronics","MCU Arm Cortex-M4 with HRTIM","MCU","170 MHz, 512 KB flash, LQFP-64","U5",1,"pcs","Active",880,"catalog"),
 ("P025","A2","ISO7721QDRQ1","Texas Instruments","Digital isolator 2-channel","Isolator","5 kVrms, SOIC-8, AEC-Q100","U6",1,"pcs","Active",160,"auto"),
 ("P026","A2","AMC1311QDWVRQ1","Texas Instruments","Isolated amplifier HV voltage sense","Isolator","2 V input, reinforced, SOIC-8, AEC-Q100","U7",1,"pcs","Active",420,"auto"),
 ("P027","A2","INA240A1QPWRQ1","Texas Instruments","Current sense amplifier","Analog IC","-4 V to 80 V CM, gain 20, TSSOP-8","U8",1,"pcs","Active",190,"auto"),
 ("P028","A2","TCAN1042HGVDRQ1","Texas Instruments","CAN FD transceiver","Interface IC","5 Mbps, SOIC-8, AEC-Q100","U10",1,"pcs","Active",95,"auto"),
 ("P029","A2","TPS7B6950QDBVRQ1","Texas Instruments","LDO regulator 5 V","Power IC","150 mA, 40 V input, SOT-23-5","U11",1,"pcs","Active",85,"auto"),
 ("P030","A2","TPS62130AQRGTRQ1","Texas Instruments","Buck converter 3.3 V","Power IC","3 A, 17 V input, VQFN-16","U12",1,"pcs","Active",165,"auto"),
 ("P031","A2","UCC28740QDRQ1","Texas Instruments","Flyback controller (auxiliary supply)","Power IC","Opto-feedback CV/CC, SOIC-7","U13",1,"pcs","Active",120,"auto"),
 ("P032","A2","TL431AQDBZR","Texas Instruments","Adjustable shunt reference","Analog IC","2.495 V, 1 %, SOT-23","U14",1,"pcs","Active",8,"catalog"),
 ("P033","A2","TCMT1107","Vishay","Optocoupler (aux feedback)","Isolator","CTR 80-160 %, SOP-4","U15",1,"pcs","LTB",22,"catalog"),
 ("P034","A2","24LC256-I/SN","Microchip","EEPROM calibration storage","Memory","256 Kbit I2C, SOIC-8","U16",1,"pcs","Active",55,"catalog"),
 ("P035","A2","ABM8-8.000MHZ-B2-T","Abracon","Crystal 8 MHz","Crystal","8 MHz, 18 pF, 3.2x2.5 mm","Y1",1,"pcs","Active",28,"catalog"),
 ("P036","A2","XAL4030-222MEC","Coilcraft","Power inductor (3.3 V buck)","Inductor","2.2 uH, 5.3 A, 4x4 mm","L5",1,"pcs","Active",75,"catalog"),
 ("P037","A2","PMEG6010CEH,115","Nexperia","Schottky diode","Diode","60 V, 1 A, SOD-123F","D11",1,"pcs","Active",8,"catalog"),
 ("P038","A2","LTST-C191KGKT","Lite-On","Status LED green","LED","0603, 2.1 V","D12-D13",2,"pcs","Active",4,"passive"),
 ("P039","A2","ESD2CAN24DBZRQ1","Texas Instruments","ESD protection for CAN bus","TVS","24 V, SOT-23, AEC-Q101","D14",1,"pcs","Active",24,"auto"),
 ("P040","A2","BZX84C15LT1G","onsemi","Zener diode","Diode","15 V, 250 mW, SOT-23","D15-D16",2,"pcs","Active",3,"passive"),
 ("P041","A2","RC0603FR-071KL","Yageo","Resistor","Resistor","1 kOhm, 1 %, 0603","R23-R32",10,"pcs","Active",1.2,"passive"),
 ("P042","A2","RC0603FR-074K7L","Yageo","Pull-up resistor","Resistor","4.7 kOhm, 1 %, 0603","R33-R38",6,"pcs","Active",1.2,"passive"),
 ("P043","A2","RC0603FR-07120RL","Yageo","CAN termination resistor","Resistor","120 Ohm, 1 %, 0603","R39",1,"pcs","Active",1.2,"passive"),
 ("P044","A2","RC0603FR-0749K9L","Yageo","Feedback divider resistor","Resistor","49.9 kOhm, 1 %, 0603","R40-R43",4,"pcs","Active",1.2,"passive"),
 ("P045","A2","RC0603FR-0722RL","Yageo","Series resistor","Resistor","22 Ohm, 1 %, 0603","R44-R47",4,"pcs","Active",1.2,"passive"),
 ("P046","A2","RC0603JR-070RL","Yageo","Zero-ohm jumper","Resistor","0 Ohm, 0603","R48-R51",4,"pcs","Active",0.8,"passive"),
 ("P047","A2","GRM188R71C105KA12D","Murata","MLCC decoupling","Capacitor","1 uF, 16 V, X7R, 0603","C41-C50",10,"pcs","Active",3,"passive"),
 ("P048","A2","GRM1885C1H220JA01D","Murata","MLCC crystal load","Capacitor","22 pF, 50 V, C0G, 0603","C51-C52",2,"pcs","Active",2,"passive"),
 ("P049","A2","GRM188R71H103KA01D","Murata","MLCC filter","Capacitor","10 nF, 50 V, X7R, 0603","C53-C58",6,"pcs","Active",2,"passive"),
 ("P050","A2","GRM21BR71A475KA73L","Murata","MLCC bulk","Capacitor","4.7 uF, 10 V, X7R, 0805","C59-C62",4,"pcs","Active",6,"passive"),
 ("P051","A2","0430450600","Molex","Signal connector Micro-Fit 3.0","Connector","6-pos, 3.0 mm, dual row, header","J3",1,"pcs","Active",95,"catalog"),
 ("P052","A2","0430450400","Molex","CAN connector Micro-Fit 3.0","Connector","4-pos, 3.0 mm, dual row, header","J4",1,"pcs","Active",80,"catalog"),
 ("P053","A2","FTSH-105-01-F-DV-K","Samtec","SWD programming header","Connector","10-pos, 1.27 mm, keyed","J5",1,"pcs","Active",120,"catalog"),
 ("P054","A2","PCB-CTL-01-R2","Local PCB vendor","Bare PCB control board","PCB","4-layer, 1 oz Cu, FR4, 100x80 mm","",1,"pcs","Active",520,"custom_pcb"),
 # --- Magnetics (A3)
 ("P055","A3","XFMR-PSFB-2K5-R1","Magnetics vendor (custom)","Main power transformer","Magnetics","2.5 kW, 100 kHz, 16:1, reinforced insulation","T1",1,"pcs","Active",2600,"custom_long"),
 ("P056","A3","IND-RES-8UH-R1","Magnetics vendor (custom)","Resonant (leakage) inductor","Magnetics","8 uH, 12 A","L2",1,"pcs","Active",780,"custom_long"),
 ("P057","A3","IND-OUT-1U5H-R1","Magnetics vendor (custom)","Output filter inductor","Magnetics","1.5 uH, 200 A","L3",1,"pcs","Active",1350,"custom_long"),
 ("P058","A3","744272102","Wurth Elektronik","Common-mode choke (input EMI)","Inductor","1 mH, 10 A","L4",1,"pcs","Active",310,"catalog"),
 ("P059","A3","750343725","Wurth Elektronik","Auxiliary flyback transformer","Magnetics","12 W, EP13","T2",1,"pcs","Active",290,"catalog"),
 ("P060","A3","750313769","Wurth Elektronik","Gate drive transformer","Magnetics","1:1:1, 1.5 kV","T3",1,"pcs","Active",240,"catalog"),
 # --- Harness (A4)
 ("P061","A4","CBL-HV-6MM2-OR","Harness vendor","HV cable 6 mm2 orange, shielded","Harness","1000 V, 150 C, per metre","",1.2,"m","Active",260,"local2"),
 ("P062","A4","CBL-LV-25MM2-BK","Harness vendor","LV output cable 25 mm2 black","Harness","60 V, 125 C, per metre","",0.8,"m","Active",310,"local2"),
 ("P063","A4","0430300001","Molex","Micro-Fit crimp terminal","Connector","20-24 AWG, tin","",10,"pcs","Active",9,"catalog"),
 ("P064","A4","HVC-2P-800V-01","HV connector vendor","HV input connector 2-pole, HVIL","Connector","800 V, 40 A, IP67, HVIL","J1",1,"pcs","Active",1450,"custom_long"),
 ("P065","A4","LUG-M8-25MM2","Harness vendor","Copper ring lug M8 25 mm2","Harness","tinned copper","",2,"pcs","Active",35,"local2"),
 # --- Mechanical (A5)
 ("P066","A5","HSG-DC-ADC12-R1","Casting vendor (custom)","Die-cast aluminium housing with cold plate","Mechanical","ADC12, 2.1 kg, liquid-cooled","",1,"pcs","Active",2350,"custom_long"),
 ("P067","A5","CVR-SM-AL5052-R1","Sheet-metal vendor (custom)","Sheet-metal cover","Mechanical","AL5052, 1.5 mm, powder coated","",1,"pcs","Active",620,"local2"),
 ("P068","A5","GP3000S30-0.020","Henkel Bergquist","Thermal gap pad","Mechanical","3 W/mK, 0.5 mm, cut to size","",2,"pcs","Active",180,"catalog"),
 ("P069","A5","GSK-HSG-R1","Gasket vendor (custom)","Housing gasket","Mechanical","EPDM, IP67","",1,"pcs","Active",140,"local2"),
 ("P070","A5","ISO7380-M4X10-A2","Fastener vendor","Screw M4x10 button head, stainless","Mechanical","ISO 7380, A2","",12,"pcs","Active",4,"local2"),
 ("P071","A5","PMF100318","Gore","Pressure-equalising vent","Mechanical","IP68, M12 screw-in","",1,"pcs","Active",210,"catalog"),
]

CATALOG = ["DigiKey", "Mouser", "Element14"]


def tiers(base, passive=False):
    f = [(1, 1.0), (10, 0.88), (100, 0.7), (1000, 0.52)] if not passive else [(1, 1.0), (100, 0.35), (1000, 0.15), (4000, 0.1)]
    return [(q, round(base * m, 4)) for q, m in f]


def quotes_for(row):
    mpn, base, profile = row[2], row[11], row[12]
    out = []

    def add(supplier, sku, stock, moq, mult, lead, transit, factor=1.0, passive=False):
        for q, p in tiers(base * factor, passive):
            if q >= moq or q == 1:
                out.append([mpn, supplier, sku, stock, moq, mult, lead, transit, max(q, moq) if q == 1 else q, p])

    if profile in ("catalog", "catalog_long", "auto", "auto_lowstock", "auto_backorder", "passive"):
        for s in CATALOG:
            factor = {"DigiKey": 1.0, "Mouser": 0.97 + rng.random() * 0.08, "Element14": 1.04 + rng.random() * 0.06}[s]
            stock = rng.choice([800, 1500, 4000, 12000, 25000]) if profile == "passive" else rng.choice([120, 350, 900, 2400])
            lead = rng.choice([8, 10, 12])
            if profile == "catalog_long":
                lead, stock = 20, (0 if s != "Mouser" else 60)
            if profile == "auto_lowstock" and s == "DigiKey":
                stock = 30
            if profile == "auto_backorder":
                stock, lead = 0, {"DigiKey": 18, "Mouser": 20, "Element14": 22}[s]
            transit = {"DigiKey": 6, "Mouser": 6, "Element14": 3}[s]
            moq = 1 if profile != "passive" else rng.choice([1, 10])
            add(s, f"{s[:2].upper()}-{mpn}", stock, moq, 1, lead, transit, factor, profile == "passive")
        if profile in ("passive", "auto", "auto_backorder", "catalog"):
            # LCSC: cheaper, longer transit; listed for comparison but automotive parts are not on the AVL
            add("LCSC", f"C{rng.randint(10000, 999999)}", rng.choice([2000, 10000, 50000]), 100 if profile == "passive" else 5,
                100 if profile == "passive" else 5, 6, 12, 0.72, profile == "passive")
    elif profile.startswith("custom"):
        vendor = row[3]
        lead = 16 if "long" in profile else 6
        moq = 50 if profile == "custom_pcb" else 10
        out += [[mpn, vendor, f"V-{mpn}", 0, moq, moq if profile == "custom_pcb" else 1, lead, 2, moq, base],
                [mpn, vendor, f"V-{mpn}", 0, moq, moq if profile == "custom_pcb" else 1, lead, 2, 100, round(base * 0.82, 2)]]
        if profile == "custom_pcb":
            out += [[mpn, "PCB vendor B (overseas)", f"B-{mpn}", 0, 5, 5, 3, 10, 5, round(base * 0.6, 2)],
                    [mpn, "PCB vendor B (overseas)", f"B-{mpn}", 0, 5, 5, 3, 10, 100, round(base * 0.45, 2)]]
    elif profile == "local2":
        for i, vendor in enumerate([row[3] + " A", row[3] + " B"]):
            out += [[mpn, vendor, f"L{i}-{mpn}", rng.choice([0, 200, 1000]), 10, 10, 3, 2, 10, round(base * (1 + 0.08 * i), 2)],
                    [mpn, vendor, f"L{i}-{mpn}", rng.choice([0, 200, 1000]), 10, 10, 3, 2, 100, round(base * 0.85 * (1 + 0.08 * i), 2)]]
    # keep one stock value per supplier (first row) for consistency
    first = {}
    for r in out:
        first.setdefault(r[1], r[3])
        r[3] = first[r[1]]
    return out


def avl_rows(quotes, parts):
    profile = {p[2]: p[12] for p in parts}
    seen, rows = set(), []
    for q in quotes:
        key = (q[0], q[1])
        if key in seen:
            continue
        seen.add(key)
        prof = profile[q[0]]
        approved = "Y"
        if q[1] == "LCSC" and prof in ("auto", "auto_backorder", "auto_lowstock", "catalog"):
            approved = "N"   # automotive / power parts only from authorised distributors
        if q[1] == "PCB vendor B (overseas)":
            approved = "N"   # not yet qualified (audit pending)
        if q[1].endswith(" B") and prof == "local2" and q[0] in ("CVR-SM-AL5052-R1", "GSK-HSG-R1"):
            approved = "N"
        rows.append([q[0], q[1], approved])
    return rows


ALTERNATES = [
    ["IPW65R048CFDA", "STW56N65DM2AG", "STMicroelectronics", "Candidate", "Similar Rds(on); needs gate-drive and thermal validation"],
    ["UCC21520QDWRQ1", "ADUM4221WARIZ", "Analog Devices", "Candidate", "Pin-compatible family check needed; AEC-Q100 variant"],
    ["UCC21520QDWRQ1", "SI8273AB-AS1", "Skyworks", "Candidate", "Different pinout; PCB change required"],
    ["STTH8R06D", "STTH8R06FP", "STMicroelectronics", "Approved", "Insulated package version; same die"],
    ["TCMT1107", "TCMT1108", "Vishay", "Approved", "Higher CTR bin; feedback loop re-check done"],
    ["GRM188R71H104KA93D", "CL10B104KB8NNNC", "Samsung Electro-Mechanics", "Approved", "Drop-in 0603 X7R 50 V"],
    ["GRM21BR61E106KA73L", "CL21A106KAYNNNE", "Samsung Electro-Mechanics", "Approved", "Drop-in 0805 X5R 25 V"],
    ["EEU-FR1E102", "UHE1E102MPD", "Nichicon", "Approved", "Equivalent ripple rating"],
    ["B32776G4406K000", "C4AQSBW5400A3NJ", "KEMET", "Candidate", "Different footprint; mechanical check"],
    ["TCAN1042HGVDRQ1", "TJA1044GT/3", "NXP", "Approved", "Pin-compatible CAN FD transceiver"],
    ["XFMR-PSFB-2K5-R1", "XFMR-PSFB-2K5-ALT", "Second magnetics vendor", "Candidate", "Sample build planned; insulation test pending"],
]


def write(name, header, rows):
    with open(DATA / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def bom_rows(rev):
    rows = []
    for a in ASSEMBLIES:
        item, parent, mpn, mfr, desc, cat, spec, ref, qty, uom, life = a
        rows.append([item, 0 if item == "A0" else 1, parent, mpn, mfr, desc, cat, spec, ref, qty, uom, life])
    for p in P:
        item, parent, mpn, mfr, desc, cat, spec, ref, qty, uom, life = p[:11]
        if rev == "A":
            if mpn == "RC0603FR-074R7L":
                mpn, spec, desc = "RC0603FR-0710RL", "10 Ohm, 1 %, 0603", "Gate resistor"
            if mpn == "EEU-FR1E102":
                ref, qty = "C11-C18", 8
            if mpn == "ESD2CAN24DBZRQ1":
                continue
        rows.append([item, 2, parent, mpn, mfr, desc, cat, spec, ref, qty, uom, life])
    if rev == "A":
        rows.append(["P099", 2, "A2", "ACS724LLCTR-30AB-T", "Allegro", "Hall current sensor (removed in rev B)",
                     "Sensor", "+/-30 A, 5 V, SOIC-8", "U9", 1, "pcs", "Active"])
    return rows


def main():
    DATA.mkdir(exist_ok=True)
    hdr = ["item_id", "level", "parent_id", "mpn", "manufacturer", "description", "category", "spec", "ref_des",
           "qty_per_parent", "uom", "lifecycle"]
    write("bom_rev_A.csv", hdr, bom_rows("A"))
    write("bom_rev_B.csv", hdr, bom_rows("B"))
    quotes = [q for p in P for q in quotes_for(p)]
    # quote for the old gate resistor and the removed sensor, so rev A can be costed too
    quotes += [["RC0603FR-0710RL", s, f"{s[:2].upper()}-RC0603FR-0710RL", 20000, 10, 1, 8, 6, q, p]
               for s in ("DigiKey", "Mouser") for q, p in tiers(1.2, True)]
    quotes += [["ACS724LLCTR-30AB-T", s, f"{s[:2].upper()}-ACS724", 400, 1, 1, 10, 6, q, p]
               for s in ("DigiKey", "Mouser") for q, p in tiers(260)]
    write("supplier_quotes.csv", ["mpn", "supplier", "supplier_sku", "stock", "moq", "order_multiple", "lead_time_weeks",
                                  "transit_days", "break_qty", "unit_price_inr"], quotes)
    avl = avl_rows(quotes, P + [("", "", "RC0603FR-0710RL", "", "", "", "", "", 0, "", "", 0, "passive"),
                                ("", "", "ACS724LLCTR-30AB-T", "", "", "", "", "", 0, "", "", 0, "catalog")])
    write("avl.csv", ["mpn", "supplier", "approved"], avl)
    write("alternates.csv", ["mpn", "alternate_mpn", "alternate_manufacturer", "status", "note"], ALTERNATES)
    inv = [[p[2], rng.choice([0, 500, 1200, 3000])] for p in P if p[12] == "passive"]
    inv += [["IPB017N10N5", 40], ["STM32G474RET6", 6], ["CBL-HV-6MM2-OR", 10]]
    write("inventory.csv", ["mpn", "on_hand"], inv)
    write("open_pos.csv", ["po_number", "mpn", "supplier", "qty", "expected_date"], [
        ["PO-26-1101", "STM32G474RET6", "DigiKey", 20, "2027-01-10"],
        ["PO-26-1102", "XFMR-PSFB-2K5-R1", "Magnetics vendor (custom)", 10, "2027-02-20"],
        ["PO-26-1103", "IPW65R048CFDA", "Mouser", 40, "2027-01-15"],
    ])
    print(f"BOM lines rev B: {len(bom_rows('B'))}, purchased parts: {len(P)}, quote rows: {len(quotes)}")


if __name__ == "__main__":
    main()
