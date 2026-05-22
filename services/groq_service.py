import json
import logging
import httpx
from typing import Dict, Any
from models.schemas import settings

logger = logging.getLogger("GroqService")
logging.basicConfig(level=logging.INFO)

class GroqService:
    """
    Interfaces with Groq REST API using model qwen/qwen3-32b.
    Falls back gracefully to a keyword heuristics engine if offline or unconfigured.
    """
    def __init__(self):
        self.api_url = "https://api.groq.com/openai/v1/chat/completions"
        self.model = settings.GROQ_MODEL

    async def analyze_email(self, subject: str, body: str) -> Dict[str, Any]:
        """
        Analyzes the subject and body of an email to determine priority, reason, and reminder plan.
        """
        if not settings.is_groq_configured:
            logger.warning("Groq API Key is not configured. Falling back to local rule-based classifier.")
            return self._local_rule_analysis(subject, body, "Groq API Key is unconfigured (Local Keyword Rules fallback).")

        headers = {
            "Authorization": f"Bearer {settings.GROQ_API_KEY}",
            "Content-Type": "application/json"
        }

        prompt = f"""
Analyze the following email and categorize its priority into High, Medium, or Low based on these Priority Rules:

Priority Rules:
- High: Requires urgent attention (e.g. deadline, payment due, urgent, ASAP, meeting).
  Plan parameters: notify_immediately=true, repeat_interval="1 hour"
- Medium: Standard updates or follow-up items (e.g. follow-up, scheduled tasks, updates).
  Plan parameters: notify_immediately=false, repeat_interval="daily"
- Low: Informational, promotions, newsletters (e.g. newsletter, advertisement, promotions).
  Plan parameters: notify_immediately=false, repeat_interval="none"

EMAIL DETAILS:
Subject: {subject}
Content:
{body}

RESPONSE FORMAT:
You MUST reply with a raw, valid JSON object ONLY. Do NOT include markdown blocks, backticks, or text before/after.

Required JSON Structure:
{{
  "priority": "High" | "Medium" | "Low",
  "reason": "Clear explanation of why it has this priority.",
  "plan": {{
    "notify_immediately": true | false,
    "repeat_interval": "1 hour" | "daily" | "none"
  }}
}}
"""

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are an intelligent email assistant. You respond only with structured JSON representing priority planning."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.1,
            "response_format": {"type": "json_object"}
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(self.api_url, headers=headers, json=payload)
                
                if response.status_code != 200:
                    logger.error(f"Groq API error ({response.status_code}): {response.text}")
                    return self._local_rule_analysis(subject, body, f"Groq API error ({response.status_code}).")

                data = response.json()
                raw_content = data["choices"][0]["message"]["content"].strip()
                
                # Safe JSON Parse
                parsed = self._parse_json(raw_content)
                logger.info(f"Groq classified email priority as: {parsed.get('priority')}")
                return parsed

        except Exception as e:
            logger.error(f"Groq service connection failed: {e}. Using rule-based fallback.")
            return self._local_rule_analysis(subject, body, f"Error connecting to Groq API ({str(e)}).")

    def _parse_json(self, content: str) -> Dict[str, Any]:
        clean = content
        if clean.startswith("```"):
            lines = clean.split("\n")
            if lines[0].startswith("```json") or lines[0].startswith("```"):
                lines = lines[1:]
            if lines[-1].strip() == "```":
                lines = lines[:-1]
            clean = "\n".join(lines).strip()
        return json.loads(clean)

    def _local_rule_analysis(self, subject: str, body: str, fallback_msg: str) -> Dict[str, Any]:
        combined = f"{subject} {body}".lower()
        
        # High Priority keywords
        high_kws = ["urgent", "deadline", "meeting", "payment due", "asap", "invoice due", "action required"]
        # Medium Priority keywords
        medium_kws = ["follow-up", "updates", "scheduled tasks", "sync", "status check"]

        # Low is the fallback priority if no high/medium matches or if matches low keywords
        low_kws = ["newsletter", "promotion", "advertisement", "coupon", "discount", "off", "sale"]

        # Demote keywords (e.g. extension, cancellation, delay)
        demote_kws = ["extended", "postponed", "delayed", "cancelled", "cancel", "rescheduled"]

        is_high = any(kw in combined for kw in high_kws)
        is_medium = any(kw in combined for kw in medium_kws)
        is_low = any(kw in combined for kw in low_kws)
        should_demote = any(kw in combined for kw in demote_kws)

        if is_high and not should_demote:
            priority = "High"
            reason = f"Urgent action items or deadlines detected in text. [{fallback_msg}]"
            notify_immediately = True
            repeat_interval = "1 hour"
        elif is_medium or (is_high and should_demote):
            priority = "Medium"
            reason = f"Standard follow-up, updates, or rescheduled event detected. [{fallback_msg}]"
            notify_immediately = False
            repeat_interval = "daily"
        else:
            priority = "Low"
            reason = f"Identified as standard update, promotion, or newsletter. [{fallback_msg}]"
            notify_immediately = False
            repeat_interval = "none"

        return {
            "priority": priority,
            "reason": reason,
            "plan": {
                "notify_immediately": notify_immediately,
                "repeat_interval": repeat_interval
            }
        }

# Global singleton
groq_service = GroqService()
