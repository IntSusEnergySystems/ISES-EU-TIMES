"""studio.units: the model's PJ and the TWh shown, exactly 3.6 apart, in both directions and in compound units."""
import math

from studio import units


def test_energy_factors():
    assert units.factor("TWh") == 3.6
    assert units.factor("PJ") == 1.0 and units.factor("") == 1.0
    assert units.factor("EJ") == 1000.0
    assert math.isclose(units.factor("GWh"), 0.0036)


def test_round_trip_and_compound_units():
    assert units.to_model(100, "TWh") == 360.0
    assert units.from_model(360, "TWh") == 100.0
    assert math.isclose(units.to_model(2.5, "MEUR/TWh"), 2.5 / 3.6)      # a price per TWh is smaller per PJ
    assert math.isclose(units.from_model(units.to_model(7.0, "kt/TWh"), "kt/TWh"), 7.0)
    assert units.to_model(5.0, "Mt") == 5.0 and units.to_model(5.0, "GW") == 5.0   # not energy: unchanged


def test_display_labels():
    assert units.label("PJ") == "TWh" and units.label("MEUR/PJ") == "MEUR/TWh" and units.label("PJa") == "PJa"
    assert units.label("MT") == "MT"
    assert units.display_factor("PJ") == 1 / 3.6
    assert math.isclose(units.display_factor("MEUR/PJ"), 3.6)               # 1 MEUR/PJ = 3.6 MEUR/TWh
    assert units.display_factor("MT") == 1.0
    assert units.display_factor("PJ", "PJ") == 1.0
