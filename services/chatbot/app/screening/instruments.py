"""
The two mood questionnaires of Clinician Rule A5, word for word.

PHQ-2: the first two items of the PHQ-9 (Kroenke, Spitzer & Williams). Free to use
without permission (phqscreeners.com). Past 2 weeks, each item 0-3, total 0-6.

EPDS: Edinburgh Postnatal Depression Scale (Cox, J.L., Holden, J.M. & Sagovsky, R.,
1987, British Journal of Psychiatry 150: 782-786). May be reproduced without permission
provided the wording is not changed and the source is cited. Past 7 days, 10 items,
each 0-3, total 0-30. Items 3, 5-10 are reverse-scored (the first option scores 3);
items 3-5 are the anxiety items (EPDS-3A).

HINDI: a DRAFT translation by the development team, NOT a validated version. It is to
be reviewed by the clinical team (Dr Harsha) before release; published validated Hindi
EPDS versions exist (AIIMS Bhopal 2026, postpartum; Joshi et al. 2020, antenatal) but
their wording was not available. Those studies found a lower Hindi cut-off (about 9);
the cut-offs are in `CUTOFFS` per language so the clinical team's decision is one edit.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

HINDI_VERSION = "hi-draft-unvalidated"
ENGLISH_VERSION = "en-original"


@dataclass(frozen=True)
class Item:
    text: str
    # Answer options in the order shown, each with its score.
    options: Tuple[Tuple[str, int], ...]


@dataclass(frozen=True)
class Instrument:
    name: str
    intro: str
    items: Tuple[Item, ...]


def _opts(labels: List[str], scores: List[int]) -> Tuple[Tuple[str, int], ...]:
    return tuple(zip(labels, scores))


_UP = [0, 1, 2, 3]
_DOWN = [3, 2, 1, 0]

# ---------------------------------------------------------------- PHQ-2

_PHQ_OPTS_EN = ["Not at all", "Several days", "More than half the days", "Nearly every day"]
_PHQ_OPTS_HI = ["बिल्कुल नहीं", "कुछ दिन", "आधे से ज़्यादा दिन", "लगभग हर दिन"]

PHQ2 = {
    "en": Instrument(
        "PHQ-2",
        "Over the last 2 weeks, how often have you been bothered by the following problem?",
        (
            Item("Little interest or pleasure in doing things", _opts(_PHQ_OPTS_EN, _UP)),
            Item("Feeling down, depressed, or hopeless", _opts(_PHQ_OPTS_EN, _UP)),
        ),
    ),
    "hi": Instrument(
        "PHQ-2",
        "पिछले 2 हफ़्तों में, नीचे दी गई परेशानी ने आपको कितनी बार परेशान किया है?",
        (
            Item("कामों में कम रुचि या कम खुशी महसूस होना", _opts(_PHQ_OPTS_HI, _UP)),
            Item("मन उदास रहना, निराश महसूस करना या कोई उम्मीद न दिखना", _opts(_PHQ_OPTS_HI, _UP)),
        ),
    ),
}

# ---------------------------------------------------------------- EPDS

EPDS = {
    "en": Instrument(
        "EPDS",
        "As you are pregnant or have recently had a baby, we would like to know how you are "
        "feeling. Please choose the answer that comes closest to how you have felt IN THE PAST "
        "7 DAYS, not just how you feel today.",
        (
            Item("I have been able to laugh and see the funny side of things",
                 _opts(["As much as I always could", "Not quite so much now",
                        "Definitely not so much now", "Not at all"], _UP)),
            Item("I have looked forward with enjoyment to things",
                 _opts(["As much as I ever did", "Rather less than I used to",
                        "Definitely less than I used to", "Hardly at all"], _UP)),
            Item("I have blamed myself unnecessarily when things went wrong",
                 _opts(["Yes, most of the time", "Yes, some of the time", "Not very often",
                        "No, never"], _DOWN)),
            Item("I have been anxious or worried for no good reason",
                 _opts(["No, not at all", "Hardly ever", "Yes, sometimes", "Yes, very often"], _UP)),
            Item("I have felt scared or panicky for no very good reason",
                 _opts(["Yes, quite a lot", "Yes, sometimes", "No, not much", "No, not at all"], _DOWN)),
            Item("Things have been getting on top of me",
                 _opts(["Yes, most of the time I haven't been able to cope at all",
                        "Yes, sometimes I haven't been coping as well as usual",
                        "No, most of the time I have coped quite well",
                        "No, I have been coping as well as ever"], _DOWN)),
            Item("I have been so unhappy that I have had difficulty sleeping",
                 _opts(["Yes, most of the time", "Yes, sometimes", "Not very often",
                        "No, not at all"], _DOWN)),
            Item("I have felt sad or miserable",
                 _opts(["Yes, most of the time", "Yes, quite often", "Not very often",
                        "No, not at all"], _DOWN)),
            Item("I have been so unhappy that I have been crying",
                 _opts(["Yes, most of the time", "Yes, quite often", "Only occasionally",
                        "No, never"], _DOWN)),
            Item("The thought of harming myself has occurred to me",
                 _opts(["Yes, quite often", "Sometimes", "Hardly ever", "Never"], _DOWN)),
        ),
    ),
    # DRAFT — not validated; for clinical review.
    "hi": Instrument(
        "EPDS",
        "आप गर्भवती हैं या हाल ही में आपका बच्चा हुआ है, इसलिए हम जानना चाहते हैं कि आप कैसा "
        "महसूस कर रही हैं। हर सवाल का वह जवाब चुनें जो पिछले 7 दिनों में आपके महसूस करने के "
        "सबसे करीब हो, सिर्फ़ आज का नहीं।",
        (
            Item("मैं हँस पाई हूँ और बातों का मज़ेदार पहलू देख पाई हूँ",
                 _opts(["पहले जितना ही", "अब पहले से थोड़ा कम", "अब पहले से काफ़ी कम",
                        "बिल्कुल नहीं"], _UP)),
            Item("मैं चीज़ों का खुशी से इंतज़ार करती रही हूँ",
                 _opts(["पहले जितना ही", "पहले से थोड़ा कम", "पहले से काफ़ी कम", "शायद ही कभी"], _UP)),
            Item("जब कुछ गलत हुआ, तो मैंने बिना वजह खुद को दोष दिया है",
                 _opts(["हाँ, ज़्यादातर समय", "हाँ, कभी-कभी", "बहुत ज़्यादा नहीं", "नहीं, कभी नहीं"], _DOWN)),
            Item("मैं बिना किसी ठीक वजह के घबराई या चिंतित रही हूँ",
                 _opts(["नहीं, बिल्कुल नहीं", "शायद ही कभी", "हाँ, कभी-कभी", "हाँ, बहुत बार"], _UP)),
            Item("मुझे बिना किसी ठीक वजह के डर या घबराहट महसूस हुई है",
                 _opts(["हाँ, काफ़ी ज़्यादा", "हाँ, कभी-कभी", "नहीं, ज़्यादा नहीं", "नहीं, बिल्कुल नहीं"], _DOWN)),
            Item("चीज़ें मुझसे संभल नहीं रही हैं",
                 _opts(["हाँ, ज़्यादातर समय मैं बिल्कुल नहीं संभाल पाई",
                        "हाँ, कभी-कभी मैं हमेशा की तरह नहीं संभाल पाई",
                        "नहीं, ज़्यादातर समय मैंने ठीक से संभाल लिया",
                        "नहीं, मैं हमेशा की तरह अच्छे से संभाल रही हूँ"], _DOWN)),
            Item("मैं इतनी दुखी रही हूँ कि मुझे सोने में परेशानी हुई है",
                 _opts(["हाँ, ज़्यादातर समय", "हाँ, कभी-कभी", "बहुत ज़्यादा नहीं", "नहीं, बिल्कुल नहीं"], _DOWN)),
            Item("मैं उदास या दुखी महसूस करती रही हूँ",
                 _opts(["हाँ, ज़्यादातर समय", "हाँ, काफ़ी बार", "बहुत ज़्यादा नहीं", "नहीं, बिल्कुल नहीं"], _DOWN)),
            Item("मैं इतनी दुखी रही हूँ कि रोती रही हूँ",
                 _opts(["हाँ, ज़्यादातर समय", "हाँ, काफ़ी बार", "बस कभी-कभार", "नहीं, कभी नहीं"], _DOWN)),
            Item("मेरे मन में खुद को नुकसान पहुँचाने का विचार आया है",
                 _opts(["हाँ, काफ़ी बार", "कभी-कभी", "शायद ही कभी", "कभी नहीं"], _DOWN)),
        ),
    ),
}

EPDS_SELF_HARM_ITEM = 9  # 0-based index of item 10
EPDS_ANXIETY_ITEMS = (2, 3, 4)  # items 3, 4, 5

# Clinician Rule A5 cut-offs. Hindi uses the English values until the clinical team
# decides (the Hindi validation studies suggest about 9 for "refer").
CUTOFFS: Dict[str, Dict[str, int]] = {
    "en": {"phq2_positive": 3, "epds_refer": 13, "epds_watch": 10, "epds_anxiety": 6},
    "hi": {"phq2_positive": 3, "epds_refer": 13, "epds_watch": 10, "epds_anxiety": 6},
}


def version(lang: str) -> str:
    return HINDI_VERSION if lang == "hi" else ENGLISH_VERSION
