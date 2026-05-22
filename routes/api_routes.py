import logging
from fastapi import APIRouter, HTTPException
from models.schemas import EmailInput, EmailResponse
from agents.planner_agent import planner_agent
from agents.executor_agent import executor_agent
from database.mongodb import db_manager

router = APIRouter(prefix="/api")

logger = logging.getLogger("APIRoutes")
logging.basicConfig(level=logging.INFO)

@router.post("/process", response_model=EmailResponse)
async def process_email(email_input: EmailInput):
    """
    Receives manual subject and body details, invokes the Planner Agent
    for classification, and triggers the Executor Agent for strategy and logs.
    """
    logger.info(f"Received manual email injection: '{email_input.subject}'")
    await db_manager.log_system_event(
        agent="System",
        action="Manual Input Received",
        details=f"Subject: '{email_input.subject}'"
    )

    try:
        # 1. Planner analyzes priority and plan
        analysis = await planner_agent.plan_email_reminder(email_input)

        # 2. Executor executes strategy and persists record
        outcome = await executor_agent.execute_plan(
            email_data={
                "subject": email_input.subject,
                "body": email_input.body,
                "sender": email_input.sender,
                "received_at": email_input.received_at
            },
            analysis=analysis
        )

        return outcome

    except Exception as e:
        logger.error(f"Error during email processing lifecycle: {e}")
        await db_manager.log_system_event("System", "Process Error", f"Lifecycle crashed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Agent workflow failed: {str(e)}")

@router.get("/history")
async def get_history():
    """
    Returns consolidated history of analyzed emails and database logs.
    """
    try:
        history_data = await db_manager.get_history()
        history_data["db_connected"] = db_manager.is_connected
        return history_data
    except Exception as e:
        logger.error(f"Failed to fetch history: {e}")
        raise HTTPException(status_code=500, detail=f"Database read failed: {str(e)}")
