import streamlit as st
import metrics
import history

st.set_page_config(page_title="Sentinel", layout="wide")
st.title("🛡️ Project Sentinel")


@st.fragment(run_every=2)
def approval_panel():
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


approval_panel()

try:
    container = metrics.get_container()
    cpu = metrics.get_cpu(container)
    lat = metrics.get_latency()
    healthy = lat is not None and cpu < 80 and lat < 0.025
except Exception:
    cpu, lat, healthy = 0.0, None, False

col1, col2, col3 = st.columns(3)
col1.metric("Service", "🟢 Healthy" if healthy else "🔴 Unhealthy")
col2.metric("CPU", f"{cpu:.1f}%")
col3.metric("Latency", f"{lat}s" if lat is not None else "No response")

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
    )
else:
    st.info("No incidents yet.")

if st.button("🔄 Refresh"):
    st.rerun()