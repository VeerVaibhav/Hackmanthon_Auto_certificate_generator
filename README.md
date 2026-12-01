# Certificate Automation Tool

This Streamlit app automates the process of generating personalized CommitCon certificates from a CSV file containing participant names and emails, previewing them, and sending the certificates by email via Gmail SMTP using a Google App Password.

## Features

- Upload CSV with `Name` and `Email` columns
- Generate centered, auto-sized certificates on the CommitCon template (`1024x668`)
- Preview all generated certificates in the app
- Send certificates via Gmail SMTP (`smtplib`) with Google App Passwords and progress feedback

---

## How to Run Locally

1. Clone the repository:
   ```bash
   git clone https://github.com/VeerVaibhav/Hackmanthon_Auto_certificate_generator.git
   cd Hackmanthon_Auto_certificate_generator
   ```

2. Create a virtual environment (optional but recommended) and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure your `.env` file with your Gmail address and Google App Password:
   - Copy `.env.example` to `.env` (or edit the existing `.env` file).
   - Enable **2-Step Verification** on your Google Account.
   - Generate a 16-character **App Password** at <https://myaccount.google.com/apppasswords>.
   - Update `.env`:
     ```env
     EMAIL_ADDRESS=your-email@gmail.com
     EMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
     SMTP_SERVER=smtp.gmail.com
     SMTP_PORT=465
     SENDER_NAME=SCC CommitCon Team
     EMAIL_SUBJECT=Your CommitCon Certificate of Participation
     ```

4. Run the app:
   ```bash
   streamlit run app_frontend.py
   ```

5. Upload your CSV file (see `Sample_participants.csv` for the expected format) to preview and send certificates.

---

## Project Structure

- `app_core.py`: Core functions for `.env` loading, CSV processing, certificate generation, and Gmail SMTP email sending.
- `app_frontend.py`: Streamlit frontend UI for uploading files, previewing certificates, and sending emails.
- `certificate_template.png`: CommitCon Certificate of Participation template (`1024x668`).
- `arial.ttf`: Font file used to render participant names.
- `.env.example`: Safe template showing required environment variables.
- `.env`: (Gitignored) Local file holding your private Gmail address and Google App Password.
- `requirements.txt`: Required Python packages.
- `.gitignore`: Files and folders excluded from GitHub (including `.env`).

---

## Security Note

Never commit your `.env` file or Google App Password to GitHub. `.env` is already listed in `.gitignore`.
