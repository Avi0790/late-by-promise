"""One recommendation, everywhere. These tests read the finished files the way a reader does."""

import re

import pytest

from build import DOCS, load
from db import ROOT
from registry import BENCHMARK, CANDIDATE, CURRENT, MODEL_ALONE, RECOMMENDED, ROLES, RULES, STORED

TEXTS = ["README.md", *(f"docs/{d}.md" for d in DOCS)]


def test_each_single_role_has_one_rule():
    for role in ("current", "recommended", "model_candidate", "model_alone", "benchmark"):
        assert [r["role"] for r in RULES.values()].count(role) == 1
    assert {r["role"] for r in RULES.values()} <= ROLES.keys()
    assert len({CURRENT, RECOMMENDED, CANDIDATE, MODEL_ALONE, BENCHMARK}) == 5


def test_the_three_stages_of_the_choice_are_told_apart():
    p = load("policy")
    for file in ("README.md", "docs/executive-memo.md"):
        text = (ROOT / file).read_text()
        assert f"+{p['settings']['added_days']} days" in text and f"+{p['pilot_added_days']} days" in text and "Pending" in text


def test_what_we_recommend_can_be_computed_at_checkout():
    assert RULES[RECOMMENDED]["checkout_safe"] and RULES[CANDIDATE]["checkout_safe"]


def test_results_and_register_know_the_same_rules():
    for table in load("policy")["tables"].values():
        assert [r["key"] for r in table] == list(RULES)
        assert all(r["role"] == RULES[r["key"]]["role"] for r in table)


def test_page_data_uses_the_register():
    page = (ROOT / "site/index.html").read_text()
    assert f'"recommended":"{RECOMMENDED}","candidate":"{CANDIDATE}"' in page
    assert all(f"{k}__late" in load("cube")["fields"] for k in STORED)


def test_simulator_starts_with_the_recommended_rule():
    page = (ROOT / "site/index.html").read_text()
    row = {r["key"]: r for r in load("policy")["tables"]["all"]}
    start = re.search(r'"sim":\{"defaults":\{(.*?)\}', page).group(1)
    assert f'"policy_late":{round(row[RECOMMENDED]["late"], 5)}' in start and f'"baseline_late":{round(row[CURRENT]["late"], 5)}' in start
    assert f'"implementation_cost":{RULES[RECOMMENDED]["build_cost"]}' in start


@pytest.mark.parametrize("file", ["README.md", "docs/executive-memo.md"])
def test_leading_texts_name_the_recommended_rule_and_its_result(file):
    text, row = (ROOT / file).read_text(), {r["key"]: r for r in load("policy")["tables"]["all"]}
    assert RULES[RECOMMENDED]["name"] in text
    assert f"{100 * row[RECOMMENDED]['late']:.1f}%" in text


@pytest.mark.parametrize("file", TEXTS)
def test_no_text_recommends_another_rule(file):
    """A sentence that recommends or pilots something may not name a rule with another role."""
    others = [r["name"] for k, r in RULES.items() if r["role"] not in ("recommended", "model_candidate", "current")]
    for line in re.split(r"(?<=[.!?])\s|\n", (ROOT / file).read_text()):
        if re.search(r"\b(recommended for a pilot|i recommend|decision needed|pilot of)\b", line, re.I) and "|" not in line:
            assert not [n for n in others if n.lower() in line.lower()], line


@pytest.mark.parametrize("file", [*TEXTS, "site/index.html"])
def test_retired_claims_do_not_come_back(file):
    if file == "docs/claims-audit.md":
        return  # it quotes the old wording in its list of corrections
    text = (ROOT / file).read_text()
    for old in ("cuts late orders by 34%", "beats every simple rule on pinball", "production-ready model"):
        assert old not in text
    # Versions 1 and 2 may be quoted only as history
    for m in re.finditer(r"1\.9 (fewer )?days|by a third", text):
        near = text[max(0, m.start() - 160): m.end() + 160]
        assert re.search(r"[Vv]ersion|\| 1 \||\| 2 \||earlier|Affected", near), near


@pytest.mark.parametrize("file", [*TEXTS, "site/index.html"])
def test_no_text_says_parcels_get_faster(file):
    text = re.sub(r"<script>.*?</script>", "", (ROOT / file).read_text(), flags=re.S)
    for line in re.split(r"(?<=[.!?])\s|\n", text):
        if re.search(r"(faster|sooner|quicker)[^.]*\b(deliver|parcel|arriv)|\b(deliver|parcel|arriv)\w*[^.]*(faster|sooner|quicker)", line, re.I):
            assert re.search(r"\bnot\b|\bneither\b|\bfalse\b|\bnever\b|local parcels|only|wording", line, re.I), line
