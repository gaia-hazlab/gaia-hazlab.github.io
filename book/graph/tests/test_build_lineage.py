"""Tests for build_lineage.py validation. No network: run with `python3 -m pytest book/graph/tests`."""
import copy
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import build_lineage as bl  # noqa: E402

PIN = "https://github.com/gaia-hazlab/gwl-space-time-smooth/blob/29ab772ce8f88b70fdd73d99dfa7d865ced6ed2f/"
SENSOR = {
    "geometry": "swath", "measures": "TB", "support": "~40 km", "posting": "9 km",
    "sampling": "2-3 d", "depth": "~0-5 cm", "accuracy": "0.04", "native_sigma": "none (flags only)",
    "uncertainty": ["vegetation"], "refs": ["r-doc"],
}
METHOD = {
    "class": "assimilation", "algorithm": "EnKF", "code": {"url": None, "open": False},
    "docs": ["r-doc"], "native_sigma": "none", "posting": "9 km",
}


def check(data):
    return bl.validate(bl.with_code_refs(bl.normalise(data)))


@pytest.fixture
def minimal():
    """raw -> product -> gaia group, a field fed by the twin, and a hazard it drives."""
    return {
        "orgs": [],
        "refs": [
            {"id": "r-doc", "url": "https://example.org/doc", "expect": ["x"]},
            {"id": "r-twin", "url": PIN + "src/models/soil_state_enkf.py", "expect": ["x"]},
        ],
        "nodes": [
            {"id": "sensor", "kind": "raw", "label": "S", "archive": "A", "ref": "r-doc", "sensor": dict(SENSOR)},
            {"id": "prod", "kind": "product", "label": "P", "method": copy.deepcopy(METHOD)},
            {"id": "smap", "kind": "gaia", "label": "smap"},
            {"id": "sm", "kind": "field", "label": "SM",
             "field": {"quantity": "theta", "grid": "90 m", "native_sigma": "spread", "code": "x"}},
            {"id": "slide", "kind": "hazard", "label": "Landslides",
             "hazard": {"trigger": "rainfall", "scope": "shallow"}},
        ],
        "edges": [
            ["sensor", "prod", "retrieval", "docs", "r-doc"],
            ["prod", "smap", "clip", "code"],
            {"from": "prod", "to": "sm", "p": "EnSRF", "ev": "twin", "ref": "r-twin",
             "uclass": "assimilation", "reader": "twin:src/data/fetch_smap.py"},
            {"from": "sm", "to": "slide", "p": "pore pressure", "ev": "prior", "attr": "H"},
        ],
        "gaps": [],
    }


def test_current_yaml_validates():
    data = bl.with_code_refs(bl.normalise(bl.load()))
    assert bl.validate(data) == []


def test_current_yaml_page_edges_unchanged():
    """The page still gets [from, to, processing, evidence, ref], extras last."""
    data = bl.with_code_refs(bl.normalise(bl.load()))
    for e in bl.page_edges(data["edges"]):
        assert len(e) in (5, 6) and isinstance(e[2], str) and isinstance(e[3], str)
        assert len(e) == 5 or isinstance(e[5], dict)


def test_list_edge_with_trailing_mapping():
    e = bl.normalise({"edges": [["a", "b", "clip", "code", {"uclass": "clip"}],
                                ["a", "b", "x", "docs", "r", {"uclass": "retrieval", "region": "West"}]]})["edges"]
    assert e[0] == {"from": "a", "to": "b", "p": "clip", "ev": "code", "uclass": "clip"}
    assert e[1]["ref"] == "r" and e[1]["region"] == "West"


def test_shared_roots_honours_overlaps(minimal):
    minimal["nodes"].append({"id": "gauge", "kind": "raw", "label": "G", "archive": "A", "ref": "r-doc",
                             "sensor": dict(SENSOR), "overlaps": ["sensor"]})
    minimal["nodes"].append({"id": "p2", "kind": "product", "label": "P2", "method": copy.deepcopy(METHOD)})
    minimal["edges"].append(["gauge", "p2", "x", "docs", "r-doc"])
    data = bl.normalise(minimal)
    assert bl.shared_roots(data, "prod", "p2") == {"sensor", "gauge"}
    minimal["nodes"][-2]["overlaps"] = ["prod"]
    assert any("overlaps links raw nodes only" in e for e in check(minimal))


def test_minimal_new_blocks_validate(minimal):
    assert check(minimal) == []
    assert bl.warnings(bl.normalise(minimal)) == []


def test_mapping_edge_extras_reach_page(minimal):
    edges = bl.page_edges(bl.with_code_refs(bl.normalise(minimal))["edges"])
    assert edges[2][:5] == ["prod", "sm", "EnSRF", "twin", "r-twin"]
    assert edges[2][5] == {"uclass": "assimilation", "reader": "twin:src/data/fetch_smap.py"}


def test_field_edge_must_be_twin_or_planned(minimal):
    minimal["edges"][2]["ev"] = "docs"
    assert any("twin or planned" in e for e in check(minimal))


def test_field_needs_twin_input_or_planned(minimal):
    minimal["edges"][2]["ev"] = "planned"
    assert any("needs a twin input" in e for e in check(minimal))
    minimal["nodes"][3]["status"] = "planned"
    assert check(minimal) == []


def test_twin_edge_needs_pinned_ref(minimal):
    minimal["refs"][1]["url"] = "https://github.com/gaia-hazlab/gwl-space-time-smooth/blob/main/src/x.py"
    assert any("pinned commit" in e for e in check(minimal))


def test_unknown_card_ref(minimal):
    minimal["nodes"][0]["sensor"]["refs"] = ["nope"]
    minimal["nodes"][1]["method"]["docs"] = ["nope2"]
    errs = check(minimal)
    assert any("unknown ref nope" in e for e in errs) and any("unknown ref nope2" in e for e in errs)


def test_sensor_field_missing_but_unknown_allowed(minimal):
    minimal["nodes"][0]["sensor"]["depth"] = "unknown"
    assert check(minimal) == []
    del minimal["nodes"][0]["sensor"]["depth"]
    assert any("sensor.depth missing" in e for e in check(minimal))


def test_bad_geometry_class_uclass_reader(minimal):
    minimal["nodes"][0]["sensor"]["geometry"] = "blob"
    minimal["nodes"][1]["method"]["class"] = "magic"
    errs = check(minimal)
    assert any("sensor.geometry" in e for e in errs) and any("method.class" in e for e in errs)
    m = copy.deepcopy(minimal)
    m["nodes"][0]["sensor"]["geometry"] = "swath"
    m["nodes"][1]["method"]["class"] = "assimilation"
    m["edges"][2]["uclass"] = "teleport"
    m["edges"][2]["reader"] = "somewhere"
    errs = check(m)
    assert any("uclass must be" in e for e in errs) and any("reader is" in e for e in errs)


def test_unknown_edge_key(minimal):
    minimal["edges"][2]["evidence"] = "twin"
    assert any("unknown keys" in e for e in check(minimal))


def test_block_on_wrong_kind_and_field_block_required(minimal):
    minimal["nodes"][1]["sensor"] = dict(SENSOR)
    del minimal["nodes"][3]["field"]
    del minimal["nodes"][4]["hazard"]
    errs = check(minimal)
    assert any("sensor block belongs on raw" in e for e in errs)
    assert any("need a field block" in e for e in errs)
    assert any("need a hazard block" in e for e in errs)


def test_hazard_edge_needs_attr_and_prior(minimal):
    minimal["edges"][3]["attr"] = "X"
    assert any("attr H, M or L" in e for e in check(minimal))
    minimal["edges"][3]["attr"] = "H"
    minimal["edges"][3]["ev"] = "docs"
    assert any("prior or planned" in e for e in check(minimal))


def test_prior_and_attr_only_into_hazards(minimal):
    minimal["edges"][2]["attr"] = "H"
    assert any("attr is only for edges into hazards" in e for e in check(minimal))


def test_hazard_source_kinds(minimal):
    minimal["edges"].append({"from": "smap", "to": "slide", "p": "x", "ev": "prior", "attr": "L"})
    assert any("hazards take fields" in e for e in check(minimal))


def test_missing_sensor_is_warning_not_error(minimal):
    del minimal["nodes"][0]["sensor"]
    assert check(minimal) == []
    assert bl.warnings(bl.normalise(minimal)) == ["sensor: raw node without a sensor card"]


def test_strict_cli_lists_cards():
    assert bl.main(["--check"]) == 0
    data = bl.normalise(bl.load())
    raw = {n["id"] for n in data["nodes"] if n["kind"] == "raw" and "sensor" not in n}
    assert {w.split(":")[0] for w in bl.warnings(data)} == raw
