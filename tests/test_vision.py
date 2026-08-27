from codingpareto.vision import _parse_answers


def test_parse_answers():
    text = ("Q1\tYES\tscatter\nQ2\tYES\tred frontier\n"
            "Q3 NO something\nQ4\tYES\nQ5\tno (lowercase)\nQ6\tYES labels")
    a = _parse_answers(text)
    assert a["scatter"] == "YES"
    assert a["frontier"] == "YES"
    assert a["legend"] == "NO"
    assert a["log_cost"] == "YES"
    assert a["score"] == "NO"  # case-insensitive
    assert a["labels"] == "YES"


def test_parse_answers_missing_line():
    a = _parse_answers("Q1\tYES\nonly one answer")
    assert a["scatter"] == "YES"
    assert a["frontier"] is None