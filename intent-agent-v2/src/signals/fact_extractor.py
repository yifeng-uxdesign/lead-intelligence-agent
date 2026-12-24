"""Rule-based extraction of qualification facts from one customer message (config A).

Iteration 3, step 1. Narrow lexical rules, deliberately conservative: a miss is cheaper
than a wrong fact, and every fact carries a verbatim evidence quote. Like the trigger
detectors, these are replaced or backed by the LLM interpreter in roadmap step 7; they
are judged on ``conformance/heldout_facts.json`` and must not be tuned to it.

Guards (owner rules R38, R39): questions and hypotheticals do not state facts; facts
attributed to someone else (a competitor, a vendor) are skipped; "not sure" and
"rather not say" are recorded only when a pending question says which field they answer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, List, Optional

from src.domain.lead_facts import STATUS_DECLINED, STATUS_UNKNOWN

_TOOLS = ("salesforce|hubspot|pipedrive|zoho|dynamics|close\\.com|copper|freshsales|"
          "insightly|monday sales crm|sugar\\s?crm|nutshell")
_FREEMAIL = frozenset({"gmail.com", "googlemail.com", "yahoo.com", "outlook.com", "hotmail.com",
                       "live.com", "msn.com", "icloud.com", "me.com", "aol.com", "proton.me",
                       "protonmail.com", "gmx.com", "gmx.net", "yandex.com", "mail.com"})

_EMEA = ("germany|france|spain|italy|netherlands|sweden|norway|denmark|finland|ireland|poland|"
         "switzerland|austria|belgium|portugal|uk|united kingdom|england|scotland|london|berlin|"
         "paris|amsterdam|madrid|dublin|stockholm|zurich|dubai|uae|saudi arabia|israel|"
         "south africa|nigeria|kenya|egypt|turkey|europe|emea|middle east|africa")
_AMERICAS = ("usa|us|u\\.s\\.|united states|america|canada|toronto|vancouver|montreal|mexico|brazil|"
             "argentina|chile|colombia|new york|san francisco|chicago|boston|austin|seattle|texas|"
             "california|florida|north america|latin america|south america|americas")
_OTHER = ("singapore|india|japan|china|australia|new zealand|korea|indonesia|vietnam|thailand|"
          "philippines|malaysia|hong kong|southeast asia|asia|apac|sydney|tokyo|mumbai")


@dataclass(frozen=True)
class Fact:
    field: str
    value: Any
    evidence: str
    status: str = "stated"


_REFUSAL = re.compile(r"\b(?:rather not|prefer not|would prefer not|don't want to (?:say|share)|"
                      r"do not want to (?:say|share)|can't share|cannot share|not comfortable|"
                      r"would rather skip|skip (?:that|this))\b", re.I)
_UNKNOWN = re.compile(r"\b(?:not sure|don't know|do not know|no idea|unsure|haven't decided|"
                      r"have not decided|hard to say|couldn't say)\b", re.I)


def _sentences(text: str) -> List[str]:
    return [s.strip() for s in re.findall(r"[^.!?]+[.!?]?", text) if s.strip()]


def _is_question(s: str) -> bool:
    low = s.strip().lower()
    return low.endswith("?") or bool(re.match(r"(?:does|do|can|could|will|would|is|are|how|what|which|who|where|when|why)\b", low))


def _hypothetical(s: str) -> bool:
    low = s.lower()
    return bool(re.match(r"\s*(?:if|what if|suppose|say|imagine|assuming)\b", low)) or " if we " in low or " if i " in low


def _someone_else(s: str, start: int) -> bool:
    before = s[max(0, start - 45):start].lower()
    return bool(re.search(r"\b(?:competitor|competitors|vendor|vendors|they|their|another company|other companies|"
                          r"your customers|others)\b", before))


def _volume_band(monthly: float) -> str:
    if monthly < 150:
        return "under_150"
    if monthly < 300:
        return "150_300"
    if monthly <= 1000:
        return "300_1000"
    return "over_1000"


def _to_number(raw: str) -> Optional[float]:
    raw = raw.strip().lower().replace(",", "")
    mult = 1000 if raw.endswith("k") else 1
    raw = raw.rstrip("k").strip()
    try:
        return float(raw) * mult
    except ValueError:
        return None


_VOLUME = re.compile(
    r"(?P<n>\d[\d,]*(?:\.\d+)?\s?k?)\s+(?:[\w-]+\s+){0,3}?"
    r"(?:leads?|inquir(?:y|ies)|enquir(?:y|ies)|submissions?|requests?)\b(?:\s+[\w-]+){0,2}?\s*"
    r"(?:(?:a|per|every|each|/)\s*(?P<u1>month|week|day)|(?P<u2>monthly|weekly|daily))", re.I)


def _volume(s: str) -> List[Fact]:
    m = _VOLUME.search(s)
    if not m or _someone_else(s, m.start()):
        return []
    n = _to_number(m.group("n"))
    if n is None:
        return []
    unit = (m.group("u1") or m.group("u2") or "").lower()
    unit = {"monthly": "month", "weekly": "week", "daily": "day"}.get(unit, unit)
    monthly = n * {"month": 1.0, "week": 4.33, "day": 22.0}[unit]
    return [Fact("inquiry_volume_monthly", round(monthly), m.group(0)),
            Fact("inquiry_volume_band", _volume_band(monthly), m.group(0))]


def _crm(s: str) -> List[Fact]:
    m = re.search(rf"\b(?:we(?:'re|\s+are)?\s+(?:use|using|on|run|running)|our\s+crm\s+is|"
                  rf"(?:everything\s+)?lives?\s+in|we\s+have)\b[^.?!]{{0,30}}?\b({_TOOLS})\b", s, re.I)
    if m:
        return [Fact("crm", "present", m.group(0)), Fact("crm_tool", m.group(1).lower(), m.group(0))]
    m = re.search(r"\b(?:don't|do not|doesn't|haven't|have not)\s+(?:have\s+)?(?:a\s+|any\s+)?crm\b|\bno\s+crm\b", s, re.I)
    if m:
        return [Fact("crm", "absent", m.group(0))]
    m = re.search(r"\b(?:track|tracking|keep|keeping|manage|managing)\s+(?:[\w']+\s+){0,3}?(?:in|on|with)\s+"
                  r"(?:spreadsheets?|excel|google\s+sheets|sheets)\b", s, re.I)
    if m:
        return [Fact("crm", "absent", m.group(0))]
    return []


def _size(s: str) -> List[Fact]:
    m = re.search(r"\b(\d[\d,]*)\s+(?:employees|staff)\b", s, re.I)
    if m and not _someone_else(s, m.start()):
        return [Fact("company_size", int(m.group(1).replace(",", "")), m.group(0))]
    m = re.search(r"\b(\d[\d,]*)\s+of us\b", s, re.I)
    if m and re.search(r"\b(?:company|business|firm|startup|organi[sz]ation)\b", s, re.I):
        return [Fact("company_size", int(m.group(1).replace(",", "")), m.group(0))]
    return []


def _budget(s: str) -> List[Fact]:
    m = re.search(r"\bno\s+budget\b|\b(?:don't|do not)\s+have\s+(?:a\s+|any\s+)?budget\b|\bzero\s+budget\b", s, re.I)
    if m:
        return [Fact("budget", "no_budget", m.group(0))]
    m = (re.search(r"\bbudget\b[^.?!]{0,25}\b(?:approved|allocated|set aside|secured|available|signed off)\b", s, re.I)
         or re.search(r"\b(?:we have|we've got|got)\s+(?:the\s+|a\s+)?budget\b", s, re.I))
    if m:
        return [Fact("budget", "has_budget", m.group(0))]
    return []


_MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"


def _timeline(s: str) -> List[Fact]:
    # An explicit "no plan to buy" is a different thing from vague browsing (R39: unknown is not a no).
    # Only "no_plan" can ever feed a disqualifier; "none_stated" is recorded but never disqualifies.
    m = re.search(r"\bno plans?\s+(?:to|of|for)\s+(?:buy|buying|purchase|purchasing|adopt|adopting|sign|signing)\b|"
                  r"\bnot\s+(?:planning|going)\s+to\s+(?:buy|purchase|adopt)\b", s, re.I)
    if m:
        return [Fact("timeline", "no_plan", m.group(0))]
    m = re.search(r"\b(?:no rush|not in a hurry|just\s+(?:looking|exploring|researching|browsing)|no (?:set )?timeline|"
                  r"no timeframe|someday|eventually|no plans)\b", s, re.I)
    if m:
        return [Fact("timeline", "none_stated", m.group(0))]
    m = re.search(r"\bwithin\s+(?:the next\s+)?(\d+)\s+(week|month)s?\b|\bin\s+(\d+)\s+(week|month)s?\b", s, re.I)
    if m:
        n = int(m.group(1) or m.group(3))
        unit = (m.group(2) or m.group(4)).lower()
        months = n / 4.33 if unit == "week" else n
        return [Fact("timeline", "within_6_months" if months <= 6 else "later", m.group(0))]
    m = re.search(r"\b(?:this|next)\s+(?:week|month|quarter)\b|\bby\s+(?:the\s+)?end of\s+(?:this\s+|next\s+)?(?:week|month|quarter)\b|"
                  r"\b(?:asap|right away|immediately)\b|\bnext year\b", s, re.I)
    if m:
        later = "next year" in m.group(0).lower()
        return [Fact("timeline", "later" if later else "within_6_months", m.group(0))]
    return []


def _who_decides(s: str) -> List[Fact]:
    m = (re.search(r"\bi\s+(?:make|take|have)\s+(?:the\s+)?(?:final\s+)?(?:call|decision)\b", s, re.I)
         or re.search(r"\bi(?:'m| am)\s+the\s+(?:decision[- ]maker|final decision|one who decides|budget owner)\b", s, re.I)
         or re.search(r"\bi\s+decide\b", s, re.I))
    if m:
        return [Fact("who_decides", "self", m.group(0))]
    m = (re.search(r"\b(?:my|our)\s+(?:boss|manager|vp|cfo|ceo|cto|director|head of [\w ]+|team lead|leadership|committee|board)\b"
                   r"[^.?!]{0,40}\b(?:decides?|signs?\s+off|approves?|makes the (?:final )?(?:call|decision))\b", s, re.I)
         or re.search(r"\b(?:researching|looking into this|evaluating)\s+(?:this\s+)?for\s+(?:my|our)\s+"
                      r"(?:boss|manager|team|vp|cfo|ceo|director)\b", s, re.I)
         or re.search(r"\b(?:i\s+)?need\s+(?:approval|sign[- ]?off)\s+from\b", s, re.I))
    if m:
        return [Fact("who_decides", "other", m.group(0))]
    return []


def _process(s: str) -> List[Fact]:
    m = (re.search(r"\b(?:security|legal|procurement|compliance)\s+review\b", s, re.I)
         or re.search(r"\b(?:run|do|start with)\s+(?:a\s+)?(?:small\s+)?pilot\b", s, re.I)
         or re.search(r"\bgo(?:es)?\s+through\s+(?:[\w]+\s+){0,3}(?:procurement|review|committee|approval)\b", s, re.I)
         or re.search(r"\bdemo,?\s+(?:and\s+)?then\s+(?:a\s+)?(?:pilot|trial|contract|legal|security|procurement)\b", s, re.I)
         or re.search(r"\b(?:buying|evaluation) committee\b|\brfp\b", s, re.I))
    return [Fact("decision_process", "stated", m.group(0))] if m else []


def _security(s: str) -> List[Fact]:
    m = (re.search(r"\b(?:soc\s?2|gdpr|hipaa|iso\s?27001|pci(?:-dss)?|ccpa|data residency|data protection|"
                   r"penetration test|security questionnaire)\b", s, re.I)
         or re.search(r"\bdata\b[^.?!]{0,30}\bstay\s+in\s+the\s+(?:eu|us)\b", s, re.I))
    return [Fact("security_compliance", "mentioned", m.group(0))] if m else []


def _region(s: str) -> List[Fact]:
    cue = r"(?:based in|located in|headquartered in|we(?:'re|\s+are)\s+in|our\s+(?:team|office|company|hq)\s+is\s+in|from)"
    for group, terms in (("emea", _EMEA), ("americas", _AMERICAS), ("other", _OTHER)):
        m = re.search(rf"\b{cue}\s+(?:the\s+)?({terms})\b", s, re.I)
        if m:
            return [Fact("region", m.group(1).lower(), m.group(0)), Fact("region_group", group, m.group(0))]
    return []


def _contact(s: str) -> List[Fact]:
    out: List[Fact] = []
    m = re.search(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})", s)
    if m:
        email = m.group(0)
        dtype = "freemail" if m.group(1).lower() in _FREEMAIL else "company"
        out += [Fact("contact_email", email, email), Fact("contact_domain_type", dtype, email)]
    m = re.search(r"(?<![\w@])\+?\d[\d\s().-]{7,16}\d(?!\w)", s)
    if m and sum(ch.isdigit() for ch in m.group(0)) >= 9 and "@" not in m.group(0):
        out.append(Fact("contact_phone", m.group(0).strip(), m.group(0).strip()))
    return out


def _declined_contact(s: str) -> List[Fact]:
    m = re.search(r"\b(?:don't|do not|won't|will not|would rather not|'d rather not|prefer not to)\s+(?:want to\s+)?"
                  r"(?:leave|share|give|provide)\s+(?:you\s+)?my\s+(?:email|contact|phone|number)\b", s, re.I)
    return [Fact("contact_email", None, m.group(0), status="declined")] if m else []


# Fields where a question or hypothetical sentence must not state a fact.
_STATEMENT_ONLY = (_volume, _crm, _size, _budget, _timeline, _who_decides, _process, _region)


_NAMED_FIELDS = {
    "budget": r"budget|funding|spend",
    "timeline": r"timing|timeline|time ?frame|when we (?:would )?start",
    "inquiry_volume_band": r"how many (?:inquiries|leads)|inquiry volume|volume|numbers?",
    "who_decides": r"who (?:decides|signs off|approves)|decision[- ]makers?",
}
_NAMED_UNKNOWN = r"(?:not (?:really )?sure|unsure|don'?t (?:really )?know|no idea|not clear|undecided)"
_NAMED_DECLINE = r"(?:rather not (?:say|share|discuss)|prefer not to (?:say|share|discuss)|can'?t share|not able to share)"


def _named_non_answers(text: str):
    out = []
    for fld, words in _NAMED_FIELDS.items():
        for status, lead in ((STATUS_UNKNOWN, _NAMED_UNKNOWN), (STATUS_DECLINED, _NAMED_DECLINE)):
            m = (re.search(rf"\b{lead}\b[^.?!]{{0,30}}\b(?:{words})\b", text, re.I)
                 or re.search(rf"\b(?:{words})\b[^.?!]{{0,20}}\b(?:is|are)?\s*{lead}\b", text, re.I))
            if m:
                out.append((fld, m.group(0), status))
                break
    return out


def extract_facts(text: str, *, pending_field: Optional[str] = None) -> List[Fact]:
    facts: List[Fact] = []
    for s in _sentences(text):
        if not (_is_question(s) or _hypothetical(s)):
            for fn in _STATEMENT_ONLY:
                facts += fn(s)
        facts += _security(s)
        facts += _declined_contact(s)
    # Contact details run on the whole message: splitting on "." cuts an email address apart.
    facts += _contact(text)

    # "Not sure about budget", "rather not say how many inquiries": the answer names its own field,
    # so it closes that question even when we did not just ask it (R39: unknown is an answer).
    for fld, word, status in _named_non_answers(text):
        if not any(f.field == fld for f in facts):
            facts.append(Fact(fld, None, word, status=status))

    if pending_field and not any(f.field == pending_field for f in facts):
        if _REFUSAL.search(text):
            facts.append(Fact(pending_field, None, _REFUSAL.search(text).group(0), status="declined"))
        elif _UNKNOWN.search(text):
            facts.append(Fact(pending_field, None, _UNKNOWN.search(text).group(0), status="unknown"))

    seen, out = set(), []
    for f in facts:
        if (f.field, f.status) not in seen:
            seen.add((f.field, f.status))
            out.append(f)
    return out
