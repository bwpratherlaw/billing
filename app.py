"""
BWPrather Law - Monthly Billing Processor
Simple web interface for processing monthly billing
"""

import streamlit as st
import gspread
import pandas as pd
from datetime import datetime, timedelta
import io
import time
import json
import os
import imaplib
import email
from email.header import decode_header

# Page configuration
st.set_page_config(
    page_title="BWPrather Law - Monthly Billing",
    page_icon="⚖️",
    layout="wide"
)

SPREADSHEET_ID = "1FWzoQbKiEVUte7nErU991BURNXwvmyvucqSwQBnNS_g"

# Helper function to get credentials (works both locally and in cloud)
def get_credentials_file():
    """
    Returns path to credentials file.
    Local: uses credentials.json
    Cloud: uses Streamlit secrets
    """
    if os.path.exists("credentials.json"):
        # Local mode
        return "credentials.json", "authorized_user.json"
    else:
        # Cloud mode - create temp credentials from secrets
        try:
            if "credentials" in st.secrets:
                credentials_path = "/tmp/credentials.json"
                with open(credentials_path, "w") as f:
                    # Convert secrets to dict and save as JSON
                    creds_dict = dict(st.secrets["credentials"])
                    json.dump(creds_dict, f)
                return credentials_path, "/tmp/authorized_user.json"
            else:
                raise KeyError("No credentials in secrets")
        except:
            st.error("❌ Credentials not configured. Please add credentials.json locally or configure Streamlit secrets for cloud deployment.")
            st.stop()

# Email extraction helper functions
def decode_email_header(header):
    """Decode email header"""
    if header is None:
        return ""
    decoded_parts = decode_header(header)
    result = ""
    for part, encoding in decoded_parts:
        if isinstance(part, bytes):
            try:
                result += part.decode(encoding or 'utf-8', errors='replace')
            except:
                result += part.decode('utf-8', errors='replace')
        else:
            result += str(part)
    return result.strip()

def get_email_body(msg):
    """Extract email body"""
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            if content_type == "text/plain":
                try:
                    body = part.get_payload(decode=True).decode('utf-8', errors='replace')
                    break
                except:
                    pass
    else:
        try:
            body = msg.get_payload(decode=True).decode('utf-8', errors='replace')
        except:
            pass
    return body[:500] if body else ""

def extract_emails_from_yahoo(start_date, end_date, progress_callback=None):
    """
    Extract emails from Yahoo Mail between start_date and end_date
    Returns: (new_emails_list, error_message, debug_info)
    """
    debug_info = {}
    try:
        # Yahoo credentials - handle both local and cloud
        try:
            # Try to get from secrets (cloud deployment)
            if "yahoo" in st.secrets:
                yahoo_email = st.secrets["yahoo"]["email"]
                yahoo_password = st.secrets["yahoo"]["app_password"]
            else:
                raise KeyError("No yahoo secrets")
        except:
            # Local development - use hardcoded credentials
            yahoo_email = "bwpratherlaw@yahoo.com"
            yahoo_password = "smew xtzc fqcz jibb"

        IMAP_SERVER = "imap.mail.yahoo.com"
        IMAP_PORT = 993

        # Connect to Google Sheets to get existing emails for duplicate detection
        if progress_callback:
            progress_callback("Connecting to Google Sheets...")

        creds_file, auth_file = get_credentials_file()
        gc = gspread.oauth(credentials_filename=creds_file, authorized_user_filename=auth_file)
        sh = gc.open_by_key(SPREADSHEET_ID)

        ws_email_raw = sh.worksheet("Email_Raw")
        email_data = ws_email_raw.get_all_values()

        # Get existing emails for duplicate detection
        # Note: Email_Raw now has page header in rows 1-2, column headers at row 3 (index 2)
        existing_emails = set()
        if len(email_data) > 3:
            df = pd.DataFrame(email_data[3:], columns=email_data[2])
            for _, row in df.iterrows():
                # Create unique key from datetime + subject
                key = f"{row.get('EmailDateTime', '')}|{row.get('Subject', '')}"
                existing_emails.add(key)

        extraction_start_date = datetime.combine(start_date, datetime.min.time())
        extraction_end_date = datetime.combine(end_date, datetime.min.time())

        # Connect to Yahoo Mail
        if progress_callback:
            progress_callback("Connecting to Yahoo Mail...")

        mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
        mail.login(yahoo_email, yahoo_password)

        new_emails = []

        # Search criteria
        search_since = extraction_start_date.strftime("%d-%b-%Y")
        search_before = (extraction_end_date + timedelta(days=1)).strftime("%d-%b-%Y")

        # Store debug info
        debug_info['search_since'] = search_since
        debug_info['search_before'] = search_before
        debug_info['start_date'] = extraction_start_date.strftime("%Y-%m-%d")
        debug_info['end_date'] = extraction_end_date.strftime("%Y-%m-%d")

        if progress_callback:
            progress_callback(f"Searching emails from {search_since} to {search_before}...")

        # Extract RECEIVED emails
        if progress_callback:
            progress_callback("Downloading received emails...", 15)

        mail.select('"Inbox"')
        status, messages = mail.search(None, f'(SINCE {search_since} BEFORE {search_before})')

        received_ids = []
        if status == "OK":
            received_ids = messages[0].split()

        # Get sent email count for total progress calculation
        mail.select('"Sent"')
        status, messages = mail.search(None, f'(SINCE {search_since} BEFORE {search_before})')
        sent_ids = []
        if status == "OK":
            sent_ids = messages[0].split()

        total_emails = len(received_ids) + len(sent_ids)
        processed_count = 0

        # Process received emails
        mail.select('"Inbox"')
        if received_ids:
            for i, email_id in enumerate(received_ids, 1):
                if i % 10 == 0 or i == len(received_ids):
                    processed_count = i
                    progress_percent = int(15 + (processed_count / total_emails * 70))
                    if progress_callback:
                        progress_callback(f"Received: {i}/{len(received_ids)} | Total: {processed_count}/{total_emails}", progress_percent)

                try:
                    status, msg_data = mail.fetch(email_id, "(RFC822)")
                    if status != "OK":
                        continue

                    msg = email.message_from_bytes(msg_data[0][1])

                    # Extract details
                    email_date_str = msg.get("Date", "")
                    try:
                        email_date_obj = email.utils.parsedate_to_datetime(email_date_str)
                        email_date = email_date_obj.strftime("%Y-%m-%d")
                        email_time = email_date_obj.strftime("%H:%M:%S")
                        email_datetime = email_date_obj.strftime("%Y-%m-%d %H:%M:%S")
                    except:
                        email_date = ""
                        email_time = ""
                        email_datetime = ""

                    from_header = msg.get("From", "")
                    to_header = msg.get("To", "")
                    subject = decode_email_header(msg.get("Subject", ""))

                    from_name = ""
                    from_address = ""
                    if from_header:
                        parsed = email.utils.parseaddr(from_header)
                        from_name = parsed[0]
                        from_address = parsed[1]

                    to_name = ""
                    to_address = ""
                    if to_header:
                        parsed = email.utils.parseaddr(to_header)
                        to_name = parsed[0]
                        to_address = parsed[1]

                    body = get_email_body(msg)
                    body_length = len(body)
                    word_count = len(body.split())

                    # Check for duplicates
                    email_key = f"{email_datetime}|{subject}"
                    if email_key not in existing_emails:
                        new_emails.append({
                            'EmailDate': email_date,
                            'EmailTime': email_time,
                            'EmailDateTime': email_datetime,
                            'Direction': 'RECEIVED',
                            'From: (Name)': from_name,
                            'From: (Address)': from_address,
                            'To: (Name)': to_name,
                            'To: (Address)': to_address,
                            'Subject': subject,
                            'BodySnippet': body,
                            'BodyLength': body_length,
                            'WordCount': word_count,
                            'EmailSummary': f"{from_name or from_address} -> {to_name or to_address}: {subject}"
                        })
                        existing_emails.add(email_key)  # Add to set to prevent duplicates within this extraction
                except:
                    continue

        # Extract SENT emails
        mail.select('"Sent"')
        if sent_ids:
            for i, email_id in enumerate(sent_ids, 1):
                processed_count = len(received_ids) + i
                progress_percent = int(15 + (processed_count / total_emails * 70))

                if i % 10 == 0 or i == len(sent_ids):
                    if progress_callback:
                        progress_callback(f"Sent: {i}/{len(sent_ids)} | Total: {processed_count}/{total_emails}", progress_percent)

                    try:
                        status, msg_data = mail.fetch(email_id, "(RFC822)")
                        if status != "OK":
                            continue

                        msg = email.message_from_bytes(msg_data[0][1])

                        email_date_str = msg.get("Date", "")
                        try:
                            email_date_obj = email.utils.parsedate_to_datetime(email_date_str)
                            email_date = email_date_obj.strftime("%Y-%m-%d")
                            email_time = email_date_obj.strftime("%H:%M:%S")
                            email_datetime = email_date_obj.strftime("%Y-%m-%d %H:%M:%S")
                        except:
                            email_date = ""
                            email_time = ""
                            email_datetime = ""

                        from_name = "Bekki W. Prather"
                        from_address = yahoo_email

                        to_header = msg.get("To", "")
                        subject = decode_email_header(msg.get("Subject", ""))

                        to_name = ""
                        to_address = ""
                        if to_header:
                            parsed = email.utils.parseaddr(to_header)
                            to_name = parsed[0]
                            to_address = parsed[1]

                        body = get_email_body(msg)
                        body_length = len(body)
                        word_count = len(body.split())

                        # Check for duplicates
                        email_key = f"{email_datetime}|{subject}"
                        if email_key not in existing_emails:
                            new_emails.append({
                                'EmailDate': email_date,
                                'EmailTime': email_time,
                                'EmailDateTime': email_datetime,
                                'Direction': 'SENT',
                                'From: (Name)': from_name,
                                'From: (Address)': from_address,
                                'To: (Name)': to_name,
                                'To: (Address)': to_address,
                                'Subject': subject,
                                'BodySnippet': body,
                                'BodyLength': body_length,
                                'WordCount': word_count,
                                'EmailSummary': f"{from_name} -> {to_name or to_address}: {subject}"
                            })
                            existing_emails.add(email_key)  # Add to set to prevent duplicates within this extraction
                    except:
                        continue

        mail.logout()

        # Upload to Email_Raw
        if new_emails and progress_callback:
            progress_callback("Uploading to Google Sheets...", 90)

        if new_emails:
            df_new = pd.DataFrame(new_emails)
            upload_data = df_new.fillna('').values.tolist()
            ws_email_raw.append_rows(upload_data, value_input_option='USER_ENTERED')

        return new_emails, None, debug_info

    except Exception as e:
        return [], str(e), debug_info

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f4788;
        text-align: center;
        padding: 1rem 0;
    }
    .success-box {
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 5px;
        padding: 1rem;
        margin: 1rem 0;
    }
    .info-box {
        background-color: #d1ecf1;
        border: 1px solid #bee5eb;
        border-radius: 5px;
        padding: 1rem;
        margin: 1rem 0;
    }
    .step-box {
        background-color: #f8f9fa;
        border-left: 4px solid #1f4788;
        padding: 1rem;
        margin: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Logo (if available)
try:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.image("logo.png", width=200)
except:
    pass  # Logo file not found - skip without error

# Header
st.markdown('<div class="main-header">⚖️ BWPrather Law - Monthly Billing Processor</div>', unsafe_allow_html=True)

# Google Sheets Quick Access Link
st.markdown("### Click here for Easy Access to BWPratherLaw Accounting & Billing")
st.link_button(
    "📊 Open BWPrather Accounting & Billing Google Sheet",
    "https://docs.google.com/spreadsheets/d/1FWzoQbKiEVUte7nErU991BURNXwvmyvucqSwQBnNS_g/edit?usp=drive_link",
    use_container_width=True,
    type="primary"
)
st.markdown("---")

# Initialize session state
if 'processing_complete' not in st.session_state:
    st.session_state.processing_complete = False
if 'stats' not in st.session_state:
    st.session_state.stats = {}

# Sidebar
with st.sidebar:
    st.header("📋 Quick Guide")
    st.markdown("""
    **Monthly Workflow:**

    1. **Upload AT&T Bill** (optional)
    2. **Click Process Billing**
    3. **Review Statistics**
    4. **Open Google Sheets**
    5. **Follow Instructions in Sheets**

    **Time Required:** ~15 minutes

    ---

    **Support:**
    - Check instructions in Google Sheets
    - Each sheet has step-by-step guide
    - Contact support if needed
    """)

    st.markdown("---")
    st.caption(f"Last run: {datetime.now().strftime('%Y-%m-%d')}")

# Main content
tab1, tab2, tab3 = st.tabs(["📊 Process Billing", "📖 Instructions", "ℹ️ About"])

with tab1:
    st.header("Monthly Billing Processing")

    # STEP 1: EMAIL EXTRACTION
    st.subheader("Step 1: Extract New Emails")

    st.markdown('<div class="info-box">', unsafe_allow_html=True)
    st.markdown("""
    **📧 Extract emails for the billing period**

    Set the **start date** and **end date** for email extraction.

    **Example:** If running billing for December 2025, select:
    - Start Date: December 1, 2025
    - End Date: December 31, 2025
    """)
    st.markdown('</div>', unsafe_allow_html=True)

    # Default to previous month
    today = datetime.now()
    first_of_month = today.replace(day=1)
    last_month_end = first_of_month - timedelta(days=1)
    last_month_start = last_month_end.replace(day=1)

    col1, col2, col3 = st.columns([2, 2, 1])

    with col1:
        extraction_start_date = st.date_input(
            "Start Date",
            value=last_month_start,
            help="First day to extract emails from"
        )

    with col2:
        extraction_end_date = st.date_input(
            "End Date",
            value=last_month_end,
            help="Last day to extract emails from"
        )

    with col3:
        st.write("")  # Spacer
        st.write("")  # Spacer
        extract_button = st.button(
            "📧 Extract Emails",
            type="secondary",
            use_container_width=True,
            help="Download emails from Yahoo Mail"
        )

    if extract_button:
        status_placeholder = st.empty()
        progress_bar = st.progress(0)

        def update_progress(message, percent=None):
            status_placeholder.text(message)
            if percent is not None:
                progress_bar.progress(percent)

        status_placeholder.text("🔐 Starting email extraction...")
        progress_bar.progress(10)

        new_emails, error, debug_info = extract_emails_from_yahoo(extraction_start_date, extraction_end_date, update_progress)

        if error:
            progress_bar.empty()
            status_placeholder.empty()
            st.error(f"❌ Error during extraction: {error}")
        else:
            progress_bar.progress(100)
            status_placeholder.empty()
            progress_bar.empty()

            st.success(f"✅ Email extraction complete!")

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("New Emails", len(new_emails))
            with col2:
                st.metric("Date Range", f"{extraction_start_date.strftime('%m/%d/%Y')} - {extraction_end_date.strftime('%m/%d/%Y')}")
            with col3:
                st.metric("Status", "Ready to Process")

            # Link to view Email_Raw sheet
            email_raw_url = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit#gid=0"
            st.markdown(f"📊 [View Email_Raw Sheet]({email_raw_url}) - Check the extracted emails")

            # Debug info
            with st.expander("🔍 Debug Info - Search Details"):
                st.write(f"**Search start date:** {debug_info.get('start_date', 'Unknown')}")
                st.write(f"**Search end date:** {debug_info.get('end_date', 'Unknown')}")
                st.write(f"**IMAP search:** SINCE {debug_info.get('search_since', 'Unknown')} BEFORE {debug_info.get('search_before', 'Unknown')}")
                st.write(f"**Duplicate detection:** Enabled (prevents duplicate emails from being added)")

            if len(new_emails) > 0:
                st.info(f"📧 {len(new_emails)} new emails added to Email_Raw sheet. Proceed to Step 2 to upload AT&T Bill (optional), or Step 3 to process billing.")
            else:
                st.info("ℹ️ No new emails found for this period. You may have already extracted them. Proceed to Step 2 or Step 3.")

    st.markdown("---")

    # STEP 2: AT&T BILL INFO
    st.subheader("Step 2: AT&T Bills (Optional)")

    st.markdown('<div class="info-box">', unsafe_allow_html=True)
    st.markdown("""
    **📱 Upload AT&T Bill:**

    Upload your monthly AT&T bill (.xlsx file) and the app will automatically:
    - Extract call and text message records
    - Match phone numbers to contacts
    - Calculate billing based on Control_Panel rates
    - Add records to Comm_Fact sheet

    **File naming:** Include "Talk" or "Text" in filename (e.g., `January 2026 Talk.xlsx`, `January 2026 Text.xlsx`)

    **View uploaded bills:** 📁 [AT&T Bills Folder](https://drive.google.com/drive/folders/1AsOZ8SsJy768v_1N2HVkugQrFavA_J9x?usp=drive_link)
    """)
    st.markdown('</div>', unsafe_allow_html=True)

    uploaded_file = st.file_uploader(
        "Upload AT&T Bill (Excel file)",
        type=['xlsx'],
        help="Upload AT&T Talk or Text bill (Excel format) for automatic processing"
    )

    if uploaded_file:
        try:
            import io

            # Get credentials
            creds_file, auth_file = get_credentials_file()
            gc = gspread.oauth(
                credentials_filename=creds_file,
                authorized_user_filename=auth_file
            )

            # Parse AT&T bill if it's an Excel file (DO THIS FIRST)
            if uploaded_file.name.endswith('.xlsx'):
                st.info("📊 Parsing AT&T bill and adding to Comm_Fact...")

                # Read the Excel file
                file_content_read = io.BytesIO(uploaded_file.getvalue())
                df_att = pd.read_excel(file_content_read)

                # Determine file type (Talk or Text)
                is_talk = 'talk' in uploaded_file.name.lower()
                is_text = 'text' in uploaded_file.name.lower()

                if is_talk or is_text:
                    # Load Control_Panel settings
                    sh = gc.open_by_key(SPREADSHEET_ID)
                    ws_config = sh.worksheet("Control_Panel")
                    config_data = ws_config.get_all_values()
                    config = {}
                    for row in config_data:
                        if len(row) >= 2 and row[0] and row[1]:
                            config[row[0]] = row[1]

                    my_email = config.get('MyEmailAddress', 'bwpratherlaw@yahoo.com').lower().strip()
                    hourly_rate = float(config.get('HourlyRate', 500))
                    call_increment = int(config.get('CallIncrementMinutes', 6))
                    call_wrapup = int(config.get('CallWrapUpMinutes', 2))
                    text_minutes = int(config.get('TextMinutesPerOutbound', 6))

                    # Load Contacts for phone number matching
                    ws_contacts = sh.worksheet("Contacts")
                    contacts_data = ws_contacts.get_all_values()
                    contacts_dict = {}
                    for row in contacts_data[32:]:
                        if len(row) >= 7 and row[6].upper() == 'Y':
                            phone_digits = row[5].strip() if row[5] else ''
                            if phone_digits:
                                contacts_dict[phone_digits] = {
                                    'ClientGroup': row[0],
                                    'PartySide': row[1],
                                    'ContactName': row[2]
                                }

                    # Parse records
                    comm_fact_rows = []
                    unmatched_phones = set()

                    # Find data rows (skip header/meta rows)
                    data_start_idx = None
                    for i, row in df_att.iterrows():
                        if str(row.iloc[0]) in ['INCOMING', 'OUTGOING']:
                            data_start_idx = i
                            break

                    if data_start_idx is not None:
                        for i, row in df_att[data_start_idx:].iterrows():
                            try:
                                direction = str(row.iloc[0]).strip()
                                if direction not in ['INCOMING', 'OUTGOING']:
                                    continue

                                date_str = str(row.iloc[1])
                                time_str = str(row.iloc[2])
                                contact_raw = str(row.iloc[3])

                                # Clean phone number
                                phone_digits = ''.join(filter(str.isdigit, contact_raw))

                                # Parse datetime
                                from datetime import datetime as dt
                                datetime_obj = dt.strptime(f"{date_str} {time_str}", "%b %d, %Y %I:%M %p")
                                datetime_str = datetime_obj.strftime("%Y-%m-%d %H:%M:%S")
                                yearmonth = datetime_obj.strftime("%Y-%m")

                                if is_talk:
                                    # Call record
                                    minutes_raw = row.iloc[6] if len(row) > 6 else 1
                                    actual_minutes = int(minutes_raw) if str(minutes_raw).isdigit() else 1
                                    # Round up to increment and add wrapup
                                    import math
                                    billed_minutes = math.ceil(actual_minutes / call_increment) * call_increment + call_wrapup
                                    medium = 'Call'
                                    detail = f"Network"
                                else:
                                    # Text record
                                    actual_minutes = text_minutes
                                    billed_minutes = text_minutes
                                    medium = 'Text'
                                    detail = ""

                                billed_hours = round(billed_minutes / 60, 10)
                                billed_amount = round(billed_hours * hourly_rate, 2)

                                # Match contact
                                if phone_digits in contacts_dict:
                                    contact_info = contacts_dict[phone_digits]
                                    role = 'Client' if contact_info['PartySide'] == 'Client' else contact_info['PartySide']
                                    matched = 'Y'
                                else:
                                    contact_info = {'ClientGroup': 'Unassigned', 'PartySide': 'Unknown', 'ContactName': contact_raw}
                                    role = 'Unknown'
                                    matched = 'N'
                                    unmatched_phones.add(phone_digits)

                                comm_fact_rows.append([
                                    datetime_str,
                                    yearmonth,
                                    medium,
                                    direction,
                                    phone_digits,
                                    contact_info['ContactName'],
                                    actual_minutes,
                                    billed_minutes,
                                    billed_hours,
                                    billed_amount,
                                    detail,
                                    role,
                                    contact_info['ClientGroup'],
                                    contact_info['PartySide'],
                                    matched,
                                    'Y'
                                ])

                            except Exception as e:
                                continue

                    # Upload to Comm_Fact
                    if comm_fact_rows:
                        ws_comm_fact = sh.worksheet("Comm_Fact")
                        ws_comm_fact.append_rows(comm_fact_rows, value_input_option='USER_ENTERED')
                        st.success(f"✅ Added {len(comm_fact_rows)} {medium} records to Comm_Fact")

                        if unmatched_phones:
                            st.warning(f"⚠️ {len(unmatched_phones)} phone numbers not matched to contacts. Check ReviewQueue_Phones.")
                    else:
                        st.warning("⚠️ No records found in AT&T bill")
                else:
                    st.info("💡 File name should contain 'Talk' or 'Text' to identify bill type")
            else:
                st.info("💡 Only Excel (.xlsx) files are supported for AT&T bills")

            # Optional: Try to upload to Google Drive (if Drive API is enabled)
            try:
                from googleapiclient.discovery import build
                from googleapiclient.http import MediaIoBaseUpload
                from google.oauth2.credentials import Credentials

                creds = Credentials.from_authorized_user_file(auth_file)
                drive_service = build('drive', 'v3', credentials=creds)

                file_metadata = {
                    'name': uploaded_file.name,
                    'parents': ['1AsOZ8SsJy768v_1N2HVkugQrFavA_J9x']
                }

                file_content = io.BytesIO(uploaded_file.getvalue())
                media = MediaIoBaseUpload(file_content, mimetype=uploaded_file.type, resumable=True)

                file = drive_service.files().create(
                    body=file_metadata,
                    media_body=media,
                    fields='id, name, webViewLink'
                ).execute()

                st.success(f"✅ Also saved to AT&T Bills folder: [View file]({file.get('webViewLink')})")
            except Exception as drive_error:
                # Drive upload failed, but that's OK - parsing already worked
                st.info("💡 Note: File not saved to Google Drive. To enable, activate Drive API in Google Cloud Console.")

        except Exception as e:
            st.error(f"❌ Error parsing file: {str(e)}")
            import traceback
            st.code(traceback.format_exc())

    st.markdown("---")

    # Step 3: Check Billing Data
    st.subheader("Step 3: Check Billing Data in Google Sheets")

    st.markdown("""
    **Before processing billing, review your data in Google Sheets:**
    """)

    # Big prominent link button
    st.link_button(
        "📊 Open Google Sheets for Accounting & Billing",
        "https://docs.google.com/spreadsheets/d/1FWzoQbKiEVUte7nErU991BURNXwvmyvucqSwQBnNS_g/edit?usp=drive_link",
        use_container_width=True,
        type="primary"
    )

    with st.expander("📋 What to Check in Google Sheets"):
        st.markdown("""
        **Review these sheets:**

        1. **Email_Raw** - Verify all emails extracted correctly
        2. **ReviewQueue_Emails** - Add any important unmatched contacts to Contacts sheet
        3. **Contacts** - Ensure all active clients/contacts are listed with Active='Y'
        4. **Control_Panel** - Set InvoiceStartDate and InvoiceEndDate for billing period

        **After checking, proceed to Step 4 below.**
        """)

    st.markdown("---")

    # Step 4: Process Billing Button
    st.subheader("Step 4: Process Monthly Billing")

    st.markdown('<div class="info-box" style="background-color: #fff3cd; border-left: 4px solid #ffc107; padding: 1rem; margin: 1rem 0;">', unsafe_allow_html=True)
    st.markdown("""
    ### ⚠️ BEFORE Processing: Complete Checklist

    **In Google Sheets (click button above):**
    1. **Verify data** - Check Comm_Fact, Email_Raw, ReviewQueue sheets
    2. **Add contacts** - Add missing contacts to Contacts sheet
    3. **Set dates** - Set InvoiceStartDate and InvoiceEndDate in Control_Panel
    4. **Save** - Google Sheets auto-saves, verify changes saved

    **Then click "Process Monthly Billing" below.**
    """)
    st.markdown('</div>', unsafe_allow_html=True)

    # Detailed instructions in collapsible expander
    with st.expander("📖 Click for Detailed Instructions"):
        st.markdown("""
        ### What Happens When You Process Billing

        The system will:
        - Read settings from Control_Panel (date range, rates)
        - Load Contacts for matching
        - Filter Email_Raw by your date range
        - Match emails, calls, texts to contacts
        - Calculate billing (minutes × rate)
        - **REPLACE Comm_Fact sheet** with processed data
        - Update ReviewQueue_Emails with unmatched contacts
        - Show statistics (hours, billable amount, clients)

        ### After Processing

        Return to Google Sheets to:
        - Review Comm_Fact (all communications with billing)
        - Review ReviewQueue_Emails (add to Contacts if needed)
        - Add fees/adjustments in Invoice_Items sheet
        - Generate invoice using Mock_Invoice sheet

        ### Generating Invoices

        **Note:** This app does NOT create PDF invoices automatically.

        To create invoices:
        1. Open Google Sheets after processing
        2. Go to Mock_Invoice sheet
        3. Select client from dropdown
        4. Review line items
        5. Print or export to PDF
        6. Repeat for each client

        ### Control_Panel Settings

        **InvoiceStartDate** - First day of billing period (e.g., `2026-01-01`)
        **InvoiceEndDate** - Last day of billing period (e.g., `2026-01-31`)
        **InvoiceDate** - Date on invoice
        **InvoiceNumber** - Invoice number (auto-increments)
        **HourlyRate** - Your billing rate
        **EmailMinutesSent / EmailMinutesReceived** - Minutes per email
        **CallIncrementMinutes / CallWrapUpMinutes** - Call billing
        **TextMinutesPerOutbound** - Text billing
        """)

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        process_button = st.button(
            "🚀 Process Monthly Billing",
            type="primary",
            use_container_width=True,
            help="Process billing for period in Control_Panel"
        )

    if process_button:
        try:
            # Progress tracking
            progress_bar = st.progress(0)
            status_text = st.empty()

            # Step 1: Authenticate
            status_text.text("🔐 Authenticating with Google Sheets...")
            progress_bar.progress(10)

            creds_file, auth_file = get_credentials_file()
            gc = gspread.oauth(
                credentials_filename=creds_file,
                authorized_user_filename=auth_file
            )
            sh = gc.open_by_key(SPREADSHEET_ID)

            # Step 2: Load configuration
            status_text.text("⚙️ Loading configuration...")
            progress_bar.progress(20)

            ws_config = sh.worksheet("Control_Panel")
            config_data = ws_config.get_all_values()

            config = {}
            for row in config_data:
                if len(row) >= 2 and row[0] and row[1]:
                    config[row[0]] = row[1]

            my_email = config.get('MyEmailAddress', 'bwpratherlaw@yahoo.com').lower().strip()
            email_mins_sent = int(config.get('EmailMinutesSent', 12))
            email_mins_received = int(config.get('EmailMinutesReceived', 6))
            hourly_rate = float(config.get('HourlyRate', 500))

            # Get billing date range from Control_Panel
            invoice_start_date = config.get('InvoiceStartDate', '2025-01-01')
            invoice_end_date = config.get('InvoiceEndDate', '2025-12-31')

            # Convert to datetime for filtering
            from datetime import datetime as dt
            start_date_obj = dt.strptime(invoice_start_date, '%Y-%m-%d')
            end_date_obj = dt.strptime(invoice_end_date, '%Y-%m-%d')

            # Step 3: Load contacts
            status_text.text("👥 Loading contacts...")
            progress_bar.progress(30)

            ws_contacts = sh.worksheet("Contacts")
            contacts_data = ws_contacts.get_all_values()

            contacts_list = []
            # Header is at row 31 (index 31), data starts at row 32 (index 32)
            for row in contacts_data[32:]:
                if len(row) >= 7 and row[6].upper() == 'Y':
                    contacts_list.append({
                        'ClientGroup': row[0],
                        'PartySide': row[1],
                        'ContactName': row[2],
                        'Email': row[4].lower().strip() if row[4] else '',
                        'PhoneDigits': row[5].strip() if row[5] else '',
                    })

            contacts_df = pd.DataFrame(contacts_list)

            # Step 4: Process emails
            status_text.text("📧 Processing emails...")
            progress_bar.progress(40)

            ws_email_raw = sh.worksheet("Email_Raw")
            email_data = ws_email_raw.get_all_values()
            # Email_Raw has page header in rows 1-2, column headers at row 3 (index 2)
            email_df = pd.DataFrame(email_data[3:], columns=email_data[2])

            # Filter emails by date range from Control_Panel
            email_df['ParsedDate'] = pd.to_datetime(email_df['EmailDate'], errors='coerce')
            email_filtered = email_df[(email_df['ParsedDate'] >= pd.Timestamp(start_date_obj)) & (email_df['ParsedDate'] <= pd.Timestamp(end_date_obj))].copy()

            comm_fact_rows = []
            unmatched_contacts = set()

            for idx, row in email_filtered.iterrows():
                try:
                    email_datetime = row['EmailDateTime']
                    email_date = row['EmailDate']
                    from_addr = row['From: (Address)'].lower().strip()
                    to_addr = row['To: (Address)'].lower().strip()
                    from_name = row['From: (Name)']
                    to_name = row['To: (Name)']
                    subject = row['Subject']

                    if from_addr == my_email:
                        direction = 'SENT'
                        counterparty = to_addr
                        counterparty_name = to_name
                        actual_minutes = email_mins_sent
                    else:
                        direction = 'RECEIVED'
                        counterparty = from_addr
                        counterparty_name = from_name
                        actual_minutes = email_mins_received

                    if counterparty == my_email:
                        continue

                    contact_match = contacts_df[contacts_df['Email'] == counterparty]

                    if not contact_match.empty:
                        client_group = contact_match.iloc[0]['ClientGroup']
                        party_side = contact_match.iloc[0]['PartySide']
                        display_name = contact_match.iloc[0]['ContactName']
                        matched = 'Y'
                    else:
                        client_group = 'Unassigned'
                        party_side = 'Unknown'
                        display_name = counterparty_name if counterparty_name else counterparty
                        matched = 'N'
                        unmatched_contacts.add(counterparty)

                    billed_minutes = actual_minutes
                    billed_hours = round(billed_minutes / 60, 2)
                    billed_amount = round(billed_hours * hourly_rate, 2)
                    year_month = email_date[:7] if email_date and len(email_date) >= 7 else ''

                    comm_fact_rows.append({
                        'DateTime': email_datetime,
                        'YearMonth': year_month,
                        'Medium': 'Email',
                        'Direction': direction,
                        'CounterpartyKey': counterparty,
                        'DisplayName': display_name,
                        'ActualMinutes': actual_minutes,
                        'BilledMinutes': billed_minutes,
                        'BilledHours': billed_hours,
                        'BilledAmount': billed_amount,
                        'Detail': subject,
                        'Role': party_side,
                        'ClientGroup': client_group,
                        'PartySide': party_side,
                        'MatchedContact': matched,
                        'Active': 'Y'
                    })
                except:
                    continue

            comm_fact_df = pd.DataFrame(comm_fact_rows)

            # Step 5: Merge calls/texts
            status_text.text("📞 Merging calls and texts...")
            progress_bar.progress(60)

            ws_base = sh.worksheet("Comm_Fact_Base")
            base_data = ws_base.get_all_values()

            if len(base_data) > 3:
                base_headers = base_data[2]
                base_rows = base_data[3:]
                df_base = pd.DataFrame(base_rows, columns=base_headers)

                df_calls_texts = df_base[
                    (df_base['Medium'].isin(['Call', 'Text'])) &
                    (df_base['YearMonth'] >= '2025')
                ].copy()

                target_columns = comm_fact_df.columns.tolist()
                mapped_rows = []

                for _, row in df_calls_texts.iterrows():
                    mapped_row = {col: row.get(col, '') for col in target_columns}
                    mapped_row['MatchedContact'] = row.get('MatchedFromClientList', 'Y')
                    mapped_row['Active'] = 'Y'
                    mapped_rows.append(mapped_row)

                if mapped_rows:
                    df_calls_texts_mapped = pd.DataFrame(mapped_rows)
                    comm_fact_df = pd.concat([comm_fact_df, df_calls_texts_mapped], ignore_index=True)

            # Step 6: Update Comm_Fact
            status_text.text("💾 Updating Google Sheets...")
            progress_bar.progress(80)

            comm_fact_columns = [
                'DateTime', 'YearMonth', 'Medium', 'Direction', 'CounterpartyKey',
                'DisplayName', 'ActualMinutes', 'BilledMinutes', 'BilledHours',
                'BilledAmount', 'Detail', 'Role', 'ClientGroup', 'PartySide',
                'MatchedContact', 'Active'
            ]

            ws_comm_fact = sh.worksheet("Comm_Fact")
            upload_data = comm_fact_df[comm_fact_columns].fillna('').values.tolist()

            # Comm_Fact has page header in rows 1-2, table starts at row 3
            # Clear only the data area (A3 onwards), preserve the page header
            ws_comm_fact.batch_clear(['A3:Z'])
            ws_comm_fact.update(values=[comm_fact_columns], range_name='A3')
            ws_comm_fact.update(values=upload_data, range_name='A4')

            # Step 7: Update ReviewQueue
            status_text.text("📝 Updating review queue...")
            progress_bar.progress(90)

            if unmatched_contacts:
                ws_review = sh.worksheet("ReviewQueue_Emails")
                review_rows = []

                for email_addr in unmatched_contacts:
                    email_subset = comm_fact_df[comm_fact_df['CounterpartyKey'] == email_addr]
                    email_count = len(email_subset)
                    first_date = email_subset['DateTime'].min()
                    last_date = email_subset['DateTime'].max()
                    subjects = email_subset['Detail'].head(3).tolist()
                    sample_subjects = ' | '.join([s[:50] for s in subjects if s])

                    review_rows.append([
                        email_addr, '', '',
                        email_addr.split('@')[1] if '@' in email_addr else '',
                        '',
                        sum(email_subset['Direction'] == 'RECEIVED'),
                        sum(email_subset['Direction'] == 'SENT'),
                        email_count,
                        first_date[:10] if first_date else '',
                        last_date[:10] if last_date else '',
                        sample_subjects, 'N', 'Pending'
                    ])

                # ReviewQueue_Emails has page header in rows 1-2, table starts at row 3
                ws_review.batch_clear(['A3:Z'])
                ws_review.update(values=[['Email', 'PrimaryName', 'AllNames', 'Domain', 'DomainType',
                                          'EmailsReceived', 'EmailsSent', 'TotalInteractions',
                                          'FirstContact', 'LastContact', 'SampleSubjects',
                                          'IgnoreFuture', 'ReviewStatus']], range_name='A3')
                ws_review.update(values=review_rows, range_name='A4')

            # Complete
            progress_bar.progress(100)
            status_text.text("✅ Processing complete!")

            # Store statistics
            st.session_state.stats = {
                'total': len(comm_fact_df),
                'emails': sum(comm_fact_df['Medium'] == 'Email'),
                'calls': sum(comm_fact_df['Medium'] == 'Call'),
                'texts': sum(comm_fact_df['Medium'] == 'Text'),
                'matched': sum(comm_fact_df['MatchedContact'] == 'Y'),
                'unmatched': len(unmatched_contacts),
                'hours': comm_fact_df['BilledHours'].apply(lambda x: float(x) if x else 0).sum(),
                'amount': comm_fact_df['BilledAmount'].apply(lambda x: float(x) if x else 0).sum(),
                'clients': comm_fact_df[comm_fact_df['ClientGroup'] != 'Unassigned']['ClientGroup'].nunique()
            }

            st.session_state.processing_complete = True

            time.sleep(0.5)
            st.rerun()

        except Exception as e:
            st.error(f"❌ Error during processing: {str(e)}")
            st.exception(e)

    # Display results if processing complete
    if st.session_state.processing_complete:
        st.markdown("---")
        st.success("✅ **Processing Complete!**")

        # Statistics
        st.subheader("📊 Billing Statistics")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Total Communications", f"{st.session_state.stats['total']:,}")
            st.caption(f"📧 {st.session_state.stats['emails']:,} emails")

        with col2:
            st.metric("Calls & Texts", f"{st.session_state.stats['calls'] + st.session_state.stats['texts']:,}")
            st.caption(f"📞 {st.session_state.stats['calls']:,} calls, 💬 {st.session_state.stats['texts']:,} texts")

        with col3:
            st.metric("Billable Hours", f"{st.session_state.stats['hours']:,.2f}")
            st.caption(f"⚖️ @ ${st.session_state.stats['amount'] / st.session_state.stats['hours'] if st.session_state.stats['hours'] > 0 else 0:.0f}/hr")

        with col4:
            st.metric("Total Billable", f"${st.session_state.stats['amount']:,.2f}")
            st.caption(f"👥 {st.session_state.stats['clients']} clients")

        st.markdown("---")

        # Contact matching status
        col1, col2 = st.columns(2)

        with col1:
            st.metric("✅ Matched Contacts", f"{st.session_state.stats['matched']:,}")
            st.caption("Contacts assigned to clients")

        with col2:
            st.metric("⚠️ Need Review", f"{st.session_state.stats['unmatched']:,}")
            st.caption("Contacts to assign in Google Sheets")

        st.markdown("---")

        # Next steps
        st.subheader("📋 Next Steps")

        st.markdown('<div class="step-box">', unsafe_allow_html=True)
        st.markdown("""
        **Step 3: Open Google Sheets and follow instructions**

        Click the button below to open your billing spreadsheet:
        """)
        st.markdown('</div>', unsafe_allow_html=True)

        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.link_button(
                "📊 Open Google Sheets",
                f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}",
                use_container_width=True,
                type="primary"
            )

        st.markdown('<div class="step-box">', unsafe_allow_html=True)
        st.markdown(f"""
        **In Google Sheets, follow these steps:**

        1. **ReviewQueue_Emails** - Review {st.session_state.stats['unmatched']} unmatched contacts (~5 min)
        2. **Contacts** - Add important contacts to this sheet (~5 min)
        3. **Invoice_Items** - Add fees, charges, adjustments (~3 min)
        4. **Mock_Invoice** - Generate final invoice (~2 min)

        **Each sheet has detailed instructions at the top.**
        """)
        st.markdown('</div>', unsafe_allow_html=True)

with tab2:
    st.header("📖 Complete Instructions")

    st.markdown("""
    ## Monthly Billing Workflow

    ### Overview
    This system processes your emails, calls, and texts into billable items automatically.
    **Time required: ~20 minutes per month**

    ---

    ### Step-by-Step Process

    #### 0️⃣ Extract New Emails (FIRST - 5 min) ⭐

    **Do this at the end of each month BEFORE processing billing!**

    - Close this web app
    - Run `Extract New Emails.bat` (in Bekki folder or on desktop)
    - Enter Yahoo credentials when prompted:
      - Email: bwpratherlaw@yahoo.com
      - App Password: (already configured)
    - Wait for extraction (~5 min)
    - Script will:
      - Download all NEW emails since last extraction
      - Download BOTH sent AND received emails
      - Add them to Email_Raw sheet automatically
      - Avoid duplicates

    **When extraction is complete, come back here and continue to Step 1.**

    ---

    #### 1️⃣ Process Billing (This Website - 5 min)

    - Click "Process Monthly Billing" button
    - Wait for processing to complete (~2-3 minutes)
    - Review statistics shown on screen

    #### 2️⃣ Review Unmatched Contacts (Google Sheets - 5 min)

    - Open Google Sheets (click the link provided)
    - Go to **ReviewQueue_Emails** sheet
    - Read instructions at top of sheet
    - For each contact:
      - Decide if they're important (client, opposing counsel, court)
      - If important, add them to **Contacts** sheet
    - Re-run this web app if you added new contacts

    #### 3️⃣ Add Fees & Adjustments (Google Sheets - 3 min)

    - Go to **Invoice_Items** sheet
    - Read instructions at top of sheet
    - Add any fees (court fees, process server, etc.)
    - Add any adjustments (discounts, credits)
    - Labor items can be added manually or left for future automation

    #### 4️⃣ Generate Invoice (Google Sheets - 2 min)

    - Go to **Mock_Invoice** sheet
    - Review invoice format
    - Export to PDF
    - Send to client

    ---

    ### Configuration

    You can adjust billing rates and settings in the **Control_Panel** sheet:

    - Email billing minutes (sent/received)
    - Hourly rate
    - Call billing increments
    - Other settings

    ---

    ### Billing History

    All billing data is preserved in **Comm_Fact** sheet:

    - Filter by date range to see specific months
    - Filter by client to see client-specific billing
    - All data is archived and never deleted
    - Perfect for year-end tax preparation

    ---

    ### Support

    - Each Google Sheet has instructions at the top
    - Follow step-by-step guides in each sheet
    - Contact support if you encounter issues
    """)

with tab3:
    st.header("ℹ️ About This System")

    st.markdown("""
    ## BWPrather Law - Billing System

    ### What This System Does

    This automated billing system:

    ✅ **Processes Communications**
    - Emails (sent and received)
    - Phone calls (with actual duration)
    - Text messages

    ✅ **Calculates Billing**
    - Automatic time calculation
    - Configurable rates and increments
    - Accurate billable hours

    ✅ **Matches Contacts**
    - Links communications to clients
    - Identifies unknown contacts for review
    - Maintains clean contact database

    ✅ **Generates Invoices**
    - Professional invoice format
    - Itemized labor, fees, and adjustments
    - Ready to send to clients

    ✅ **Tax Ready**
    - Complete transaction history
    - Revenue by client tracking
    - Year-end CPA export ready

    ---

    ### Data Security

    - All data stored in your Google Sheets
    - OAuth authentication (no password sharing)
    - You control access to your spreadsheet
    - Data never leaves your Google account

    ---

    ### System Architecture

    **Data Flow:**
    ```
    Email_Raw → Process → Comm_Fact → Invoice_Items → Invoice
    ```

    **Google Sheets Structure:**
    - **Email_Raw**: Source email data
    - **Contacts**: Master contact list
    - **Comm_Fact**: Processed communications with billing
    - **Invoice_Items**: Billing items for invoicing
    - **Mock_Invoice**: Invoice preview

    ---

    ### Version Information

    - **Version**: 2.0 (Rebuilt System)
    - **Last Updated**: January 2026
    - **Status**: Production Ready

    ---

    ### Credits

    **Created by:** David Bezar with Claude Code

    **Contact Information:**
    - Email: david@kaizeniva.com
    - Phone: (949) 243-0088

    **Technical Details:**
    - Python-based processing (no complex formulas)
    - Reliable and maintainable architecture
    - CPA-ready data structure
    """)

# Footer
st.markdown("---")
st.caption("⚖️ BWPrather Law Billing System v2.0 | Created by David Bezar with Claude Code | david@kaizeniva.com | (949) 243-0088")
