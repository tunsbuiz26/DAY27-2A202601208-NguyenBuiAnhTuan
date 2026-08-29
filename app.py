import streamlit as st
import json
import os
from datetime import datetime
from graph import graph, AgentState

# Page Configuration
st.set_page_config(
    page_title="AI Agent Human-in-the-Loop Approval Dashboard",
    page_icon="🛡️",
    layout="wide"
)

# Custom CSS for modern visual design
st.markdown("""
    <style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #1E88E5 0%, #42A5F5 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        color: #94a3b8;
        font-size: 1rem;
        margin-bottom: 2rem;
    }
    .action-card {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 24px;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.3);
        margin-bottom: 24px;
        color: #f8fafc;
    }
    .badge-pending {
        background-color: #f59e0b;
        color: #000000;
        font-weight: 700;
        padding: 6px 14px;
        border-radius: 9999px;
        font-size: 0.85rem;
        display: inline-block;
        letter-spacing: 0.05em;
    }
    .badge-completed {
        background-color: #10b981;
        color: #ffffff;
        font-weight: 700;
        padding: 6px 14px;
        border-radius: 9999px;
        font-size: 0.85rem;
        display: inline-block;
        letter-spacing: 0.05em;
    }
    </style>
""", unsafe_allow_html=True)

# Khởi tạo compiled graph trong session_state để không bị tạo lại không cần thiết
if "graph" not in st.session_state:
    st.session_state.graph = graph

if "thread_id" not in st.session_state:
    st.session_state.thread_id = "1"

config = {"configurable": {"thread_id": st.session_state.thread_id}}

st.markdown('<div class="main-header">🛡️ Human Approval Dashboard</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Streamlit interface for Human-in-the-Loop AI Agent review and approval</div>', unsafe_allow_html=True)

# Sidebar controls
with st.sidebar:
    st.header("⚙️ Configuration")
    thread_input = st.text_input("Thread ID", value=st.session_state.thread_id)
    if thread_input != st.session_state.thread_id:
        st.session_state.thread_id = thread_input
        st.rerun()

    st.divider()
    st.subheader("🧪 Test Case Generator")
    cust_input = st.text_input("Customer ID", value="CUST001")
    action_input = st.text_input("Proposed Action", value="increase_credit_limit = 50,000,000")
    confidence_input = st.number_input("Confidence Score", min_value=0.0, max_value=1.0, value=0.91, step=0.01)
    reasoning_input = st.text_area(
        "Reasoning",
        value="Customer has high churn probability and strong repayment history. Credit increase proposed."
    )

    if st.button("🚀 Start / Run Evaluation Graph", use_container_width=True, type="primary"):
        initial_input = {
            "customer_id": cust_input,
            "proposed_action": action_input,
            "confidence_score": confidence_input,
            "reasoning": reasoning_input,
            "human_decision": None
        }
        st.session_state.graph.invoke(initial_input, config)
        st.rerun()

# Trích xuất state hiện tại bằng graph.get_state(config)
current_state = st.session_state.graph.get_state(config)

if not current_state.values:
    st.info("💡 Graph chưa có state trong thread này. Nhấp vào **'Start / Run Evaluation Graph'** trong sidebar để khởi chạy.")
else:
    values = current_state.values
    is_interrupted = bool(current_state.next)

    # Trích xuất proposed_action, confidence_score, reasoning
    customer_id = values.get("customer_id", "N/A")
    proposed_action = values.get("proposed_action", "N/A")
    confidence_score = values.get("confidence_score", 0.0)
    reasoning = values.get("reasoning", "N/A")
    human_decision = values.get("human_decision", None)

    col1, col2 = st.columns([3, 2])

    with col1:
        st.subheader("📄 Action Card")
        
        status_html = '<span class="badge-pending">PENDING APPROVAL</span>' if is_interrupted else '<span class="badge-completed">COMPLETED</span>'

        st.markdown(f"""
        <div class="action-card">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
                <span style="font-size: 1.15rem; font-weight: bold;">👤 Customer ID: <span style="color: #60a5fa;">{customer_id}</span></span>
                {status_html}
            </div>
            <hr style="border-color: #334155; margin-bottom: 16px;">
            <p style="font-size: 1rem; margin-bottom: 12px;">
                <strong>🎯 Proposed Action:</strong><br>
                <code style="font-size: 1.05rem; background-color: #0f172a; color: #38bdf8; padding: 6px 10px; border-radius: 6px; display: inline-block; margin-top: 4px;">{proposed_action}</code>
            </p>
            <p style="font-size: 1rem; margin-bottom: 12px;">
                <strong>📊 Confidence:</strong> <span style="color: #a7f3d0; font-weight: bold;">{confidence_score}</span>
            </p>
            <p style="font-size: 1rem; margin-bottom: 8px;">
                <strong>💡 Reasoning:</strong>
            </p>
            <div style="background-color: #0f172a; padding: 12px 16px; border-left: 4px solid #3b82f6; border-radius: 6px; color: #e2e8f0; font-style: italic;">
                "{reasoning}"
            </div>
        </div>
        """, unsafe_allow_html=True)

        if is_interrupted:
            st.markdown("### 🎛️ Human Operator Decision")
            
            btn_col1, btn_col2, btn_col3 = st.columns(3)

            # Approve Button
            with btn_col1:
                if st.button("✅ Approve", use_container_width=True, type="primary"):
                    st.session_state.graph.update_state(
                        config,
                        {"human_decision": "approve"}
                    )
                    st.session_state.graph.invoke(None, config)
                    st.success("Approved! Graph resumed.")
                    st.rerun()

            # Reject Button
            with btn_col2:
                if st.button("❌ Reject", use_container_width=True):
                    st.session_state.graph.update_state(
                        config,
                        {"human_decision": "reject"}
                    )
                    st.session_state.graph.invoke(None, config)
                    st.warning("Rejected! Graph resumed.")
                    st.rerun()

            # Edit Button
            with btn_col3:
                if st.button("✏️ Edit", use_container_width=True):
                    st.session_state.toggle_edit = not st.session_state.get("toggle_edit", False)

            # Render Edit Input Form when Edit is clicked
            if st.session_state.get("toggle_edit", False):
                st.info("📝 Modify proposed action before proceeding:")
                edited_val = st.text_input("Edit Action:", value=proposed_action, key="edit_action_input")
                
                if st.button("💾 Submit Edit & Resume Graph", type="primary"):
                    st.session_state.graph.update_state(
                        config,
                        {
                            "proposed_action": edited_val,
                            "human_decision": f"edited: {edited_val}"
                        }
                    )
                    st.session_state.toggle_edit = False
                    st.session_state.graph.invoke(None, config)
                    st.success("Action updated and graph resumed!")
                    st.rerun()
        else:
            st.success("✅ Graph execution complete!")
            if human_decision:
                st.info(f"Recorded Human Decision: **{human_decision}**")

    with col2:
        st.subheader("🔍 Graph State & Debug Info")
        st.json({
            "thread_id": st.session_state.thread_id,
            "next_pending_node": list(current_state.next),
            "state_values": current_state.values
        })

    st.divider()
    st.subheader("📜 Audit Logs (`audit_log.json`)")
    if os.path.exists("audit_log.json") and os.path.getsize("audit_log.json") > 0:
        try:
            with open("audit_log.json", "r", encoding="utf-8") as f:
                logs_data = json.load(f)
            if logs_data:
                st.dataframe(logs_data, use_container_width=True)
            else:
                st.caption("No audit entries yet.")
        except Exception as e:
            st.error(f"Error reading audit_log.json: {e}")
    else:
        st.caption("No audit log entries recorded yet in `audit_log.json`.")