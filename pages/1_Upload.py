import streamlit as st
import pandas as pd
import uuid
from src.database import init_db, save_payments, get_payments, clear_payments
from src.ingestion import detect_format, normalize_columns, parse_upload, validate_dataframe

st.set_page_config(page_title="Upload | Vendor Detector", page_icon="📂", layout="wide")
init_db()

EXPECTED_COLUMNS = ["date", "vendor_name", "invoice_number", "amount",
                    "department", "approver", "payment_method"]

st.title("📂 Upload Vendor Payment Data")
st.markdown("Upload a CSV file containing vendor payment records.")

existing = get_payments()
if not existing.empty:
    st.info(f"**{len(existing)} payments** currently loaded from a previous session.")
    if st.button("🗑️ Clear All Data and Start Fresh", type="secondary"):
        clear_payments()
        st.rerun()

st.markdown("---")
uploaded = st.file_uploader("Upload vendor payments CSV", type=["csv"])

if uploaded:
    file_bytes = uploaded.read()
    preview_df = pd.read_csv(__import__("io").BytesIO(file_bytes))
    preview_df = normalize_columns(preview_df)

    st.subheader("File Preview")
    st.dataframe(preview_df.head(5), width="stretch")

    auto_detected = detect_format(preview_df)

    column_mapping = None

    if not auto_detected:
        st.warning("Column names don't match the expected format. Please map your columns below.")
        st.markdown("**Map your CSV columns to the expected fields:**")

        available_cols = ["(skip)"] + list(preview_df.columns)
        mapping = {}
        col1, col2 = st.columns(2)
        with col1:
            mapping["date"] = st.selectbox("Date column *", available_cols,
                                           index=next((i for i, c in enumerate(available_cols)
                                                       if "date" in c.lower()), 0))
            mapping["vendor_name"] = st.selectbox("Vendor Name column *", available_cols,
                                                   index=next((i for i, c in enumerate(available_cols)
                                                               if "vendor" in c.lower()), 0))
            mapping["invoice_number"] = st.selectbox("Invoice Number column", available_cols,
                                                      index=next((i for i, c in enumerate(available_cols)
                                                                  if "invoice" in c.lower()), 0))
            mapping["amount"] = st.selectbox("Amount column *", available_cols,
                                             index=next((i for i, c in enumerate(available_cols)
                                                         if "amount" in c.lower() or "total" in c.lower()), 0))
        with col2:
            mapping["department"] = st.selectbox("Department column", available_cols,
                                                  index=next((i for i, c in enumerate(available_cols)
                                                              if "dept" in c.lower() or "department" in c.lower()), 0))
            mapping["approver"] = st.selectbox("Approver column", available_cols,
                                               index=next((i for i, c in enumerate(available_cols)
                                                           if "approv" in c.lower()), 0))
            mapping["payment_method"] = st.selectbox("Payment Method column", available_cols,
                                                      index=next((i for i, c in enumerate(available_cols)
                                                                  if "method" in c.lower() or "pay" in c.lower()), 0))
        column_mapping = {k: v for k, v in mapping.items() if v != "(skip)"}
    else:
        st.success("✅ Columns auto-detected — standard vendor payment format recognized.")

    st.markdown("---")
    if st.button("📥 Load Payments into Database", type="primary"):
        try:
            with st.spinner("Parsing and saving..."):
                parsed = parse_upload(file_bytes, column_mapping if not auto_detected else None)
                warnings = validate_dataframe(parsed)
                batch_id = str(uuid.uuid4())[:8]
                save_payments(parsed, batch_id)

            for w in warnings:
                st.warning(w)

            st.success(f"✅ {len(parsed)} payments loaded successfully (batch: {batch_id})")
            st.subheader("Loaded Data Preview")
            st.dataframe(parsed.head(10), width="stretch")

            col1, col2, col3 = st.columns(3)
            col1.metric("Total Payments", len(parsed))
            col2.metric("Unique Vendors", parsed["vendor_name"].nunique())
            col3.metric("Total Amount", f"${parsed['amount'].sum():,.2f}")

        except Exception as e:
            st.error(f"❌ Failed to load file: {e}")

st.markdown("---")
st.caption("Required columns: **date**, **vendor_name**, **amount**. Optional: invoice_number, department, approver, payment_method")
