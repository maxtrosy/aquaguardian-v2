import importlib.util
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "normalize_production_pond_ids.py"
spec = importlib.util.spec_from_file_location("normalize_production_pond_ids", SCRIPT_PATH)
normalize_script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(normalize_script)


def test_id_map_contains_expected_legacy_pond_ids():
    assert normalize_script.ID_MAP == {
        "finca-pond-001": "pond-004",
        "finca-pond-002": "pond-005",
        "tech-pond-001": "pond-006",
    }


def test_quote_identifier_escapes_double_quotes():
    assert normalize_script.quote_identifier("ponds") == '"ponds"'
    assert normalize_script.quote_identifier('weird"name') == '"weird""name"'


def test_parse_args_requires_single_mode():
    assert normalize_script.parse_args(["--dry-run"]).dry_run is True
    assert normalize_script.parse_args(["--apply"]).apply is True
