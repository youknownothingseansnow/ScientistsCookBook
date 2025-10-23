import pytest
from pytest import approx
from logic import get_base_concentration

def test_molar_conversions():
    assert get_base_concentration(1, 'M') == (approx(1.0), "Molar")
    assert get_base_concentration(1000, 'mM') == (approx(1.0), "Molar")
    assert get_base_concentration(1, 'mM') == (approx(0.001), "Molar")
    assert get_base_concentration(100, 'µM') == (approx(0.0001), "Molar")

def test_mass_vol_conversions():
    assert get_base_concentration(1, 'g/mL') == (1.0, "Mass/Vol (g/mL)")
    assert get_base_concentration(1, 'mg/mL') == (0.001, "Mass/Vol (g/mL)")
    assert get_base_concentration(1, 'ng/µL') == (0.000001, "Mass/Vol (g/mL)") # 1e-6

def test_special_conversions():
    assert get_base_concentration(10, '%') == (0.1, "Mass/Vol (g/mL)")
    assert get_base_concentration(50, 'X') == (50.0, "X")

def test_unknown_unit():
    with pytest.raises(ValueError):
        get_base_concentration(1, 'unknown_unit')