# Changelog

## 2.0.2 - 12/31/2026 (bekki)
- Email extraction works one day at a time and saves each day before the next (fixes EOF failures on long ranges).
- Reconnects and retries when Yahoo drops the connection; lists any day or email it could not fetch instead of skipping silently.
- Subjects or names starting with = + - @ are stored as text, not formulas.
- Why: a long extraction failed with EOF and saved nothing.

## 2.0.1 - 12/29/2026 (bekki)
- Bill outgoing texts only (incoming texts are 0 minutes), per David.
- Stop with an error if HourlyRate is missing, instead of using $500.
- Removed the Yahoo app password from the code; it now comes only from Streamlit Secrets.
