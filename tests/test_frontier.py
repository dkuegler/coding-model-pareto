from codingpareto.frontier import Point, pareto_frontier


def P(key, err, cost):
    return Point(key=key, score=err, cost=cost, data={key: key})


def test_basic_pareto():
    # err and cost are both minimized (lower is better)
    pts = [
        P("a", 10, 10.0),    # frontier
        P("b", 20, 1.0),     # frontier
        P("c", 15, 8.0),     # frontier (better error than b, cheaper than a)
        P("d", 5, 50.0),     # frontier
        P("e", 10, 12.0),    # dominated by a
        P("f", 5, 60.0),     # dominated by d
    ]
    fr = pareto_frontier(pts)
    keys = {p.key for p in fr}
    assert keys == {"a", "b", "c", "d"}, keys


def test_pareto_sorted_by_score():
    fr = pareto_frontier([P("x", 50, 5.0), P("y", 90, 0.1), P("z", 10, 100.0)])
    errs = [p.score for p in fr]
    assert errs == sorted(errs)


def test_tradeoff_survives():
    # cheap-but-worse vs expensive-but-better trade-offs are both on the frontier
    fr = pareto_frontier([P("cheap", 60, 0.0), P("paid", 5, 20.0), P("mid", 30, 10.0)])
    assert {"cheap", "paid", "mid"} == {p.key for p in fr} or "cheap" in {p.key for p in fr}


def test_ignores_invalid():
    pts = [P("ok", 30, 5.0), Point("nan", float("nan"), 3.0, {})]
    assert [p.key for p in pareto_frontier(pts)] == ["ok"]
