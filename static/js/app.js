// Presets Database
const presets = {
    high: {
        subject: "URGENT: Review Contract & Q3 Roadmap - Deadline Tomorrow!",
        body: "Hi Team,\n\nPlease find attached the draft agreement for the Q3 budget roadmap. We need to finalize the signatures and send it over to the board by 10:00 AM tomorrow. This is absolutely critical and ASAP. Please review page 4 immediately.\n\nThanks,\nSarah Jenkins\nDirector of Finance"
    },
    medium: {
        subject: "Follow-up: Database migration scheduling sync",
        body: "Hi Alex,\n\nFollowing up on our sync yesterday, we need to schedule the database migration window. I've updated the tasks list in Jira. Let me know if next Tuesday at 2 AM works for the scheduled tasks, or if we need further follow-up.\n\nBest,\nAlex Rivas"
    },
    low: {
        subject: "Weekly Coding Newsletter Issue #642: AI Abstractions",
        body: "Hello Developers!\n\nWelcome to our weekly newsletter Issue #642. This week we cover:\n- Designing Planner-Executor agents using Qwen\n- Managing logs caches\n\nCheck out the curated links, tools, and code repositories below. Advertisements from our sponsors keep this newsletter free for all.\n\nCheers,\nEditorial Team"
    }
};

// Populate Preset values in inputs
function loadPreset(level) {
    const preset = presets[level];
    if (preset) {
        document.getElementById('input-subject').value = preset.subject;
        document.getElementById('input-body').value = preset.body;
        showToast(`Loaded ${level.toUpperCase()} priority preset.`, "info");
    }
}

// Global state
let state = {
    emails: [],
    logs: [],
    dbConnected: false
};

// Initial setup
document.addEventListener('DOMContentLoaded', () => {
    // Lucide Icon activation
    lucide.createIcons();

    // Load initial logs
    fetchHistory();

    // Hook Form submit listener
    const form = document.getElementById('form-process');
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const btn = document.getElementById('btn-submit');
        const originalHtml = btn.innerHTML;
        btn.innerHTML = '<i class="spin-icon" data-lucide="loader"></i> Triggering Agents...';
        btn.disabled = true;
        lucide.createIcons();

        const payload = {
            subject: document.getElementById('input-subject').value,
            body: document.getElementById('input-body').value
        };

        try {
            const res = await fetch('/api/process', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            if (!res.ok) throw new Error("API processor failed");

            const outcome = await res.json();

            // Clear placeholder and reveal result cards
            document.getElementById('trace-empty-state').classList.add('hidden');
            const traceContainer = document.getElementById('trace-container');
            traceContainer.classList.remove('hidden');

            // Populate planner cards
            const prioBadge = document.getElementById('trace-prio');
            prioBadge.innerText = outcome.priority.toUpperCase();
            prioBadge.className = `prio-badge ${outcome.priority.toLowerCase()}`;
            document.getElementById('trace-reason').innerText = outcome.reason;

            // Populate executor cards
            document.getElementById('trace-notification').innerText = outcome.notification;
            document.getElementById('trace-strategy').innerText = outcome.strategy;

            showToast(`Success: Classified priority as ${outcome.priority}!`, "success");

            // Reset form details
            form.reset();

            // Refresh statistics and history
            await fetchHistory();

        } catch (err) {
            console.error(err);
            showToast("Agent execution pipeline failed.", "error");
        } finally {
            btn.innerHTML = originalHtml;
            btn.disabled = false;
            lucide.createIcons();
        }
    });

    // Poll history every 4 seconds
    setInterval(fetchHistory, 4000);
});

// Sync records counts and logs terminal
async function fetchHistory() {
    try {
        const res = await fetch('/api/history');
        if (!res.ok) return;

        const data = await res.json();
        state.emails = data.emails || [];
        state.logs = data.logs || [];
        state.dbConnected = data.db_connected;

        updateHealthIndicators();
        updateCounters();
        renderAuditTerminal();

    } catch (err) {
        console.warn("FastAPI polling offline: ", err);
    }
}

// Update Top indicators
function updateHealthIndicators() {
    const mongoInd = document.getElementById('mongo-status');
    const groqInd = document.getElementById('groq-status');

    if (state.dbConnected) {
        mongoInd.className = "status-indicator online";
        mongoInd.querySelector('.lbl').innerText = "ONLINE";
    } else {
        mongoInd.className = "status-indicator offline";
        mongoInd.querySelector('.lbl').innerText = "IN-MEMORY FALLBACK";
    }

    // Heuristically check if Groq successfully parsed or unconfigured
    const hasUnconfiguredGroq = state.logs.some(l => l.details && l.details.includes("API Key is unconfigured"));
    
    if (hasUnconfiguredGroq) {
        groqInd.className = "status-indicator offline";
        groqInd.querySelector('.lbl').innerText = "RULE FALLBACK";
    } else {
        groqInd.className = "status-indicator online";
        groqInd.querySelector('.lbl').innerText = "ACTIVE";
    }
}

// Update Stats counters cards
function updateCounters() {
    document.getElementById('stat-emails').innerText = state.emails.length;
    
    const high = state.emails.filter(e => e.priority.toLowerCase() === 'high').length;
    const med = state.emails.filter(e => e.priority.toLowerCase() === 'medium').length;
    const low = state.emails.filter(e => e.priority.toLowerCase() === 'low').length;

    document.getElementById('stat-high').innerText = high;
    document.getElementById('stat-med').innerText = med;
    document.getElementById('stat-low').innerText = low;
}

// Render Retro audit logs terminal
function renderAuditTerminal() {
    const term = document.getElementById('audit-logs-terminal');
    const countBadge = document.getElementById('logs-count');
    
    countBadge.innerText = `${state.logs.length} events`;

    if (state.logs.length === 0) {
        term.innerHTML = `<div class="log-line system">[System] Waiting for logs...</div>`;
        return;
    }

    const shouldScroll = term.scrollHeight - term.clientHeight <= term.scrollTop + 30;

    term.innerHTML = '';
    
    // Sort chronologically ascending
    const sortedLogs = [...state.logs].reverse();

    sortedLogs.forEach(log => {
        const line = document.createElement('div');
        let agentClass = '';

        if (log.agent.toLowerCase().includes('planner')) {
            agentClass = 'planner';
        } else if (log.agent.toLowerCase().includes('executor')) {
            agentClass = 'executor';
        } else if (log.agent.toLowerCase().includes('system')) {
            agentClass = 'system';
        }

        if (log.action.includes("Error") || log.details.toLowerCase().includes("failed")) {
            agentClass = 'error';
        }

        const date = new Date(log.timestamp);
        const timeStr = date.toLocaleTimeString();

        line.className = `log-line ${agentClass}`;
        line.innerText = `[${timeStr}] [${log.agent.toUpperCase()}] - ${log.action}: ${log.details}`;
        term.appendChild(line);
    });

    if (shouldScroll) {
        term.scrollTop = term.scrollHeight;
    }
}

// Sliding toast trigger
function showToast(message, type = 'success') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    
    let iconName = 'check-circle';
    if (type === 'error') iconName = 'alert-octagon';
    if (type === 'info') iconName = 'info';

    toast.innerHTML = `
        <i data-lucide="${iconName}"></i>
        <span>${message}</span>
    `;
    
    container.appendChild(toast);
    lucide.createIcons();

    setTimeout(() => {
        toast.style.animation = 'toastIn 0.3s reverse forwards';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}
