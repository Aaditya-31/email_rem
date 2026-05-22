import logging
from typing import Dict, Any
from services.groq_service import groq_service
from database.mongodb import db_manager
from models.schemas import EmailInput

logger = logging.getLogger("PlannerAgent")
logging.basicConfig(level=logging.INFO)

class PlannerAgent:
    """
    Planner Agent analyzes raw subject/body using Qwen3-32B on Groq,
    classifies priority, and drafts a notification schedule.
    """
    def __init__(self):
        self.groq = groq_service

    async def plan_email_reminder(self, email: EmailInput) -> Dict[str, Any]:
        """
        Receives email details, runs classification, logs the event, and returns priority + plan.
        """
        logger.info(f"Planner Agent starting analysis on email: '{email.subject}'")
        await db_manager.log_system_event(
            agent="Planner Agent",
            action="Plan Started",
            details=f"Analyzing email input. Subject: '{email.subject}'"
        )

        try:
            analysis = await self.groq.analyze_email(
                subject=email.subject,
                body=email.body
            )

            priority = analysis.get("priority", "Low")
            reason = analysis.get("reason", "No reason provided")
            plan = analysis.get("plan", {"notify_immediately": False, "repeat_interval": "none"})

            await db_manager.log_system_event(
                agent="Planner Agent",
                action="Plan Completed",
                details=f"Priority classified: '{priority}'. Plan: {plan}. Reason: {reason[:100]}..."
            )

            return {
                "priority": priority,
                "reason": reason,
                "plan": plan
            }

        except Exception as e:
            error_msg = f"Planner Agent failed during analysis: {str(e)}"
            logger.error(error_msg)
            await db_manager.log_system_event("Planner Agent", "Plan Error", error_msg)
            
            # Safe default fallback
            return {
                "priority": "Low",
                "reason": f"Planner encountered error. Fallback. Error: {str(e)}",
                "plan": {
                    "notify_immediately": False,
                    "repeat_interval": "none"
                }
            }

# Global singleton
planner_agent = PlannerAgent()
