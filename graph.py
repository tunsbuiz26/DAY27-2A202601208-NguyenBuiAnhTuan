# Chứa GraphState, AgentNodes, Routing, Graph compilation

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, END, START
from typing_extensions import TypedDict
import time
import json
import os
from datetime import datetime
from models import AuditEntry

class AgentState(TypedDict):
    customer_id: str
    proposed_action: str
    confidence_score: float
    reasoning: str
    human_decision: str | None

def evaluate_customer(state: AgentState):
    print("LLM Đang Đánh Giá KH...")
    time.sleep(1)
    # Giả lập logic LLM đánh giá dựa trên state nếu có hoặc mặc định
    proposed = state.get("proposed_action") if state.get("proposed_action") else "increase_credit_limit"
    confidence = state.get("confidence_score") if state.get("confidence_score") is not None else 0.91
    reasoning = state.get("reasoning") if state.get("reasoning") else "Customer has high churn probability and requests credit limit increase."
    return {
        "proposed_action": proposed,
        "confidence_score": confidence,
        "reasoning": reasoning
    }

def execute_low_risk_action(state: AgentState):
    print("Auto Execute Low Risk Action")
    time.sleep(1)
    print("Action executed:", state.get("proposed_action"))

def log_audit(entry: AuditEntry, log_file="audit_log.json"):
    logs = []
    if os.path.exists(log_file) and os.path.getsize(log_file) > 0:
        try:
            with open(log_file, "r", encoding="utf-8") as f:
                logs = json.load(f)
                if not isinstance(logs, list):
                    logs = []
        except Exception:
            logs = []
    
    logs.append(entry.model_dump())
    
    with open(log_file, "w", encoding="utf-8") as f:
        json.dump(logs, f, indent=2, ensure_ascii=False)

def execute_high_risk_action(state: AgentState):
    raw_decision = state.get("human_decision") or "reject"
    decision = str(raw_decision).lower()
    proposed_action = state.get("proposed_action", "")
    confidence = state.get("confidence_score", 0.0)
    
    if "approve" in decision:
        print(f"✅ Executing action: {proposed_action}")
    elif "reject" in decision:
        print(f"❌ Aborting action: {proposed_action} (Rejected by operator)")
    elif "edit" in decision:
        print(f"✏️ Executing edited action: {proposed_action}")
    else:
        print(f"⚠️ Aborting action: Unknown decision '{raw_decision}'")
    
    # Khởi tạo AuditEntry
    entry = AuditEntry(
        timestamp=datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        agent_id="churn-risk-agent",
        action=proposed_action,
        confidence=float(confidence),
        reviewer_id="operator_01",
        decision=str(raw_decision)
    )
    
    # Append vào audit_log.json
    log_audit(entry)
    
    return {
        "human_decision": raw_decision
    }

def route_action(state: AgentState):
    if "increase_credit_limit" in state.get('proposed_action', ''):
        return "execute_high_risk_action"
    elif state.get('confidence_score', 0) >= 0.85:
        return "execute_low_risk_action"
    elif state.get('confidence_score', 0) < 0.85:
        return "execute_high_risk_action"

memory = MemorySaver()

builder = StateGraph(AgentState)

# Add nodes
builder.add_node("evaluate_customer", evaluate_customer)
builder.add_node("execute_low_risk_action", execute_low_risk_action)
builder.add_node("execute_high_risk_action", execute_high_risk_action)

# Add edges
builder.add_edge(START, "evaluate_customer")
builder.add_conditional_edges(
    "evaluate_customer",
    route_action,
    {
        "execute_low_risk_action": "execute_low_risk_action",
        "execute_high_risk_action": "execute_high_risk_action"
    }
)
builder.add_edge("execute_low_risk_action", END)
builder.add_edge("execute_high_risk_action", END)

# Compile graph
graph = builder.compile(
    checkpointer=memory,
    interrupt_before=["execute_high_risk_action"]
)