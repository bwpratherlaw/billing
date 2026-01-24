# BWPrather Law - Monthly Billing System

⚖️ **Simple, Professional Billing in 15 Minutes Per Month**

---

## Quick Start

### For the Attorney (User):

**Option 1: Use the Web App** (Recommended)
1. Open your browser
2. Go to the billing app URL (provided by your tech support)
3. Click "Process Monthly Billing"
4. Follow the instructions on screen
5. Open Google Sheets when prompted
6. Follow step-by-step guides in each sheet

**Option 2: Run Locally**
1. Double-click `Run Billing App.bat`
2. Browser will open automatically
3. Follow same steps as Option 1

---

## What This System Does

✅ Processes all your communications:
- Emails (sent and received)
- Phone calls (with actual duration)
- Text messages

✅ Calculates billing automatically:
- Matches communications to clients
- Calculates billable hours
- Generates billing amounts

✅ Provides review tools:
- Lists unmatched contacts for review
- Shows billing statistics
- Generates invoices

---

## Monthly Workflow (15 Minutes)

### Step 1: Process Billing (5 min)
- Open web app
- Click "Process Monthly Billing"
- Wait for processing
- Review statistics

### Step 2: Review Contacts (5 min)
- Open Google Sheets
- Go to ReviewQueue_Emails
- Add important contacts to Contacts sheet
- Re-run processor if needed

### Step 3: Add Fees (3 min)
- Go to Invoice_Items sheet
- Add court fees, charges, adjustments
- Follow instructions in sheet

### Step 4: Generate Invoice (2 min)
- Go to Mock_Invoice sheet
- Export to PDF
- Send to client

---

## Google Sheets Link

All your data is stored in Google Sheets:
https://docs.google.com/spreadsheets/d/1FWzoQbKiEVUte7nErU991BURNXwvmyvucqSwQBnNS_g

### Key Sheets:
- **INSTRUCTIONS** - Start here! Overview and workflow
- **ReviewQueue_Emails** - Contacts to review and assign
- **Contacts** - Your master contact list
- **Invoice_Items** - Add fees and adjustments here
- **Comm_Fact** - All billing data (read-only)
- **Control_Panel** - Adjust billing rates

**Each sheet has detailed instructions at the top - just follow them!**

---

## Need Help?

1. **Check Google Sheets** - Each sheet has step-by-step instructions
2. **Check INSTRUCTIONS sheet** - Overview of entire workflow
3. **Contact tech support** - If you're stuck

---

## Files in This Package

### For Users:
- **README.md** (this file) - Quick start guide
- **Run Billing App.bat** - Double-click to run (Windows only)

### For Tech Support:
- **app.py** - Main web application
- **requirements.txt** - Python dependencies
- **DEPLOYMENT_README.md** - Deployment instructions
- **credentials.json** - Google OAuth (KEEP SECRET)

### Processing Scripts (Optional):
- **process_monthly_billing.py** - Command-line version
- **add_instructions_to_sheets.py** - Add instructions to Google Sheets

---

## System Requirements

- Windows 10 or higher (for local installation)
- OR any device with a web browser (for web app)
- Internet connection
- Google account with access to the spreadsheet

---

## Security Note

**credentials.json** contains sensitive authentication information.
- Keep it secure
- Do not share publicly
- Do not email

---

## Version Information

- **Version**: 2.0 (Rebuilt System)
- **Last Updated**: January 2026
- **Status**: Production Ready

---

*Designed for simplicity, reliability, and professional billing*

*Questions? Check the INSTRUCTIONS sheet in Google Sheets first!*
