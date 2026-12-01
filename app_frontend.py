import io
import os
import streamlit as st

from app_core import (
    generate_certificate,
    get_email_config,
    is_email_configured,
    read_csv,
    send_all_emails,
    send_email,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_PATH = os.path.join(BASE_DIR, "certificate_template.png")

st.set_page_config(page_title="Certificate Automation", page_icon="🎓", layout="wide")

st.title("🎓 Certificate Automation Tool")

email_cfg = get_email_config()
configured = is_email_configured(email_cfg)


@st.cache_data(show_spinner=False)
def _render_certificate_png(name: str) -> bytes:
    return generate_certificate(name).getvalue()


# Sidebar for instructions and email config status
with st.sidebar:
    st.header("Instructions")
    st.markdown("""
    1. Configure `EMAIL_ADDRESS` and `EMAIL_APP_PASSWORD` in `.env`
    2. Upload a CSV file with two columns: `Name` and `Email`
    3. Preview the uploaded data and generated certificates
    4. Click **Send** on an individual certificate or **Send to All** to email everyone
    5. Watch the progress bar and status messages
    """)

    st.divider()
    st.subheader("Email Status")
    if configured:
        st.success(f"Configured: `{email_cfg['email_address']}`")
    else:
        st.warning("Set `EMAIL_ADDRESS` and `EMAIL_APP_PASSWORD` in `.env` before sending emails.")

if "sent_records" not in st.session_state:
    st.session_state["sent_records"] = {}

# Layout columns for uploader and preview
col1, col2 = st.columns([3, 1])

with col1:
    uploaded_file = st.file_uploader("Upload CSV file (Name and Email)", type=["csv"], key="csv_uploader")
    if uploaded_file:
        df = read_csv(uploaded_file)
        if not {"Name", "Email"}.issubset(df.columns):
            st.error("CSV must contain `Name` and `Email` columns.")
        elif df.empty:
            st.warning("Uploaded CSV is empty or has no valid Name/Email rows! Please check your file.")
        else:
            file_key = f"{uploaded_file.name}:{uploaded_file.size}:{len(df)}"
            if file_key not in st.session_state["sent_records"]:
                st.session_state["sent_records"][file_key] = {}
            sent_map = st.session_state["sent_records"][file_key]

            st.write("Here is a preview of your data:")
            st.dataframe(df, width="stretch")

            action_col1, action_col2 = st.columns([1, 3])
            with action_col1:
                send_all_clicked = st.button(
                    "Send to All",
                    type="primary",
                    key=f"send_all_{file_key}",
                    width="stretch",
                )
            with action_col2:
                summary_slot = st.empty()

            bulk_feedback = st.container()
            if send_all_clicked:
                def _mark_sent(row_idx):
                    sent_map[row_idx] = True

                send_all_emails(df, bulk_feedback, on_sent=_mark_sent)

            st.divider()
            st.subheader("Certificate Preview")

            for idx, row in df.iterrows():
                name = str(row["Name"]).strip()
                email = str(row["Email"]).strip()
                cert_bytes = _render_certificate_png(name)

                with st.container(border=True):
                    img_col, info_col = st.columns([3, 1])
                    with img_col:
                        st.image(cert_bytes, caption=f"Certificate for {name}", width="stretch")
                    with info_col:
                        st.markdown(f"**{name}**")
                        st.caption(email)

                        already_sent = sent_map.get(idx, False)
                        btn_label = "Resend" if already_sent else "Send"
                        if st.button(
                            btn_label,
                            key=f"send_{file_key}_{idx}",
                            width="stretch",
                        ):
                            if not configured:
                                st.error(
                                    "Configure `EMAIL_ADDRESS` and `EMAIL_APP_PASSWORD` in `.env` first."
                                )
                            else:
                                try:
                                    with st.spinner(f"Sending to {email}..."):
                                        send_email(
                                            email,
                                            name,
                                            io.BytesIO(cert_bytes),
                                            config=email_cfg,
                                        )
                                    sent_map[idx] = True
                                    st.success(f"Sent to {email}")
                                except Exception as e:
                                    st.error(f"Failed: {e}")
                        elif already_sent:
                            st.success("Sent")

                        safe_name = "".join(
                            c if c.isalnum() or c in ("-", "_") else "_" for c in name
                        )
                        st.download_button(
                            "Download PNG",
                            data=cert_bytes,
                            file_name=f"{safe_name or 'participant'}_certificate.png",
                            mime="image/png",
                            key=f"dl_{file_key}_{idx}",
                            width="stretch",
                        )

            summary_slot.caption(
                f"Ready: {len(df)} participant(s) • Sent this session: {len(sent_map)}/{len(df)}"
            )
    else:
        st.info("Please upload a CSV file to get started.")

with col2:
    st.image(TEMPLATE_PATH, caption="Certificate Template Preview", width="stretch")
