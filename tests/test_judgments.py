"""Synthetic CSV fixtures only. No study judgments."""

import csv
import json
import sys

import pytest

from scripts.score_judgments import ANSWER, KEY, STATUS, VALUE, agreement, main


@pytest.fixture
def synthetic_cli(tmp_path, monkeypatch, capsys):
    def write(name, fields, rows):
        path = tmp_path / name
        with path.open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        return str(path)

    def run(a=None, b=None, final=None, partial=False, key_change=None):
        key = []
        for i in range(1, 6):
            row = dict.fromkeys(KEY, "0")
            row.update(
                row_id=i,
                fact_id="fixture",
                chunk_id=str(i),
                split="dev",
                tier="audit" if i == 5 else "core",
                numeric_match_original=int(i < 3),
            )
            row[VALUE] = "12.5"
            key.append(row)
        if key_change:
            key[0].update(key_change)
        args = ["score_judgments", "--key", write("key.csv", ["row_id", *KEY], key)]
        for flag, data in [("--reader-a", a), ("--reader-b", b), ("--adjudicated", final)]:
            if data is not None:
                rows = [
                    dict(zip(["row_id", ANSWER, "value_stated", STATUS], row, strict=False))
                    for row in data
                ]
                args.extend(
                    [flag, write(flag + ".csv", ["row_id", ANSWER, "value_stated", STATUS], rows)]
                )
        if partial:
            args.append("--partial")
        monkeypatch.setattr(sys, "argv", args)
        main()
        return json.loads(capsys.readouterr().out)

    return run


def test_complete_synthetic_readers_and_independent_adjudication(synthetic_cli):
    a = [
        (1, "yes", "12.50", "proposed"),
        (2, "yes", "12.5"),
        (3, "yes", "12"),
        (4, "no"),
        (5, "unsure"),
    ]
    b = [(5, "no"), (4, "no"), (3, "no"), (2, "no"), (1, "yes", "12.5")]
    report = synthetic_cli(
        a, b, [(1, "no"), (2, "yes", "12.5"), (3, "yes", "12.5"), (4, "no"), (5, "no")]
    )
    stats = report["agreement"]
    assert stats["n"] == 4 and stats["excluded_unsure"] == 1
    assert stats["raw"] == 0.75 and stats["cohen_kappa"] == 0.5
    assert stats["positive"] == pytest.approx(2 / 3)
    assert stats["negative"] == 0.8
    tiers = report["adjudicated_by_tier"]
    assert tiers["core"]["checks"]["digits"] == {
        "tp": 1,
        "tn": 1,
        "fp": 1,
        "fn": 1,
        "precision": 0.5,
        "recall": 0.5,
    }
    assert tiers["audit"]["n"] == 1
    assert tiers["audit"]["checks"]["reference"]["recall"] is None


def test_blank_synthetic_template(synthetic_cli):
    blank = [(i, "") for i in range(1, 6)]
    report = synthetic_cli(blank, blank)
    assert report["agreement"] == report["adjudicated_by_tier"] == "not available"


@pytest.mark.parametrize("rows", [[(1, "no")], [(1, "no"), (2, ""), (3, ""), (4, ""), (5, "")]])
def test_incomplete_requires_partial(synthetic_cli, rows):
    with pytest.raises(SystemExit) as error:
        synthetic_cli(final=rows)
    assert error.value.code == 2
    report = synthetic_cli(rows, [(2, "no")], [(1, "no"), (5, "unsure")], partial=True)
    assert report["agreement"]["raw"] is None
    assert report["adjudicated_by_tier"]["core"]["missing"] == 3
    assert report["adjudicated_by_tier"]["audit"]["unsure"] == 1


@pytest.mark.parametrize(
    "rows",
    [
        [(1, "no"), (1, "no")],
        [(6, "no")],
        [("", "no")],
        [(1, "maybe")],
        [(1, "yes")],
        [(1, "yes", "NaN")],
        [(1, "no", "", "invalid")],
        [(1, "", "10")],
    ],
)
def test_partial_still_validates(synthetic_cli, rows):
    with pytest.raises(SystemExit) as error:
        synthetic_cli(final=rows, partial=True)
    assert error.value.code == 2


@pytest.mark.parametrize(
    "change",
    [{"row_id": 2}, {"tier": "other"}, {VALUE: "x"}, {"curated_reference": "2"}, {"chunk_id": "2"}],
)
def test_invalid_synthetic_key(synthetic_cli, change):
    with pytest.raises(SystemExit) as error:
        synthetic_cli(key_change=change)
    assert error.value.code == 2


def test_constant_negative_has_undefined_kappa():
    stats = agreement({"1": False}, {"1": False})
    assert stats["negative"] == 1
    assert stats["positive"] is stats["cohen_kappa"] is None
