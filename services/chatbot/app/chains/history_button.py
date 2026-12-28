"""
BUG-024: the "Add your health details" button under an answer.

The core server sends which parts of her health history are still empty. When the
answer would be more personal with one of them, the model ends with [[HISTORY]]; the
code removes the tag and the app shows the button. At most once per chat.
"""

from __future__ import annotations

import re
from typing import Iterable, Tuple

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


def take_history_tag(answer: str) -> Tuple[str, bool]:
    """Remove every [[HISTORY]] tag; report whether there was one."""
    found = bool(_TAG.search(answer or ""))
    clean = _TAG.sub("", answer or "")
    clean = re.sub(r"\n{3,}", "\n\n", clean).rstrip()
    return clean, found
