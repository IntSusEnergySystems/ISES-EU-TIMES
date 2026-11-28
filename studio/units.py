"""Energy units. The model computes in PJ (its data, its coefficients and the GAMS reference are in PJ); what the
studio shows and accepts is in TWh by default, converted here at the edges: 1 TWh = 3.6 PJ exactly.

    to_model(100, "TWh") -> 360.0 (PJ)          to_model(2.5, "MEUR/TWh") -> 0.6944... (MEUR/PJ)
    from_model(360, "TWh") -> 100.0             from_model(0.6944, "MEUR/TWh") -> 2.5
"""
import re

# PJ per unit
ENERGY = {"PJ": 1.0, "TJ": 1e-3, "GJ": 1e-6, "EJ": 1e3, "TWh": 3.6, "GWh": 3.6e-3, "MWh": 3.6e-6, "kWh": 3.6e-9,
          "Mtoe": 41.868, "ktoe": 0.041868}
DISPLAY = "TWh"        # the unit the dashboard and the reports show energy in


def factor(unit: str) -> float:
    """the factor that takes a value in <unit> to the model's units (PJ for energy). An energy unit in the
    numerator multiplies, one in the denominator divides (MEUR/TWh, kt/TWh, TWh/a); other units are left (1)."""
    unit = (unit or "").strip()
    if not unit:
        return 1.0
    num, _, den = unit.partition("/")
    f = 1.0
    for part, sign in ((num, 1), (den, -1)):
        for tok in re.split(r"[*·\s]+", part):
            if tok in ENERGY:
                f *= ENERGY[tok] ** sign
    return f


def to_model(value: float, unit: str) -> float:
    return value * factor(unit)


def from_model(value: float, unit: str) -> float:
    return value / factor(unit)


def label(model_unit: str, display: str = DISPLAY) -> str:
    """the display name of a model unit: PJ -> TWh, MEUR/PJ -> MEUR/TWh, PJ/a -> TWh/a; others unchanged"""
    return re.sub(r"\bPJ\b", display, model_unit or "")


def display_factor(model_unit: str, display: str = DISPLAY) -> float:
    """multiply a value in <model_unit> by this to show it in label(model_unit)"""
    return factor(model_unit) / factor(label(model_unit, display))
