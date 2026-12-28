import json

import pytest

from docs import fill

RATE = {"value": 0.9302, "num": 680, "den": 731, "low": 0.8975, "high": 0.9572, "exact": False, "few": None}


@pytest.fixture
def made(tmp_path):
    tables = tmp_path / "tables"
    tables.mkdir()
    data = {"columns": ["System", "What", "Fields accepted (present)"],
            "rows": [["Patram, one pass, accept all", "printed fields", "99.7%"],
                     ["Bahi (Patram + checks)", "printed fields", RATE],
                     ["Bahi (Patram + checks)", "item tables", RATE]]}
    (tables / "trust.json").write_text(json.dumps(data))
    (tables / "trust.md").write_text(
        "### Title\n\n| System | What | Fields accepted (present) |\n|---|---|---|\n"
        "| Patram, one pass, accept all | printed fields | 99.7% |\n"
        "| Bahi (Patram + checks) | printed fields | 93.0% [89.8, 95.7] |\n\n- A note.\n")
    (tables / "summary.json").write_text(json.dumps({"split": "test", "freeze": {"state": "matches"}}))
    (tmp_path / "perf").mkdir()
    (tmp_path / "perf" / "cost.json").write_text(json.dumps({"measured": [{"model_id": "a.b", "total_inr": 12.3456}]}))
    return tmp_path


def run(made, text, *flags):
    doc = made / "README.md"
    doc.write_text(text)
    code = fill.main([str(doc), "--tables", str(made / "tables"), "--results", str(made), *flags])
    return code, doc.read_text()


TEXT = ('Accepted <!--n: trust/bahi:printed_fields/fields_accepted-->TBD<!--/n-->, cost '
        '<!--n: perf/cost.json#measured/model_id=a.b/total_inr fmt=.2f-->TBD<!--/n-->.\n'
        '<!-- table: trust cols="System;Fields accepted (present)" rows="patram_one_pass_accept_all" -->\n'
        'TBD\n<!-- /table -->\n')


def test_fills_then_is_up_to_date(made):
    assert run(made, TEXT, "--check")[0] == 1
    code, out = run(made, TEXT)
    assert code == 0
    assert "-->93.0%<!--" in out and "-->12.35<!--" in out
    assert "| Patram, one pass, accept all | 99.7% |\n\n- A note.\n<!-- /table -->" in out
    assert "Bahi" not in out
    assert run(made, out) == (0, out)
    assert run(made, out, "--check")[0] == 0
    assert run(made, out.replace("93.0%", "99.9%"), "--check")[0] == 1


@pytest.mark.parametrize("marker", ["trust/bahi/fields_accepted",          # two rows are Bahi's
                                    "trust/bahi:printed_fields/no_such",
                                    "absent/bahi/fields_accepted",
                                    "perf/cost.json#measured/model_id=zzz/total_inr"])
def test_a_failure_names_the_marker_and_writes_nothing(made, capsys, marker):
    text = f"x <!--n: {marker}-->1<!--/n-->\n"
    assert run(made, text) == (1, text)
    assert marker in capsys.readouterr().err
    code, out = run(made, text, "--partial")
    assert code == 1 and "-->TBD<!--" in out


@pytest.mark.parametrize("summary", [{"split": "dev", "freeze": {"state": "matches"}},
                                     {"split": "test", "freeze": {"state": "missing"}}])
def test_only_frozen_test_tables_are_written(made, summary):
    (made / "tables" / "summary.json").write_text(json.dumps(summary))
    assert run(made, TEXT) == (1, TEXT)
    assert run(made, TEXT, "--stdout") == (0, TEXT)


def test_only_tables_of_test_sets_may_be_published(tmp_path):
    def reasons(split):
        folder = tmp_path / split
        folder.mkdir()
        (folder / "summary.json").write_text(json.dumps({"split": split, "freeze": {"state": "matches"}}))
        sources = fill.Sources(tmp_path, tmp_path)
        sources.used.add(folder)
        return fill.not_publishable(sources)
    assert not any(reasons(s) for s in ("test", "test2", "photo"))
    assert all(reasons(s) for s in ("dev", "practice", "another"))
