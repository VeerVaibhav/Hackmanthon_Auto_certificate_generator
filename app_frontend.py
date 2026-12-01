import os
import streamlit as st

from app_core import (
    get_email_config,
    is_email_configured,
    read_csv,
    send_all_emails,
    show_certificates,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_PATH = os.path.join(BASE_DIR, "certificate_template.png")

st.set_page_config(page_title="Certificate Automation", page_icon="🎓", layout="wide")

st.title("🎓 Certificate Automation Tool")

email_cfg = get_email_config()

# Sidebar for instructions and email config status
with st.sidebar:
    st.header("Instructions")
    st.markdown("""
    1. Configure `EMAIL_ADDRESS` and `EMAIL_APP_PASSWORD` in `.env`
    2. Upload a CSV file with two columns: `Name` and `Email`
    3. Preview the uploaded data on the main page
    4. Review the generated certificates below the data preview
    5. Click the **Send to All** button to email certificates to participants
    6. Watch the progress bar while sending emails
    """)

    st.divider()
    st.subheader("Email Status")
    if is_email_configured(email_cfg):
        st.success(f"Configured: `{email_cfg['email_address']}`")
    else:
        st.warning("Set `EMAIL_ADDRESS` and `EMAIL_APP_PASSWORD` in `.env` before sending emails.")

# Layout columns for uploader and preview
col1, col2 = st.columns([3, 1])

with col1:
    uploaded_file = st.file_uploader("Upload CSV file (Name and Email)", type=["csv"], key="csv_uploader")
    if uploaded_file:
        df = read_csv(uploaded_file)
        if df.empty:
            st.warning("Uploaded CSV is empty! Please check your file.")
        elif not {"Name", "Email"}.issubset(df.columns):
            st.error("CSV must contain `Name` and `Email` columns.")
        else:
            st.write("Here is a preview of your data:")
            st.dataframe(df)
            show_certificates(df, st)
            if st.button("Send to All"):
                send_all_emails(df, st)
    else:
        st.info("Please upload a CSV file to get started.")

with col2:
    st.image(TEMPLATE_PATH, caption="Certificate Template Preview", use_container_width=True)
