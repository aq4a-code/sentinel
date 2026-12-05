import streamlit as st
import metrics
import history

st.set_page_config(page_title="Sentinel", page_icon="🛡️", layout="wide")
st.title("🛡️ Project Sentinel")
st.caption("AI autonomous operations: detect → diagnose → approve → recover → verify")


@st.fragment(run_every=2)
def approval_panel():
    st.subheader("Human approval")
    pending = history.get_pending()
    if pending:
        a_id, a_time, a_action, a_cause = pending
        st.warning(f"🚨 Sentinel wants to run: {a_action}")
        st.write(f"**Why:** {a_cause}")
        c1, c2 = st.columns(2)
        if c1.button("✅ Approve", key=f"approve_{a_id}"):
            history.set_decision(a_id, "approved")
            st.rerun()
        if c2.button("❌ Deny", key=f"deny_{a_id}"):
            history.set_decision(a_id, "denied")
            st.rerun()
    else:
        st.success("No actions waiting for approval.")


@st.fragment(run_every=2)
def health_panel():
    st.subheader("Service health")
    try:
        container = metrics.get_container()
        cpu = metrics.get_cpu(container)
        lat = metrics.get_latency()
        healthy = lat is not None and cpu < 80 and lat < 0.025
    except Exception:
        cpu, lat, healthy = 0.0, None, False

    if healthy:
        label = "🟢 Healthy"
        st.success("All signals normal.")
    elif lat is not None and cpu < 80:
        label = "🟠 Degraded"
        st.warning("Slow responses but CPU is normal. A restart will not fix this.")
    else:
        label = "🔴 Unhealthy"
        st.error("Service is down or CPU is overloaded.")

    c1, c2, c3 = st.columns(3)
    c1.metric("Service", label)
    c2.metric("CPU", f"{cpu:.1f}%")
    c3.metric("Latency", f"{lat}s" if lat is not None else "No response")
    st.caption("Healthy means: answers, CPU < 80%, latency < 0.025s")


@st.fragment(run_every=5)
def history_panel():
    st.subheader("Incident history")
    rows = history.get_incidents()
    if rows:
        st.dataframe(
            [
                {
                    "Time": r[0],
                    "CPU %": round(r[1], 1),
                    "Latency s": r[2],
                    "Root cause": r[3],
                    "Action": r[4],
                    "Approved": bool(r[5]),
                    "Recovered": bool(r[6]),
                }
                for r in rows
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No incidents yet.")


approval_panel()
st.divider()
health_panel()
st.divider()
history_panel()