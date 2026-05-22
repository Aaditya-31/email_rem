# Aether Email Agent: Planner-Executor Pattern (Simplified Sandbox)

An ultra-focused, production-style, asynchronous intelligent email reminder and notification agent system. The application parses manual text inputs, determines priority (`High`, `Medium`, `Low`) with reasons using **Groq (`qwen/qwen3-32b`)**, and processes actions using a **FastAPI** backend with a premium glassmorphic split-view dashboard.

---

## 1. System Design Pattern: Planner-Executor

This project isolates the **Planner–Executor Agentic Design Pattern**:

1. **Planner Agent (`agents/planner_agent.py`)**: Analyzes the subject and body to calculate priority level, reasoning, and plans. Calls **Groq** `qwen/qwen3-32b` or uses local keywords fallback rules if Groq API Key is unconfigured.
2. **Executor Agent (`agents/executor_agent.py`)**: Takes the planned parameters, frames the notification message, sets the scheduled strategy, logs details, and stores the results.

---

## 2. Directory Layout

```
project/
│
├── agents/
│   ├── planner_agent.py        # PlannerAgent priority classification using Groq
│   └── executor_agent.py       # ExecutorAgent generating notification alert messages
│
├── services/
│   └── groq_service.py         # Groq Qwen3-32B REST client + keyword rules fallback
│
├── database/
│   └── mongodb.py              # Motor MongoDB client + graceful in-memory caching fallback
│
├── routes/
│   └── api_routes.py           # Core async FastAPI endpoints: /process and /history
│
├── models/
│   └── schemas.py              # Pydantic schemas and Configurations settings
│
├── static/                     # Single page visual dashboard
│   ├── index.html              
│   ├── css/
│   │   └── style.css           
│   └── js/
│       └── app.js              
│
├── requirements.txt            
├── .env.example                
├── .env                        
└── main.py                     # Server bootstrap
```

---

## 3. Setup & Quickstart

### Prerequisites
- Python 3.10+ installed
- MongoDB installed locally and running (optional! If offline, the app automatically switches to an in-memory cache).

### Step 1: Install Dependencies
Open your shell terminal in the project directory and install the packages:
```bash
pip install -r requirements.txt
```

### Step 2: Configure Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Open `.env` and fill in your configurations:
- **Groq API Key**: `GROQ_API_KEY=your_real_key_here` (If left unconfigured, the app falls back to a deterministic rule-based keyword classifier so you can still test it out instantly!).
- **MongoDB Connection**: `MONGODB_URI=mongodb://localhost:27017`

### Step 3: Run the Application
Start the Uvicorn developer server:
```bash
python main.py
```

### Step 4: Access the System
Open your web browser and navigate to:
```
http://127.0.0.1:8000
```
This loads the **Aether Email Agent Dashboard** split-view where you can click clickable presets (High, Medium, Low) to run the agentic workflow and watch the Planner-Executor trace and realtime terminal logs live!
