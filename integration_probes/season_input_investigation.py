"""Compatibility import for historical research scripts; single scanner owner in runner."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "runner"))
from season_investigation_core import (
    _inventory, compare_profiles, inspect_option_source, compare_option_sources,
    correlate, compare_source_inventory,
)
