"""Plain-language labels for the app: sensor names, actions, reasons. Owner: Jerish."""
import re

# NASA C-MAPSS sensor names (Saxena et al., 2008, Table 2), in words a planner understands.
SENSOR_INFO = {
    "s2": ("LPC outlet temperature", "°R", "Temperature after the low-pressure compressor"),
    "s3": ("HPC outlet temperature", "°R", "Temperature after the high-pressure compressor"),
    "s4": ("LPT outlet temperature", "°R", "Exhaust-side temperature after the low-pressure turbine"),
    "s7": ("HPC outlet pressure", "psia", "Total pressure after the high-pressure compressor"),
    "s8": ("Fan speed", "rpm", "Physical fan speed"),
    "s9": ("Core speed", "rpm", "Physical core (high-pressure shaft) speed"),
    "s11": ("HPC static pressure", "psia", "Static pressure at the high-pressure compressor outlet"),
    "s12": ("Fuel-flow ratio", "pps/psi", "Fuel flow relative to compressor pressure"),
    "s13": ("Corrected fan speed", "rpm", "Fan speed adjusted for inlet conditions"),
    "s14": ("Corrected core speed", "rpm", "Core speed adjusted for inlet conditions"),
    "s15": ("Bypass ratio", "-", "Air going around the core vs through it"),
    "s17": ("Bleed enthalpy", "-", "Energy in air bled off the compressor"),
    "s20": ("HPT coolant bleed", "lbm/s", "Cooling air flow to the high-pressure turbine"),
    "s21": ("LPT coolant bleed", "lbm/s", "Cooling air flow to the low-pressure turbine"),
}

ACTION_MEANING = {
    "Inspect now": "Likely to fail within about 30 flights, or under 15 cycles left: book an inspection now.",
    "Schedule in window": "Wear is building up: plan maintenance within the suggested window.",
    "Monitor": "Healthy for now: keep on the normal schedule and recheck after new data.",
}


def sensor_name(code: str) -> str:
    return SENSOR_INFO.get(code, (code,))[0]


def sensor_label(code: str) -> str:
    name, unit, _ = SENSOR_INFO.get(code, (code, "", ""))
    return f"{name} ({code}, {unit})"


def parse_reasons(text: str) -> list[tuple[str, str, float]]:
    """'s11 high (3.8 sd), s4 low (2.1 sd)' -> [('s11', 'high', 3.8), ('s4', 'low', 2.1)]"""
    return [(c, d, float(v)) for c, d, v in re.findall(r"(s\d+) (high|low) \(([\d.]+) sd\)", text or "")]


def reasons_short(text: str) -> str:
    """Compact version for tables: 'HPC static pressure ↑, LPT outlet temperature ↑'."""
    return ", ".join(f"{sensor_name(c)} {'↑' if d == 'high' else '↓'}" for c, d, _ in parse_reasons(text)) or "-"


def reasons_sentences(text: str) -> list[str]:
    out = []
    for c, d, v in parse_reasons(text):
        out.append(f"**{sensor_name(c)}** is running **{d}**: {v:.1f}× the normal spread away from a healthy engine's level.")
    return out

