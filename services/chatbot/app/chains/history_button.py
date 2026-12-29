"""
BUG-024: the "Add your health details" button under an answer.

The core server sends which parts of her health history are still empty. When the
answer would be more personal with one of them, the model ends with [[HISTORY]]; the
code removes the tag and the app shows the button. At most once per chat.
"""

from __future__ import annotations

import re
from typing import Iterable, Optional, Tuple

# Kept with the alert keys of the session: marks that the button was shown in this chat.
SHOWN_KEY = "__history_button__"

_LABELS = {
    "medical": "medical history (past illnesses, medicines she takes, height, where she gets care)",
    "pregnancy": "pregnancy history (how she conceived, conditions in this pregnancy, earlier pregnancies)",
    "delivery": "delivery history (type of birth, how she feeds her baby)",
    "habits": "habits (tobacco, alcohol)",
    "support": "support at home",
}

_TAG = re.compile(r"\[\[\s*HISTORY\s*\]\]", re.IGNORECASE)


def history_note(missing: Iterable[str]) -> str:
    """The prompt note listing what she has not filled in. Empty when nothing is missing."""
    parts = [_LABELS[g] for g in missing if g in _LABELS]
    if not parts:
        return ""
    return (
        "\n(HEALTH HISTORY: she has not yet added her " + "; ".join(parts) + ". "
        "Answer normally from what you know. Only if your answer would clearly be more "
        "personal or safer with these details (for example diet or medicines without her "
        "conditions or current medicines), end your reply with the tag [[HISTORY]] on its "
        "own line. The app then shows a button to add them. Do not mention the tag, the "
        "button or her missing details in your text.)"
    )


# The app's button title (chat.addHealthDetails in en.json / hi.json): keep them the same.
BUTTON_LINE = {
    "en": "For a more personal answer, tap the **Add your health details** button below and add your health history.",
    "hi": "और सही जवाब के लिए नीचे दिए गए **अपनी सेहत की जानकारी जोड़ें** बटन पर टैप करें और अपनी सेहत की जानकारी जोड़ें।",
}


def take_history_tag(answer: str) -> Tuple[str, bool]:
    """Remove every [[HISTORY]] tag; report whether there was one."""
    found = bool(_TAG.search(answer or ""))
    clean = _TAG.sub("", answer or "")
    clean = re.sub(r"\n{3,}", "\n\n", clean).rstrip()
    return clean, found


# Topics whose answer depends on her history: when she asks about one and a part it
# needs is still empty, the button shows even if the model left out the tag. English,
# Hinglish and Hindi. Each topic lists the history parts it needs.
_TOPICS = [
    (  # diet and food
        r"\b(eat|eating|food|foods|diet|meal|meals|nutrition|khana|khaana|khau|khaun|khaoon|"
        r"khaa?na|papaya|fruit|fruits)\b|खाना|खाऊँ|खाऊं|खाएं|खाना चाहिए|आहार|भोजन",
        ("medical", "pregnancy"),
    ),
    (  # medicines and supplements
        r"\b(medicine|medicines|medication|tablet|tablets|pill|pills|paracetamol|ibuprofen|"
        r"antibiotic|antibiotics|supplement|supplements|iron|calcium|folic|vitamin|vitamins|"
        r"dawai|dawa|dava|goli)\b|दवा|दवाई|गोली|सप्लीमेंट|पैरासिटामोल|आयरन|कैल्शियम|विटामिन",
        ("medical", "habits"),
    ),
    (  # exercise and activity
        r"\b(exercise|exercises|workout|yoga|gym|walk|walking|running|lift|lifting|"
        r"vyayam)\b|व्यायाम|योग|कसरत",
        ("delivery", "pregnancy"),
    ),
    (  # weight
        r"\b(weight|vajan|wajan|wazan)\b|वजन|वज़न",
        ("medical", "pregnancy"),
    ),
    (  # breastfeeding and feeding
        r"\b(breastfeed\w*|breast ?milk|formula|feeding|feed|doodh)\b|स्तनपान|दूध",
        ("delivery",),
    ),
    (  # recovery after birth
        r"\b(stitch\w*|c-?section|caesarean|cesarean|recovery|recover|heal|healing|"
        r"taanke|tanke)\b|टांके|टाँके",
        ("delivery",),
    ),
    (  # next pregnancy and contraception
        r"\b(contracepti\w*|birth control|next pregnancy|pregnant again|"
        r"family planning|copper t|iud)\b|गर्भनिरोध",
        ("pregnancy", "delivery", "medical"),
    ),
    (  # risk in her pregnancy
        r"\b(high risk|high-risk|risky pregnancy|complication\w*)\b",
        ("pregnancy", "medical"),
    ),
    (  # tobacco and alcohol
        r"\b(smok\w*|cigarette\w*|alcohol|beer|wine|whisky|vodka|tobacco|gutka|gutkha|"
        r"bidi|sharab)\b|शराब|तंबाकू|गुटखा|सिगरेट",
        ("habits",),
    ),
]
_TOPIC_RES = [(re.compile(rx, re.IGNORECASE), groups) for rx, groups in _TOPICS]


def topic_needs_history(text: Optional[str], missing: Optional[Iterable[str]]) -> bool:
    """True when her question is on a topic that needs a history part still empty."""
    gaps = set(missing or [])
    if not text or not gaps:
        return False
    return any(rx.search(text) and gaps.intersection(groups) for rx, groups in _TOPIC_RES)
