"""9.11a: an English question gets an English answer; Hinglish stays Hinglish."""

from app.chains.chat_pipeline_mcp import build_script_directive


def test_english_question_gets_english():
    d = build_script_directive("What should I eat while breastfeeding? I'm vegetarian.")
    assert "ENGLISH" in d


def test_notes_do_not_change_the_language():
    d = build_script_directive("How do I avoid getting pregnant again?\n(TOPIC — contraception ... dal, sabzi)")
    assert "ENGLISH" in d


def test_hinglish_question_gets_hinglish():
    d = build_script_directive("mujhe kya khana chahiye")
    assert "Hinglish" in d and "ENGLISH" not in d


def test_devanagari_gets_hindi():
    assert "DEVANAGARI" in build_script_directive("मुझे क्या खाना चाहिए")


def test_accepted_offer_keeps_her_language():
    q = '"yes" — the user is accepting your previous offer to explain: diet. Reply in the language the user has been writing in.'
    assert "ENGLISH" not in build_script_directive(q)
