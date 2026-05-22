import logging
import datetime
from typing import Optional, Dict, Any, List
from motor.motor_asyncio import AsyncIOMotorClient
from models.schemas import settings

logger = logging.getLogger("Database")
logging.basicConfig(level=logging.INFO)

class MongoDBConnector:
    """
    MongoDB connection manager using Motor (async driver).
    Falls back cleanly to an In-Memory local memory store if MongoDB is offline.
    """
    def __init__(self):
        self.client: Optional[AsyncIOMotorClient] = None
        self.db = None
        self.emails_col = None
        self.logs_col = None
        self.is_connected = False
        
        # Local in-memory failsafe lists
        self._in_memory_emails: List[Dict[str, Any]] = []
        self._in_memory_logs: List[Dict[str, Any]] = []

    async def connect(self):
        """Attempts to connect and ping MongoDB, else falls back to in-memory mode."""
        try:
            logger.info(f"Connecting to MongoDB at URI: {settings.MONGODB_URI}")
            self.client = AsyncIOMotorClient(settings.MONGODB_URI, serverSelectionTimeoutMS=2000)
            self.db = self.client[settings.MONGODB_DB_NAME]
            
            self.emails_col = self.db["emails"]
            self.logs_col = self.db["logs"]

            # Validate connection by pinging
            await self.client.admin.command('ping')
            self.is_connected = True
            logger.info("MongoDB connected successfully. Persistent DB storage activated.")
            await self.log_system_event("System", "Database Connection Success", "Connected to local MongoDB.")
        except Exception as e:
            self.is_connected = False
            logger.warning(
                f"MongoDB connection failed ({e}). "
                "Failsafe mode activated: all data will be cached dynamically in-memory!"
            )
            # Log local startup event
            await self.log_system_event(
                "System", 
                "Failsafe Activated", 
                "Application is running in-memory without persistent MongoDB storage."
            )

    async def disconnect(self):
        if self.client and self.is_connected:
            self.client.close()
            logger.info("MongoDB connection closed.")

    async def log_system_event(self, agent: str, action: str, details: str):
        """Logs an event both to local stdout and to database/memory logs."""
        timestamp = datetime.datetime.utcnow()
        logger.info(f"[{agent}] - {action}: {details}")
        
        log_payload = {
            "agent": agent,
            "action": action,
            "details": details,
            "timestamp": timestamp
        }

        if self.is_connected and self.logs_col is not None:
            try:
                await self.logs_col.insert_one(log_payload)
            except Exception as e:
                logger.error(f"Failed to write log to MongoDB: {e}")
                self._in_memory_logs.append(log_payload)
        else:
            log_payload["_id"] = f"mem-log-{len(self._in_memory_logs) + 1}"
            self._in_memory_logs.append(log_payload)

    async def save_email_record(self, email_doc: Dict[str, Any]) -> str:
        """Saves processed email + plan result to DB or in-memory, returning the ID."""
        email_doc["received_at"] = email_doc.get("received_at") or datetime.datetime.utcnow()
        
        if self.is_connected and self.emails_col is not None:
            try:
                res = await self.emails_col.insert_one(email_doc)
                return str(res.inserted_id)
            except Exception as e:
                logger.error(f"Failed to write email record to MongoDB: {e}")
        
        # In-memory storage fallback
        email_id = f"mem-email-{len(self._in_memory_emails) + 1}"
        email_doc["_id"] = email_id
        self._in_memory_emails.append(email_doc)
        return email_id

    async def get_history(self, limit: int = 50) -> Dict[str, List[Dict[str, Any]]]:
        """Fetches history of processed emails and logs."""
        emails_list = []
        logs_list = []

        if self.is_connected and self.emails_col is not None and self.logs_col is not None:
            try:
                emails_cursor = self.emails_col.find().sort("received_at", -1).limit(limit)
                async for doc in emails_cursor:
                    doc["_id"] = str(doc["_id"])
                    if isinstance(doc.get("received_at"), datetime.datetime):
                        doc["received_at"] = doc["received_at"].isoformat()
                    emails_list.append(doc)

                logs_cursor = self.logs_col.find().sort("timestamp", -1).limit(limit)
                async for doc in logs_cursor:
                    doc["_id"] = str(doc["_id"])
                    if isinstance(doc.get("timestamp"), datetime.datetime):
                        doc["timestamp"] = doc["timestamp"].isoformat()
                    logs_list.append(doc)
                
                return {"emails": emails_list, "logs": logs_list}
            except Exception as e:
                logger.error(f"MongoDB history read failed: {e}. Falling back to in-memory cache.")

        # Fallback to local memory lists (newest first)
        for doc in reversed(self._in_memory_emails[-limit:]):
            c_doc = doc.copy()
            if isinstance(c_doc.get("received_at"), datetime.datetime):
                c_doc["received_at"] = c_doc["received_at"].isoformat()
            emails_list.append(c_doc)

        for doc in reversed(self._in_memory_logs[-limit:]):
            c_doc = doc.copy()
            if isinstance(c_doc.get("timestamp"), datetime.datetime):
                c_doc["timestamp"] = c_doc["timestamp"].isoformat()
            logs_list.append(c_doc)

        return {"emails": emails_list, "logs": logs_list}

# Global singleton connection manager
db_manager = MongoDBConnector()
