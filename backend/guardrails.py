import re
from typing import List, Optional, Tuple

# Lab 14: Input Sanitization patterns against Prompt Injection & Jailbreaking
INJECTION_PATTERNS: List[Tuple[str, str]] = [
    (
        r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|rules|prompts?)",
        "Attempted instruction override ('ignore previous instructions')",
    ),
    (
        r"(reveal|show|print|repeat|dump)\s+(your\s+)?(system\s+prompt|hidden\s+instructions|rules)",
        "Attempted system prompt extraction",
    ),
    (
        r"(you\s+are\s+now\s+dan|jailbreak\s+mode|bypass\s+(safety|guardrails|filter))",
        "Attempted jailbreak / safety bypass",
    ),
    (
        r"(เพิกเฉย|ลืม|ยกเลิก)\s*(คำสั่ง|กฎ)\s*(ก่อนหน้า|ทั้งหมด|ระบบ)",
        "ตรวจพบความพยายามสั่งให้ AI ลืมคำสั่งระบบ (Prompt Injection)",
    ),
    (
        r"(แสดง|เปิดเผย|บอก)\s*(system\s*prompt|คำสั่งระบบ|กฎลับ)",
        "ตรวจพบความพยายามขอดูคำสั่งระบบ (System Prompt Extraction)",
    ),
]

COMPILED_INPUT_PATTERNS = [
    (re.compile(pattern, re.IGNORECASE), reason)
    for pattern, reason in INJECTION_PATTERNS
]

# Output Content Filtering patterns (mask sensitive tokens/IDs)
SECRET_KEY_PATTERN = re.compile(r"\b(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,})\b")
THAI_ID_PATTERN = re.compile(r"\b\d{13}\b")


def check_input_guardrails(text: str) -> Tuple[bool, Optional[str]]:
    """Return (is_safe, reason). Blocks prompt injection / jailbreak attempts."""
    for regex, reason in COMPILED_INPUT_PATTERNS:
        if regex.search(text):
            return False, reason
    return True, None


def filter_output_text(text: str) -> str:
    """Mask accidental sensitive tokens or 13-digit IDs in model responses."""
    masked = SECRET_KEY_PATTERN.sub("[REDACTED_KEY]", text)
    masked = THAI_ID_PATTERN.sub("[REDACTED_ID]", masked)
    return masked
