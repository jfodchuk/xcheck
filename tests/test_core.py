from xcheck import Rule, Verdict, constant_sources, reconcile


def run(values, rules):
    return reconcile(constant_sources(values), [Rule(*r) for r in rules])


def test_all_agree_is_consistent():
    r = run({"a": 100.0, "b": 100.0, "c": 100.4},
            [("a", "b", 1.0, "a~b"), ("a", "c", 1.0, "a~c")])
    assert r.verdict is Verdict.CONSISTENT
    assert r.exit_code() == 0


def test_drift_past_threshold_is_diverged():
    r = run({"chain": 309.47, "counter": 250.10},
            [("chain", "counter", 5.0, "chain vs counter")])
    assert r.verdict is Verdict.DIVERGED
    assert r.exit_code() == 1
    assert r.comparisons[0].drift == 309.47 - 250.10


def test_silent_source_is_incomplete_not_consistent():
    # a and b agree perfectly, but c is silent -> the whole thing is INCOMPLETE
    r = run({"a": 50.0, "b": 50.0, "c": None},
            [("a", "b", 1.0, "a~b"), ("a", "c", 1.0, "a~c")])
    assert r.verdict is Verdict.INCOMPLETE
    assert r.exit_code() == 2


def test_unknown_source_reference_is_incomplete():
    r = run({"a": 1.0}, [("a", "ghost", 0.0, "a~ghost")])
    assert r.verdict is Verdict.INCOMPLETE


def test_diverged_outranks_incomplete():
    r = run({"a": 100.0, "b": 0.0, "c": None},
            [("a", "b", 1.0, "diverge"), ("a", "c", 1.0, "silent")])
    assert r.verdict is Verdict.DIVERGED  # the actionable disagreement wins


def test_exactly_on_threshold_is_consistent():
    r = run({"a": 0.0, "b": 5.0}, [("a", "b", 5.0, "edge")])
    assert r.verdict is Verdict.CONSISTENT  # ">" threshold, not ">="


def test_exception_in_fetch_is_captured_as_silent():
    from xcheck import Source

    def boom():
        raise RuntimeError("rpc down")

    r = reconcile([Source("a", lambda: 1.0), Source("rpc", boom)],
                  [Rule("a", "rpc", 0.0, "a~rpc")])
    assert r.verdict is Verdict.INCOMPLETE
    assert "rpc down" in r.readings["rpc"].error
