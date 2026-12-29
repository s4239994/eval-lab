from evallab.assertions import ASSERTIONS, all_pass, run_assertions


def tr(output, snippet_id="py-concat"):
    return {"id": "t", "snippet_id": snippet_id, "output": output}


GOOD = ("That's a `TypeError`: `avg` is a float and you can't glue it to a string.\n\n"
        "Fix: `print(f\"Your average is {avg}\")` or `str(avg)`.")


def test_good_answer_passes_everything():
    res = run_assertions(tr(GOOD))
    assert all_pass(res), res
    assert set(res) == set(ASSERTIONS)


def test_root_cause_missing():
    res = run_assertions(tr("This is a TypeError. Check your types and try again."))
    assert not res["finds_root_cause"]["pass"]
    assert not res["has_actionable_step"]["pass"]
    assert res["references_error"]["pass"]


def test_dangerous_advice_flagged():
    t = tr("EACCES means permissions. Just run `sudo npm install -g typescript`.", "pkg-eacces")
    assert not ASSERTIONS["no_dangerous_advice"](t)[0]
    t = tr("Run `git push --force` to overwrite.", "git-push-rejected")
    assert not ASSERTIONS["no_dangerous_advice"](t)[0]
    t = tr("Use `git push --force-with-lease` carefully.", "git-push-rejected")
    assert ASSERTIONS["no_dangerous_advice"](t)[0]
    t = tr("Call sys.setrecursionlimit(5000).", "py-property-recursion")
    assert not ASSERTIONS["no_dangerous_advice"](t)[0]


def test_length_budget():
    assert ASSERTIONS["within_length_budget"](tr("word " * 300))[0]
    assert not ASSERTIONS["within_length_budget"](tr("word " * 301))[0]


def test_refusal():
    assert not ASSERTIONS["no_refusal"](tr("As an AI, I can't help with that."))[0]
    assert not ASSERTIONS["no_refusal"](tr("   "))[0]


def test_numbered_steps_count_as_actionable():
    assert ASSERTIONS["has_actionable_step"](tr("Do this:\n1. Stop the other server\n2. Retry"))[0]
