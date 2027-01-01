# Changelog

## 2.0.6 - 12/31/2026 (bekki)
- Step 2 can add iMessages from an iPhone backup message file. It is read in the browser; only date, time, direction and number reach the server. Re-adding skips ones already on the sheet.
- Instructions tab and the downloadable User Guide rewritten (USER_GUIDE.md, guide_images, PDF).
- Why: iMessages are not listed on AT&T bills, so client texts were not billed.

## 2.0.5 - 12/31/2026 (bekki)
- Invoice: readable Type/Description/Contact/Hours columns; incoming and outgoing texts listed; "Additional Charges & Fees" always shown with a total.
- Text numbers with a leading 1 now match Contacts (no text had matched a client).
- The page's start/end dates are remembered and written to Control_Panel; Step 5 has an invoice date (defaults to today) that is written too.
- Date column shows month/day; separate Email, Call and Text sections with subtotals and a grand total.
- Why: David's review of the Irving Katz invoice.

## 2.0.4 - 12/31/2026 (bekki)
- Billing shows time as hours and tenths, rounded up to the next 6 minutes (Comm_Fact and invoices). Raw phone minutes are unchanged.
- Calls: wrap-up minutes are added to the actual time, then rounded up once (was: round, then add, billing odd amounts such as 8 minutes).
- Comm_Fact columns: ActualHours, BilledHours, RateApplied.

## 2.0.3 - 12/31/2026 (bekki)
- A long date range now runs as a chain of about one-minute steps and continues by itself.
- Progress is kept in the page address, so a reload or app restart resumes where it was. Stop button added.
- Why: long runs stopped twice with no error (09/29 and 11/18).

## 2.0.2 - 12/31/2026 (bekki)
- Email extraction works one day at a time and saves each day before the next (fixes EOF failures on long ranges).
- Reconnects and retries when Yahoo drops the connection; lists any day or email it could not fetch instead of skipping silently.
- Subjects, names and message text are stored as text, so Sheets cannot turn them into formulas, dates or numbers.
- Re-running a date range skips emails already saved, including rows whose time Sheets shows as 9:05:00.
- Why: a long extraction failed with EOF and saved nothing.

## 2.0.1 - 12/29/2026 (bekki)
- Bill outgoing texts only (incoming texts are 0 minutes), per David.
- Stop with an error if HourlyRate is missing, instead of using $500.
- Removed the Yahoo app password from the code; it now comes only from Streamlit Secrets.
