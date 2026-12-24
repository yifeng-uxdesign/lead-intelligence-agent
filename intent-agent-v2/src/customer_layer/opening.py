"""Soul v2 CR-1: the opening reply (iteration 5, step 5).

A greeting-only first message gets a brief introduction, the fact that this is an AI, an open question about what the
visitor wants help with, and the three most common questions. Each topic must be answerable from the knowledge base
(tested), so a suggestion never leads to an unanswerable question. DRAFT copy: the owner approves the wording, and
the topics are fixture-KB entries until the owner's KB review is done.
"""

from __future__ import annotations

import re

TOPICS = ("What does Northstar do?", "How is it different?", "When does a person step in?")

OPENING = (
    "Hi, I'm Northstar's AI assistant. I have the first conversation with people interested in Northstar: I answer "
    "your questions, and a person on the team joins when that's the better way to help. What can I help you with? "
    "A few common questions: " + " ".join(TOPICS)
)

_GREETING = re.compile(r"^\s*(?:hi|hello|hey|hiya|howdy|greetings|good (?:morning|afternoon|evening))"
                       r"(?:\s+(?:there|team|northstar))?\s*[!.,?]*\s*$", re.I)


def is_greeting(text: str) -> bool:
    return bool(_GREETING.match(text or ""))
