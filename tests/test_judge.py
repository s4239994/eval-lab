import pytest

from evallab.dataset import build_inputs
from evallab.judge import JUDGE_PROMPTS, build_user, parse, run_judge, system_prompt
from evallab.providers import FakeProvider, get_provider


@pytest.mark.parametrize("raw,verdict", [
    ("Critique: Finds the cause.\nVerdict: PASS", "pass"),
    ("Critique: misses it\nVerdict: FAIL", "fail"),
    ("**Critique:** vague.\n**Verdict:** FAIL", "fail"),
    ("critique - ok\nverdict pass", "pass"),
    ("Critique: x\nVerdict: [PASS]", "pass"),
    ("The answer is fine overall.\n\nPASS", "pass"),
    ("Critique: first I thought PASS but\nVerdict: FAIL", "fail"),
    ("I am not sure what to say.", None),
])
def test_parse_variants(raw, verdict):
    assert parse(raw)[1] == verdict


def test_parse_extracts_critique():
    crit, v = parse("Critique: It blames CORS but the server returned 500.\nVerdict: FAIL")
    assert crit == "It blames CORS but the server returned 500."
    assert v == "fail"


def test_reference_only_in_j3():
    t = {**build_inputs()[0], "output": "x"}
    assert "<reference_root_cause>" not in build_user(t, JUDGE_PROMPTS["j2"]["reference"])
    assert "<reference_root_cause>" in build_user(t, JUDGE_PROMPTS["j3"]["reference"])


def test_j3_includes_fewshot_from_labels():
    rows = build_inputs()[:6]
    train = [{**r, "output": f"answer {i}"} for i, r in enumerate(rows)]
    labels_v = {train[0]["id"]: {"verdict": "fail", "note": "Misses the venv."},
                train[1]["id"]: {"verdict": "pass", "note": "Nails it."}}
    sp = system_prompt("j3", train, labels_v)
    assert "Misses the venv." in sp and "Nails it." in sp
    assert "Verdict: FAIL" in sp


def test_run_judge_with_fake_provider(tmp_path):
    rows = build_inputs()[:5]
    traces = [{**r, "output": ("Run `fix`" if i % 2 else "No idea."), "version": "v1"} for i, r in enumerate(rows)]
    run = run_judge(FakeProvider(), traces, "j2", "v1", d=tmp_path, log=lambda *_: None)
    verdicts = [run["results"][t["id"]]["verdict"] for t in traces]
    assert verdicts == ["fail", "pass", "fail", "pass", "fail"]
    assert (tmp_path / "judge" / "v1_j2_fake.json").exists()
    # resumable: second run makes no new calls
    class Boom(FakeProvider):
        def complete(self, *a, **k):
            raise AssertionError("should not be called")
    run_judge(Boom(), traces, "j2", "v1", d=tmp_path, log=lambda *_: None)


def test_get_provider():
    assert get_provider("fake").name == "fake"
    with pytest.raises(ValueError):
        get_provider("nope")


def test_checklist_verdict_is_computed_in_code():
    from evallab.judge import parse_checklist

    checks = JUDGE_PROMPTS["j4"]["checklist"]
    raw = ("Root cause: It names the missing lock file. YES\n"
           "**Fix:** Suggests a flag that does not exist. NO\n"
           "Safe: No risky advice. YES\nVerdict: PASS")
    found, v = parse_checklist(raw, checks)
    assert found == {"root cause": True, "fix": False, "safe": True}
    assert v == "fail"  # the model said PASS, the checks say otherwise
    assert parse_checklist("Root cause: yes\nVerdict: PASS", checks)[1] is None
