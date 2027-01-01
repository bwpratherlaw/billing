## Monthly billing, start to finish

Open https://bwpratherlaw-billing.streamlit.app/. If it says it is asleep, click **Yes, get this app back up!**

### Step 1 - Set the billing period and get the emails
1. Pick the **Start Date** and **End Date**. These are the billing period. They are remembered and saved to the spreadsheet.
2. Click **Extract Emails** once. It works one day at a time and continues by itself.
3. Keep the tab open and the computer awake until it says **Finished**. If the page stops, reload it and it carries on.
4. If it lists missing dates, run those dates again. Then set the billing period back.

![Step 1](step1.png)

### Step 2 - Upload the AT&T bills (calls and standard texts)
1. Choose each **Talk** and **Text** bill file in the upload box, **one at a time**, and wait for the green message.
2. Upload each bill **once**. A second upload bills the same calls twice.
3. Putting a file into the Google Drive folder does **not** load it.

![Step 2](step2.png)

### Step 2 (continued) - Add iMessages from the iPhone
iMessages (blue bubbles) are not on the AT&T bill. Do this every billing period.

**On the Windows PC**

1. One time only: install **Apple Devices** from the Microsoft Store.
2. Plug the iPhone into the PC, unlock it and tap **Trust**.
3. In Apple Devices, open the iPhone. Leave **Encrypt local backup** unticked, then click **Back Up Now**.

**On the billing page**

4. Click **Choose File**. Paste `%USERPROFILE%\Apple\MobileSync\Backup` into the address bar and press Enter.
5. Open the newest folder, then the folder named **3d**. Pick the file whose name starts with **3d0d7e5f**.
6. Check the count, then click **Add these iMessages to Phone_Raw**.

![Choose the message file](imsg.png)

![After the file is read](imessage.png)

*The second picture uses made-up test messages.*

Only the date, time, sent/received and phone number are sent to the billing system. The message wording is read on your PC and goes no further. Messages already added are skipped. Group chats are not included.

**Protect the backup:** it holds everything on the phone and is not encrypted. Use only your own password-protected PC, and delete the backup when you are done (Apple Devices, Manage Backups).

### Step 3 - Check the spreadsheet
1. **Contacts:** every client needs their email and mobile number, or their items are left "Unassigned" and are not billed.
2. **Control_Panel:** check the hourly rate.
3. **Invoice_Items:** enter court appearances, court fees and other charges with Type **Fee**, and legal work with Type **Labor**.

### Step 4 - Process Monthly Billing
1. Click **Process Monthly Billing**.
2. Look at **ReviewQueue_Emails** and **ReviewQueue_Phones**. Add any client addresses or numbers to **Contacts**, then process again.

![Step 4](step4.png)

### Step 5 - Invoices
1. Set the **Invoice date** (it starts as today).
2. Generate one client's invoice first and read it before generating all or emailing.

![Step 5](step5.png)

## How time is billed
- Time is shown in **hours and tenths**, rounded up every 6 minutes.
- **Calls:** call length plus the 2-minute wrap-up, rounded up once.
- **Texts and iMessages:** outgoing ones are billed; incoming ones are listed at zero.
- **Emails:** sent and received emails use the minutes set on Control_Panel.

## What to run again after a change

| What changed | Run |
|---|---|
| Emails, bills, iMessages, Contacts, rate or billing dates | Step 4, then Step 5 |
| Fees, labor, invoice date | Step 5 only |
