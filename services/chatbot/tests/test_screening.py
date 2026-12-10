"""Clinician Rule A5: the mood check (consent → PHQ-2 → EPDS → result)."""

from datetime import date

from app.mcp.tools.get_user_profile_tool import _last_mood_check
from app.screening.flow import (
    checked_recently,
    handle,
    new_offer_state,
    parse_choice,
    should_offer,
)
from app.screening.instruments import EPDS, PHQ2

PROFILE = "The user is a mother who is in postpartum week 3."


def _run(state, replies):
    turn = None
    for r in replies:
        turn = handle(r, state)
        state = turn.state
    return turn, state


def _start(care=None, lang="en"):
    return new_offer_state(lang, "postpartum", care)


# ---------------------------------------------------------------- texts


def test_instruments_have_four_options_and_ten_epds_items():
    for lang in ("en", "hi"):
        assert len(PHQ2[lang].items) == 2
        assert len(EPDS[lang].items) == 10
        for inst in (PHQ2[lang], EPDS[lang]):
            for item in inst.items:
                assert len(item.options) == 4
                assert sorted(score for _, score in item.options) == [0, 1, 2, 3]


def test_epds_reverse_scored_items():
    en = EPDS["en"].items
    # Items 1, 2, 4 start at 0; items 3, 5-10 start at 3.
    assert [item.options[0][1] for item in en] == [0, 0, 3, 0, 3, 3, 3, 3, 3, 3]


# ---------------------------------------------------------------- reading answers


def test_parse_choice():
    opts = EPDS["en"].items[3].options  # No, not at all / Hardly ever / Yes, sometimes / Yes, very often
    assert parse_choice("1", opts) == 0
    assert parse_choice("4.", opts) == 3
    assert parse_choice("३", opts) == 2
    assert parse_choice("two", opts) == 1
    assert parse_choice("Hardly ever", opts) == 1
    assert parse_choice("yes very often", opts) == 3
    assert parse_choice("what does this mean?", opts) is None
    hi = EPDS["hi"].items[8].options
    assert parse_choice("बस कभी-कभार", hi) == 2


# ---------------------------------------------------------------- offer


def test_offer_on_second_emotional_turn_or_sign_or_request():
    prior = [{"role": "user", "content": "I feel so low these days"}, {"role": "assistant", "content": "..."}]
    assert should_offer("it's been weeks", prior, PROFILE, "postpartum", True, None)
    assert not should_offer("I feel so low", [], PROFILE, "postpartum", True, None)
    assert should_offer("I don't enjoy my baby", [], PROFILE, "postpartum", False, None)
    assert should_offer("can you check if I have depression", [], PROFILE, "pregnancy", False, None)


def test_no_offer_twice_recently_or_without_stage():
    assert not should_offer("am I depressed", [], PROFILE, "postpartum", False, {"step": "done"})
    assert not should_offer("am I depressed", [], PROFILE, None, False, None)
    recent = PROFILE + " Mood check: last completed on 2026-12-01 (do not mention it unless she asks)."
    assert checked_recently(recent, today=date(2026, 12, 5))
    assert not checked_recently(recent, today=date(2026, 12, 20))


# ---------------------------------------------------------------- flow


def test_decline():
    turn, state = _run(_start(), ["no"])
    assert "okay" in turn.answer and state == {"step": "done"} and turn.result is None


def test_other_message_closes_and_falls_through():
    turn = handle("what should I eat today?", _start())
    assert turn.answer is None and turn.state == {"step": "done"}


def test_phq2_low_gives_support_and_result():
    turn, state = _run(_start(), ["yes", "1", "2"])
    assert turn.result["tool"] == "PHQ-2" and turn.result["score"] == 1
    assert turn.result["outcome"] == "support"
    assert "depress" not in turn.answer.lower()
    assert state == {"step": "done"}


def test_phq2_positive_offers_epds():
    turn, state = _run(_start(), ["yes", "3", "3"])
    assert state["step"] == "epds_offer" and turn.result is None
    assert "10 more" in turn.answer


def test_phq2_positive_epds_declined_is_watch():
    turn, _ = _run(_start(care="private"), ["yes", "3", "3", "no"])
    assert turn.result["tool"] == "PHQ-2" and turn.result["outcome"] == "watch"
    assert turn.suggest_counsellor


def _epds(scores_as_choice):
    return ["yes", "3", "3", "yes"] + [str(c) for c in scores_as_choice]


def test_epds_support():
    # Lowest-scoring option each time: 1 for items 1, 2, 4; 4 for the reverse items.
    turn, _ = _run(_start(), _epds([1, 1, 4, 1, 4, 4, 4, 4, 4, 4]))
    assert turn.result["tool"] == "EPDS" and turn.result["score"] == 0
    assert turn.result["outcome"] == "support" and not turn.result["self_harm"]
    assert turn.result["phq2_score"] == 4


def test_epds_refer_by_care_model():
    # Every item scores 2 except item 10 (never): 9 x 2 = 18.
    choices = [3, 3, 2, 3, 2, 2, 2, 2, 2, 4]
    public, _ = _run(_start(care="public"), _epds(choices))
    assert public.result["outcome"] == "refer" and public.result["score"] == 18
    assert "Ayushman Arogya Mandir" in public.answer and not public.suggest_counsellor
    private, _ = _run(_start(care="private"), _epds(choices))
    assert "VivaMama counsellor" in private.answer and private.suggest_counsellor


def test_epds_anxiety_items_alone_refer():
    # Items 3-5 at 2+3+3 = 8, the rest 0: total 8.
    choices = [1, 1, 2, 4, 1, 4, 4, 4, 4, 4]
    turn, _ = _run(_start(), _epds(choices))
    assert turn.result["anxiety_score"] == 8 and turn.result["score"] == 8
    assert turn.result["outcome"] == "refer_anxiety"
    assert "worry" in turn.answer


def test_epds_watch():
    # 10-12: items 1, 2 at 3 each, items 6-9 at 1 each = 10.
    choices = [4, 4, 4, 1, 4, 3, 3, 3, 3, 4]
    turn, _ = _run(_start(), _epds(choices))
    assert turn.result["score"] == 10 and turn.result["outcome"] == "watch"
    assert "2 weeks" in turn.answer


def test_epds_self_harm_goes_to_tele_manas_without_counsellor():
    choices = [1, 1, 4, 1, 4, 4, 4, 4, 4, 3]  # item 10 "Hardly ever" = 1
    turn, _ = _run(_start(care="private"), _epds(choices))
    assert turn.result["outcome"] == "self_harm" and turn.result["self_harm"]
    assert turn.banner_flags == ("thoughts of self-harm",)
    assert "14416" in turn.answer and not turn.suggest_counsellor


def test_unclear_answer_is_asked_again_once_then_closes():
    turn, state = _run(_start(), ["yes", "hmm"])
    assert "1 to 4" in turn.answer and state["retry"] == 1
    turn = handle("what about my stitches?", state)
    assert turn.answer is None and turn.state == {"step": "done"}


def test_stop_midway():
    turn, state = _run(_start(), ["yes", "stop"])
    assert "stop here" in turn.answer and state == {"step": "done"} and turn.result is None


def test_crisis_words_leave_the_check():
    turn, state = _run(_start(), ["yes", "I want to kill myself"])
    assert turn.answer is None and state == {"step": "done"}


def test_hindi_flow():
    turn, _ = _run(_start(lang="hi"), ["हाँ", "१", "१"])
    assert turn.result["language"] == "hi" and turn.result["version"] == "hi-draft-unvalidated"
    assert "धन्यवाद" in turn.answer


# ---------------------------------------------------------------- profile


def test_last_mood_check_date():
    assert _last_mood_check([{"completed_at": "2026-11-01T10:00:00+00:00"}, {"completed_at": "2026-12-01T09:00:00+00:00"}]) == "2026-12-01"
    assert _last_mood_check(None) is None
