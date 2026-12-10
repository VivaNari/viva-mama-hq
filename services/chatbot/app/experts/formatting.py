"""
Expert directory formatting.

Deliberately free of database imports: the chat pipeline renders the prompt block
from the payload the MCP server hands back, and `app.mcp.db_connection` opens a
MongoDB connection at import time. Keeping this pure means the API process can
format an expert directory without acquiring a Mongo connection of its own.
"""

from typing import Any, Dict


def format_experts_for_prompt(experts_data: Dict[str, Any]) -> str:
    """
    Format the expert list into a single string for the prompt.

    Args:
        experts_data: Dict returned by get_all_experts()

    Returns:
        Formatted string for injection into the system prompt
    """
    if not experts_data.get("found"):
        return ""

    experts = experts_data.get("experts", [])
    if not experts:
        return ""

    prompt_lines = []

    # Only display fields go into the prompt — `id` and `name_variants` are internal
    # plumbing for the suggestion matcher and would just be hallucination bait here.
    for expert in experts:
        name = expert.get("name", "Unknown Expert")
        speciality = expert.get("speciality", "Expert Wellness Partner")
        category = expert.get("category_name", "")
        line = f"- {name}, {speciality}"
        if category:
            line += f" ({category})"
        qualification = str(expert.get("qualification") or "").strip()
        if qualification and qualification.lower() not in speciality.lower():
            line += f"; {qualification}"
        years = expert.get("years_of_experience")
        if isinstance(years, (int, float)) and years > 0:
            line += f" — {int(years)} yrs experience"
        fee = expert.get("fee")
        if isinstance(fee, (int, float)) and fee > 0:
            line += f" — ₹{int(fee)} per online consultation"
        prompt_lines.append(line)

    return "\n".join(prompt_lines)


# Counsellor hours come from the client (review sheet guardrail 9); they are not stored
# anywhere in the app yet.
COUNSELLOR_HOURS = "9 am to 6 pm"
# The same hours as numbers (India time, 24 h clock): calls from 09:00 until 18:00.
COUNSELLOR_START_HOUR = 9
COUNSELLOR_END_HOUR = 18


def format_services_for_prompt(counsellor_fee: Any = None) -> str:
    """
    What VivaMama offers and how to reach it (client review row 9, guardrail 11).
    Prices come from the live documents; nothing here may be quoted from the
    knowledge base instead.
    """
    fee = (
        f"₹{int(counsellor_fee)} per call, or free with a counsellor call included in her plan"
        if isinstance(counsellor_fee, (int, float)) and counsellor_fee > 0
        else "the fee is shown when she requests the call"
    )
    return (
        "- VivaMama counsellor: a trained professional who understands pregnancy and the "
        "months after birth. Her first point of contact for low mood, stress, worry, "
        "breastfeeding, nutrition, early baby care and her own wellbeing: listens, "
        "understands what is happening, and if needed connects her with the right "
        "specialist (doctor, counselling psychologist or psychiatrist). Does not diagnose "
        "or prescribe.\n"
        f"  Calls between {COUNSELLOR_HOURS}. Cost: {fee}. To request a call: tap "
        "**Experts** (in Hindi: **विशेषज्ञ**) above the chat box and choose the counsellor option.\n"
        "- VivaMama experts (EXPERT DIRECTORY above): online consultations at the fee "
        "listed for each (the booking screen shows if her plan covers it). To "
        "book: **Experts** section, tap the expert's name, choose **Book**.\n"
        "- Tele-MANAS (government helpline, not VivaMama): 14416, free, confidential, 24x7.\n"
        "Quote prices and hours ONLY from this block and the directory. Never mention a "
        "service, class or programme that is not listed here."
    )
