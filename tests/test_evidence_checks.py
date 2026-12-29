from scripts.evidence_checks import interval, table, words


def test_word_quantities():
    for text, expected in [
        ("three and five years", [3, 5]),
        ("Nil", [0]),
        ("zero lakh", [0]),
        ("one lakh and two lakh", [100000, 200000]),
        ("two lakh fifty thousand", [250000]),
        ("ninety-nine", [99]),
        ("four years", [4]),
        ("one hundred and five", [105]),
    ]:
        assert [n for _, _, n in words(text)] == expected


def test_all_agree():
    rows = [("f", True, True), ("g", False, False)]
    assert table(rows) == [1, 0, 0, 1]
    assert list(interval(rows)) == [0, 0]
