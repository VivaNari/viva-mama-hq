"""Clinician Rule A6: feeding concerns without danger signs."""

from app.chains.feeding import feeding_note, is_feeding_concern

PP = "The user is a mother who is in postpartum week {w}."
PREG = "The user is a mother who is currently PREGNANT: she is in week {w} of pregnancy."
PUBLIC = ("public health facility", "PHC Rampur")
PRIVATE = ("private, with her own doctor", None)


def test_feeding_concerns():
    for q in [
        "Is my baby latching properly?",
        "how do I know my baby is getting enough milk",
        "my nipples hurt when I feed",
        "baby keeps crying after feeds",
        "mera doodh poora nahi aata",
        "मेरे बच्चे का दूध नहीं होता है पूरा।",
        "दूध कैसे पिलाएं",
    ]:
        assert is_feeding_concern(q), q
    for q in ["baby has a fever", "what should I eat", "when is the next vaccine"]:
        assert not is_feeding_concern(q), q


def test_newborn_gets_newborn_signs_and_routing_by_care():
    profile = PP.format(w=3) + " Her baby: Riya (girl), 14 days old."
    note = feeding_note("Is my baby latching properly?", profile, PUBLIC)
    assert "never score" in note
    assert "6 or more wet nappies" in note
    assert "2-3 days" in note
    assert "ASHA or ANM" in note
    assert "lactation expert" in feeding_note("is she latching well", profile, PRIVATE)


def test_older_baby_gets_older_signs():
    profile = PREG.format(w=24) + " Her baby: Kabir (boy), 9 months old."
    note = feeding_note("मेरे बच्चे का दूध नहीं होता है पूरा।", profile)
    assert note and "6 or more wet nappies" not in note and "steady weight gain" in note


def test_pregnant_without_a_baby_gets_no_note():
    assert feeding_note("how do I latch my baby", PREG.format(w=30)) is None


def test_postpartum_without_registered_child_uses_weeks():
    assert "6 or more wet nappies" in feeding_note("is my baby getting enough milk", PP.format(w=2))


def test_not_a_feeding_concern():
    assert feeding_note("baby has a rash", PP.format(w=3)) is None
