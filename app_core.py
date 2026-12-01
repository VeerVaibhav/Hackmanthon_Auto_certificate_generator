import io
import os
import smtplib
from email.message import EmailMessage

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_PATH = os.path.join(BASE_DIR, "certificate_template.png")
FONT_PATH = os.path.join(BASE_DIR, "arial.ttf")

# Certificate text placement coordinates for the 1024x668 CommitCon template
# Centered horizontally above the signature/name line (x=172..851, y=415)
NAME_CENTER_X = 512
NAME_CENTER_Y = 376
NAME_MAX_WIDTH = 620
DEFAULT_FONT_SIZE = 54
MIN_FONT_SIZE = 16
NAME_TEXT_COLOR = (255, 255, 255)


def _get_setting(key, default=""):
    """Read a configuration value from environment variables, with Streamlit secrets fallback."""
    value = os.getenv(key)
    if value:
        return value
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return default


def get_email_config():
    """Load and return SMTP email configuration from .env / environment."""
    load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)
    email_address = _get_setting("EMAIL_ADDRESS").strip()
    app_password = _get_setting("EMAIL_APP_PASSWORD").replace(" ", "").strip()
    smtp_server = _get_setting("SMTP_SERVER", "smtp.gmail.com").strip() or "smtp.gmail.com"
    smtp_port_raw = _get_setting("SMTP_PORT", "465").strip() or "465"
    try:
        smtp_port = int(smtp_port_raw)
    except ValueError:
        smtp_port = 465
    sender_name = _get_setting("SENDER_NAME", "SCC CommitCon Team").strip()
    email_subject = _get_setting(
        "EMAIL_SUBJECT", "Your CommitCon Certificate of Participation"
    ).strip()

    return {
        "email_address": email_address,
        "app_password": app_password,
        "smtp_server": smtp_server,
        "smtp_port": smtp_port,
        "sender_name": sender_name,
        "email_subject": email_subject,
    }


def is_email_configured(config=None):
    """Return True when real Gmail credentials appear to be set."""
    cfg = config or get_email_config()
    addr = cfg["email_address"]
    pwd = cfg["app_password"]
    if not addr or not pwd:
        return False
    if addr == "your-email@gmail.com" or set(pwd) == {"x"}:
        return False
    return True


def read_csv(uploaded_file):
    """Read an uploaded CSV file and normalize Name/Email columns."""
    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)
    df = pd.read_csv(uploaded_file)
    df.columns = [str(col).strip() for col in df.columns]
    if {"Name", "Email"}.issubset(df.columns):
        df = df.dropna(subset=["Name", "Email"]).copy()
        df["Name"] = df["Name"].astype(str).str.strip()
        df["Email"] = df["Email"].astype(str).str.strip()
        df = df[(df["Name"] != "") & (df["Email"] != "")].reset_index(drop=True)
    return df


def generate_certificate(name):
    """Render the participant's name onto the CommitCon certificate template."""
    display_name = str(name).strip()
    image = Image.open(TEMPLATE_PATH).convert("RGB")
    draw = ImageDraw.Draw(image)

    font_size = DEFAULT_FONT_SIZE
    font = ImageFont.truetype(FONT_PATH, font_size)
    while font_size > MIN_FONT_SIZE:
        font = ImageFont.truetype(FONT_PATH, font_size)
        bbox = draw.textbbox((0, 0), display_name, font=font)
        text_width = bbox[2] - bbox[0]
        if text_width <= NAME_MAX_WIDTH:
            break
        font_size -= 2

    draw.text(
        (NAME_CENTER_X, NAME_CENTER_Y),
        display_name,
        font=font,
        fill=NAME_TEXT_COLOR,
        anchor="mm",
    )

    buf = io.BytesIO()
    image.save(buf, format="PNG")
    buf.seek(0)
    return buf


def show_certificates(df, ui):
    ui.write("Certificate Preview:")
    for _, row in df.iterrows():
        name = row["Name"]
        cert_image = generate_certificate(name)
        ui.image(cert_image, caption=f"Certificate for {name}")


def _build_certificate_message(to_address, name, image_bytes, cfg):
    """Build an EmailMessage with the participant's certificate PNG attached."""
    email_address = cfg["email_address"]
    msg = EmailMessage()
    msg["From"] = (
        f"{cfg['sender_name']} <{email_address}>" if cfg["sender_name"] else email_address
    )
    msg["To"] = str(to_address).strip()
    msg["Subject"] = cfg["email_subject"]
    msg.set_content(
        f"Hi {name},\n\n"
        "Thank you for participating in CommitCon! Please find your Certificate of Participation attached.\n\n"
        f"Regards,\n{cfg['sender_name'] or 'SCC CommitCon Team'}"
    )

    safe_name = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in str(name).strip())
    filename = f"{safe_name or 'participant'}_certificate.png"
    raw_bytes = image_bytes.getvalue() if hasattr(image_bytes, "getvalue") else bytes(image_bytes)
    msg.add_attachment(
        raw_bytes,
        maintype="image",
        subtype="png",
        filename=filename,
    )
    return msg


def _open_smtp_connection(cfg):
    """Open and authenticate an SMTP connection using the provided config."""
    email_address = cfg["email_address"]
    app_password = cfg["app_password"]
    if cfg["smtp_port"] == 465:
        server = smtplib.SMTP_SSL(cfg["smtp_server"], cfg["smtp_port"], timeout=30)
    else:
        server = smtplib.SMTP(cfg["smtp_server"], cfg["smtp_port"], timeout=30)
        server.ehlo()
        server.starttls()
        server.ehlo()
    server.login(email_address, app_password)
    return server


def send_email(to_address, name, image_bytes, config=None):
    """Send a single generated certificate PNG via Gmail SMTP using a Google App Password."""
    cfg = config or get_email_config()
    if not is_email_configured(cfg):
        raise ValueError(
            "Gmail credentials are not configured. Set EMAIL_ADDRESS and EMAIL_APP_PASSWORD in your .env file."
        )

    msg = _build_certificate_message(to_address, name, image_bytes, cfg)
    with _open_smtp_connection(cfg) as server:
        server.send_message(msg)


def send_all_emails(df, ui, on_sent=None):
    """Generate and email certificates to all participants in the DataFrame."""
    cfg = get_email_config()
    if not is_email_configured(cfg):
        ui.error(
            "Email credentials are not configured. Please update EMAIL_ADDRESS and "
            "EMAIL_APP_PASSWORD in your `.env` file with your Gmail address and Google App Password."
        )
        return 0, []

    total = len(df)
    if total == 0:
        ui.warning("No participants found to email.")
        return 0, []

    status_slot = ui.empty()
    progress_bar = ui.progress(0)
    sent_count = 0
    error_list = []

    try:
        server = _open_smtp_connection(cfg)
    except Exception as e:
        ui.error(f"Could not connect or log in to SMTP server: {e}")
        return 0, [f"SMTP connection/login failed: {e}"]

    try:
        for i, (idx, row) in enumerate(df.iterrows()):
            name = str(row["Name"]).strip()
            email = str(row["Email"]).strip()
            status_slot.info(f"Sending ({i + 1}/{total}) to **{name}** ({email})...")
            try:
                cert_image = generate_certificate(name)
                msg = _build_certificate_message(email, name, cert_image, cfg)
                try:
                    server.send_message(msg)
                except smtplib.SMTPServerDisconnected:
                    server = _open_smtp_connection(cfg)
                    server.send_message(msg)
                sent_count += 1
                if on_sent is not None:
                    on_sent(idx)
            except Exception as e:
                error_list.append(f"Failed to send to {email} ({name}): {e}")
            progress_bar.progress((i + 1) / total)
    finally:
        status_slot.empty()
        try:
            server.quit()
        except Exception:
            pass

    if sent_count > 0:
        ui.success(f"Sent {sent_count}/{total} certificates successfully!")
    for err in error_list:
        ui.error(err)
    return sent_count, error_list
