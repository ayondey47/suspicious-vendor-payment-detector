import streamlit as st

st.set_page_config(
    page_title="Suspicious Vendor Payment Detector",
    page_icon="🔍",
    layout="wide"
)

st.title("🔍 Suspicious Vendor Payment Detector")
st.markdown("""
Detect accounts payable fraud and suspicious vendor patterns using rule-based scoring
and ML anomaly detection.

**Workflow:**
1. **Upload** — Load vendor payment data (CSV)
2. **Score** — Run AP fraud + vendor identity detection pipeline
3. **Review** — Investigate flagged payments and record analyst decisions
4. **Analytics** — Explore risk patterns, vendor velocity, and distributions
5. **Export** — Download a color-coded Excel report

Use the sidebar to navigate between pages.
""")

st.markdown("---")
col1, col2, col3 = st.columns(3)
col1.info("**AP Fraud Rules**\nDuplicate invoices, split payments, round amounts, weekend payments")
col2.info("**Vendor Identity**\nFuzzy name matching, new vendor large payments, sequential invoices")
col3.info("**ML Anomaly Detection**\nIsolation Forest on payment features to catch unusual patterns")
