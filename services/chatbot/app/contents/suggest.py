"""
Content cards in a chat answer.

    gate -> search (allowed ids only) -> exact title matches are taken as they are
         -> the rest go to the model as C1..Cn -> it may tag up to two: [[SUGGEST: C1]]
         -> code validates the tags (only given aliases, max 2 cards, max 1 locked)
         -> suggested_contents for the core API, which checks them again

The model never sees content ids, only aliases, so it cannot name an item that was not
offered. The block is not a knowledge source: answers still come from RAG.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from app.contents.search import Candidate

logger = logging.getLogger(__name__)

MAX_CARDS = 2
MAX_LOCKED = 1

_SUGGEST_TAG = re.compile(r"\[\[\s*SUGGEST\s*:?\s*([^\]]*)\]\]", re.IGNORECASE)
_ALIAS = re.compile(r"\bC(\d{1,2})\b", re.IGNORECASE)
_WORD = re.compile(r"\w+", re.UNICODE)

# Bare acknowledgements and greetings: nothing to suggest a reading for.
_SMALL_TALK = frozenset(
    """
    ok okay okk ohk k thanks thank thanku thnx thx ty you u welcome hi hii hello hey
    bye good morning night evening afternoon nice great cool fine yes yeah yep no nope
    nahi nhi haan han ha ji theek thik hai h acha achha accha shukriya dhanyavad
    namaste sure alright done
    """.split()
)


# Crisis wording in English, Hinglish and Hindi. Only used to withhold cards, so it is
# deliberately broad: a false match costs a card, a miss would put a reading list
# under a crisis answer. The escalation scan (app.escalation.policy) matches exact
# phrases only and misses messages like "I want to kill myself".
_CRISIS = re.compile(
    r"suicid|kill (?:my ?self|me)|\bend (?:my life|it all)|self[- ]?harm|hurt(?:ing)? myself|"
    r"want to die|don'?t want to live|marna chah|mar jaun|mar jaa|khud ?kushi|jaan de|"
    r"आत्महत्या|मरना|मर जा|खुदकुशी|"
    r"heavy bleeding|bleeding (?:heavily|a lot)|soak(?:ing|ed)? (?:a |through )?pads?|"
    r"large clots|bahut (?:zyada |jyada )?(?:khoon|bleeding)|बहुत (?:ज़्यादा |ज्यादा )?खून|"
    r"unconscious|faint|behosh|बेहोश|seizure|\bfits?\b|convulsion|daura|दौरा|"
    r"can'?t breathe|not breathing|saans nahi|सांस नहीं|chest pain|seene (?:mein|me) dard|"
    r"turn(?:ing|ed)? blue|neela pad",
    re.IGNORECASE,
)


def skip_reason(
    query: str,
    *,
    mode: str,
    allowed_count: int,
    expert_mode: bool,
    lactmed: bool,
    red_flag_level: str,
) -> Optional[str]:
    """Why no cards should be searched for this turn, or None to go ahead."""
    if mode not in ("shadow", "live"):
        return "mode_off"
    if not allowed_count:
        return "nothing_allowed"
    if expert_mode:
        return "expert_request"
    if lactmed:
        return "lactmed"
    if red_flag_level == "HIGH" or _CRISIS.search(query or ""):
        # An emergency answer must send her to care, not to reading.
        return "emergency"
    words = [w.casefold() for w in _WORD.findall(query or "")]
    if not words or all(w in _SMALL_TALK for w in words):
        return "small_talk"
    return None


@dataclass
class CardPlan:
    """What this turn offers: exact matches (shown as they are) and model options."""

    exact: List[Candidate] = field(default_factory=list)
    options: Dict[str, Candidate] = field(default_factory=dict)  # alias -> candidate

    @property
    def empty(self) -> bool:
        return not self.exact and not self.options


def plan_cards(candidates: Sequence[Candidate]) -> CardPlan:
    plan = CardPlan()
    for c in candidates:
        if c.exact and len(plan.exact) < MAX_CARDS:
            plan.exact.append(c)
    # Exact matches already fill the cards they need; the model chooses for the rest.
    if len(plan.exact) < MAX_CARDS:
        others = [c for c in candidates if c not in plan.exact]
        plan.options = {f"C{i + 1}": c for i, c in enumerate(others)}
    return plan


def prompt_block(plan: CardPlan) -> str:
    """The section added to the prompt. Empty when the model has nothing to choose."""
    if not plan.options:
        return ""
    lines = [
        "=== VIVAMAMA CONTENT CARDS (optional) ===",
        "Articles and videos in the app that may be shown as cards under your answer. "
        "They are NOT a knowledge source: never answer from them, never quote them, and "
        "do not mention their titles in your answer — the app shows the card.",
    ]
    for alias, c in plan.options.items():
        lock = " [premium]" if c.locked else ""
        lines.append(f"{alias}: {c.title}{lock}" + (f" — {c.one_liner}" if c.one_liner else ""))
    lines.append(
        "After your answer, add ONE final line [[SUGGEST: <alias>]] naming the card(s) "
        "whose topic is exactly what she asked about — at most two, e.g. "
        "[[SUGGEST: C1]] or [[SUGGEST: C1, C3]]. If none is clearly about her question, "
        "write [[SUGGEST: none]]. A card on a merely related topic is a wrong card. "
        "In an emergency or if she mentions harming herself, always write "
        "[[SUGGEST: none]]."
    )
    return "\n".join(lines) + "\n\n"


def extract_picks(answer: str, plan: CardPlan) -> Tuple[str, List[Candidate]]:
    """
    Remove every [[SUGGEST]] tag from the answer and turn the aliases into cards.

    Exact matches come first. Aliases the plan did not offer are ignored, and the
    caps (two cards, one locked) are applied in the order given.
    """
    named: List[str] = []
    for tag in _SUGGEST_TAG.findall(answer or ""):
        for num in _ALIAS.findall(tag):
            alias = f"C{int(num)}"
            if alias not in named:
                named.append(alias)
    clean = _SUGGEST_TAG.sub("", answer or "")
    # A tag on its own line leaves an empty line behind; keep the answer tidy.
    clean = re.sub(r"\n{3,}", "\n\n", clean).rstrip()

    picks: List[Candidate] = []
    locked = 0
    for c in plan.exact + [plan.options[a] for a in named if a in plan.options]:
        if len(picks) >= MAX_CARDS:
            break
        if any(p.content_id == c.content_id for p in picks):
            continue
        if c.locked:
            if locked >= MAX_LOCKED:
                continue
            locked += 1
        picks.append(c)
    unknown = [a for a in named if a not in plan.options]
    if unknown:
        logger.info(f"Ignored card aliases not offered: {unknown}")
    return clean, picks


def to_response(picks: Sequence[Candidate]) -> List[Dict[str, object]]:
    return [
        {"id": c.content_id, "locked": c.locked, "exact": c.exact, "score": round(c.score, 4)}
        for c in picks
    ]
