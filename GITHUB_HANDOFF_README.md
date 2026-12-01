# Stego Studio — team handoff (safe to share)

This is a **clean copy** of the working project, ready for your teammates or GitHub. It retains all five members' source code, the updated text-steganography algorithm, the automatic encrypted-message inbox, and the email-verification implementation.

## What changed for this handoff

- Hide → automatic encryption: removed the redundant yellow local-demo status paragraph. The page now explains plainly that encrypted text/images are stored in the receiver's **Stego Studio inbox, not sent by email**.
- Reveal → Inbox: incoming messages now clearly begin with **From:** followed by the sender's account information.
- Removed local `Member 3/data/` from this shared copy (private Gmail SMTP App Password, secret key, users, messages and attachments). **These are deliberately not in this ZIP.**
- Removed Python `__pycache__` files and strengthened the root `.gitignore` to prevent committing local credentials.
- **Member 5's files are unchanged.** All five members' code and reference assets are retained.

## Windows: run the website

1. Extract the ZIP and open `455project-steganography-main/Member 3`.
2. Click the File Explorer address bar, enter `cmd`, and press Enter.
3. Install dependencies if required: `py -m pip install -r requirements.txt`.
4. Run `py app.py` and open <http://127.0.0.1:5000>.
5. For **automatic delivery**, two users must register on **the same running server** (not separate local copies). Sender chooses Hide → automatic delivery and enters the receiver's registered email. Receiver opens Reveal → Inbox → Load → Reveal.

The database and `data/secret.key` are created automatically on first run. **Old local accounts, received messages and keys are intentionally excluded** from the shared ZIP. Continue using your original local project folder if you need those old messages. Do not copy other users' account databases to GitHub.

## Real email verification (each developer configures this privately)

1. Create `Member 3/data/` if missing.
2. Copy `Member 3/mail.env.example` to `Member 3/data/mail.env`.
3. Easiest: inside Member 3 run `python setup_email.py` (asks for the Gmail address and App Password, tests the login, writes `data/mail.env`). In GitHub Codespaces you may instead add `SMTP_USER` and `SMTP_PASS` as Codespaces secrets. Never use the Gmail account's normal login password.
4. Restart the server (`python app.py`). E-mail verification is mandatory: there is no switch to turn it off on a real server.

5. Register with a real, previously unused email address and check that the 6-digit code arrives in that inbox. Codes are sent through Gmail SMTP; **hidden messages are not emailed**.

No Gmail credentials are included in this ZIP, and the App Password must never be put in source code: it lives only in `Member 3/data/mail.env` (git-ignored, created by `python setup_email.py`). If the sender mailbox is not set up, the server prints a warning and **registration is refused**; no account can be used before its 6-digit code is typed in (codes last 10 minutes, 5 tries, 45 s between e-mails). `STEGO_VERIFY_EMAIL=0` exists only for the automated tests.

## Security and responsibility

- **Member 2:** Zero-width Unicode text encoding/decoding, distributed placement, scrypt and AES-GCM integration. Encrypted text remains detectable as Unicode characters; AES protects its contents, not its existence.
- **Member 3:** Flask accounts, SMTP email verification, shared SQLite inbox, authorization, and automatic server-managed secrets. **The server can decrypt messages.** This is not end-to-end encryption.
- **Member 1:** Image-steganography implementation. 
- **Member 4:** Learn/History materials and integration.
- **Member 5:** Testing and steganalysis; the test suites were updated only where self-destruct tests had to be replaced, and the Testing, History, Learn pages were widened to full page width.

The application uses localhost HTTP for demonstration. Before internet deployment, use HTTPS, secure session cookies, CSRF protection, sender-email setup, and a server/key-storage security review. **Do not publish local `data/`, any real `.env` or `.key`, or account databases.**

## GitHub

Upload the *contents* of `455project-steganography-main` to your shared repository, preserving all `Member 1` … `Member 5` folders. **Coordinate with teammates before overwriting their existing files.** If secrets were ever committed in the past, deleting them from a new ZIP is not enough: revoke/rotate the credentials and clean the repository history.
