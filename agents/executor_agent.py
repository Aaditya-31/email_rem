import logging
import datetime
from typing import Dict, Any
from database.mongodb import db_manager

logger = logging.getLogger("ExecutorAgent")
logging.basicConfig(level=logging.INFO)

class ExecutorAgent:
    """
    Executor Agent executes the proposed plan by:
    1. Preparing final notification alerts messages.
    2. Framing the reminder strategy.
    3. Persisting the results to database logs or local failsafe cache.
    """
    async def execute_plan(
        self, 
        email_data: Dict[str, Any], 
        analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Executes the planned strategy and outputs final alerts and audit trails.
        """
        subject = email_data.get("subject", "No Subject")
        body = email_data.get("body", "")
        sender = email_data.get("sender", "user@demo.com")
        received_at = email_data.get("received_at") or datetime.datetime.utcnow()

        priority = analysis.get("priority", "Low")
        reason = analysis.get("reason", "")
        plan = analysis.get("plan", {})
        notify_immediately = plan.get("notify_immediately", False)
        repeat_interval = plan.get("repeat_interval", "none")

        logger.info(f"Executor Agent executing priority plan for: '{subject}'")
        await db_manager.log_system_event(
            agent="Executor Agent",
            action="Execution Started",
            details=f"Executing plan for priority '{priority}'. Scheduled interval: {repeat_interval}"
        )

        # 1. Calculate final notification alert message based on plan
        if priority.upper() == "HIGH":
            notification = f"[IMMEDIATE ALERT] Urgent notification sent! Priority: HIGH. Reason: {reason}"
            strategy = f"Notify immediately and repeat schedule every {repeat_interval}."
        elif priority.upper() == "MEDIUM":
            notification = f"[SCHEDULED REMINDER] Task registered. Priority: MEDIUM. Reason: {reason}"
            strategy = "Daily follow-up task added to queue."
        else:
            notification = f"[ARCHIVED] Email processed silently. Priority: LOW. Reason: {reason}"
            strategy = "Archive only. No active notifications scheduled."

        # 2. Package record
        email_record = {
            "sender": sender,
            "subject": subject,
            "body": body,
            "received_at": received_at,
            "priority": priority,
            "reason": reason,
            "notification": notification,
            "strategy": strategy
        }

        # 3. Save unified record to database
        record_id = await db_manager.save_email_record(email_record)
        email_record["_id"] = record_id

        await db_manager.log_system_event(
            agent="Executor Agent",
            action="Execution Completed",
            details=f"Reminder strategy successfully registered. Notification text: '{notification[:80]}...'"
        )

        return email_record

# Global singleton
executor_agent = ExecutorAgent()
