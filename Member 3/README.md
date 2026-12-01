# Stego Studio (Member 3)

A website for hiding a secret message inside a picture or an ordinary sentence, downloading the result, and revealing it again later. Manual mode keeps or shares the file yourself. Automatic delivery mode now stores the resulting stego payload and a protected secret for the intended receiver in a server inbox.

- **Accounts.** Sign up with an e-mail address and a password. Email ownership is **not confirmed in default local demo mode**. To enable real emailed codes, configure SMTP and start with `STEGO_VERIFY_EMAIL=1`. Accounts created in demo mode must confirm their email when verification is turned on.
- **Hide.** Pick a picture from the built-in gallery of 10, one of your own, or an upload (PNG, JPEG, BMP, iPhone HEIC). Write the secret and a password (at least 6 characters), choose PNG, JPEG or BMP, and the stego picture downloads straight away. A black-and-white picture stays black-and-white. *Text* mode hides the secret in invisible characters inside a visible sentence; copy it or save it as `.txt`. A meter shows how much the picture can hold, and **X-ray** / **Show hidden** let you see where the message went.
- **Reveal.** Upload (or drop) a stego picture, or paste stego text, enter the password, and the message appears. After 5 wrong passwords in 15 minutes the account has to wait; Sign in is limited the same way.
- **Gallery / Learn / History / Testing / Settings** in the left column. Learn and History come from Member 4, Testing from Member 5.

**Storage:** Manual hide/reveal still does not store the secret or stego output. **Automatic delivery** stores the stego text/image and an AES-GCM-wrapped random per-message secret until the receiver deletes the message or an account is deleted. This is a trusted-server prototype, **not end-to-end encryption**. The secret is held by the server (wrapped in the SQLite database using a key derived from `data/secret.key`); an attacker who steals both the database and server key could decrypt messages. Protect and back up `data/secret.key`.

## Run it

From this `Member 3` folder, on **Windows**:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

On **macOS / Linux**:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python app.py
```

Open http://127.0.0.1:5000, create an account, hide a message, then open the downloaded picture in **Reveal**.

### Sending real verification e-mails

Real verification requires an actual SMTP sender (a Gmail address plus an **App Password**; needs 2-Step Verification). Easiest way, from the Member 3 folder:

```sh
python setup_email.py        # asks for the address and App Password, tests the login, saves data/mail.env
```

(In GitHub Codespaces you can instead add `SMTP_USER` and `SMTP_PASS` as Codespaces secrets.) **Restart the server afterwards.** Codes are then switched on automatically (`STEGO_VERIFY_EMAIL=auto` is the default; `=1` forces it on, `=0` off). Never commit `data/mail.env` or share the password.

**Accounts live on one computer.** `data/stego.db` belongs to the machine or Codespace that runs the site. An account created on a friend's copy does not exist on yours, so a code or password from her copy will not work on yours. Use `python manage_users.py list` / `reset-password` / `verify` / `delete` to repair accounts (stop the server first).

In **Windows Command Prompt** from Member 3, stop the server with Ctrl+C, then:

```cmd
set STEGO_VERIFY_EMAIL=1
py app.py
```

The code will now be mailed to the registering account's inbox. **If SMTP is missing, registration shows an error instead of falsely claiming an email was sent.** To explicitly test printed codes on a private local machine only, additionally run `set STEGO_CONSOLE_CODE_DEMO=1`; this is NOT real proof of email ownership. Default mode with no mail settings permits demo registration and clearly warns that email addresses have not been verified. **Existing demo accounts must confirm their emails when real verification is enabled.**

When testing real SMTP, use an email address you own; do not use real user credentials or sensitive secrets in this local prototype.

JPEG, PNG, BMP and text all work out of the box; no compiled helper is needed any more.

## Files

| File | Purpose |
|---|---|
| `app.py` | Flask server: pages, auth, profile, gallery, hide and reveal API |
| `db.py` | SQLite schema and helpers (`data/stego.db`): accounts and own gallery pictures |
| `mailer.py`, `mail.env.example` | SMTP sending of verification codes; settings template |
| `templates/index.html` | The single page: sign-in, app shell, Hide and Reveal |
| `static/app.css`, `static/app.js` | Design (blue and white, dark mode) and page behaviour |
| `static/gallery/` | The 10 built-in pictures (`tools/make_gallery.py` regenerates them) |
| `data/` | Created at run time: database, own gallery pictures, avatars, session key. Not committed. |

Image steganography is imported from `../Member 1/image_stego.py` and text steganography from `../Member 2/text_stega.py`; nothing is copied.

## API (for the report)

| Method and path | Purpose |
|---|---|
| `POST /api/auth/register`, `/verify`, `/resend`, `/login`, `/logout` · `GET /api/me` | Accounts, e-mail code, session |
| `POST /api/me`, `POST/DELETE /api/me/avatar`, `DELETE /api/me` | Name, password, preferences, profile picture, delete account |
| `GET/POST /api/gallery`, `DELETE /api/gallery/<id>` | Built-in and own pictures |
| `POST /api/image/capacity` | How much a picture can hold |
| `POST /api/hide` | `carrier=image`: returns the stego picture as a download. `carrier=text`: returns `{ok, text}` |
| `POST /api/reveal` | Picture upload or pasted text (+ password) → `{ok, message}` |


## NEW: automatic symmetric-key delivery (KDC-inspired demo)

This is a **small custom trusted-server key manager**, not an implementation of Kerberos.

- **Sender:** Sign in, choose Hide → Text or Image, check **Automatically encrypt & send to a registered user**, enter the registered receiver's email address, write secret, and press Hide.
- The Flask server uses `secrets.token_urlsafe(32)` to create a **fresh high-entropy secret**. The existing image/text algorithms apply scrypt with their own random salts to derive AES-256-GCM keys (image also derives its password-dependent placement route). Thus, strictly speaking, the server creates a *secret used to derive the AES key*, not the final AES key itself.
- The server stores that secret wrapped using AES-GCM and an app-specific derived vault key. It also stores the encrypted stego output in a per-recipient inbox. The secret does not travel to the sender's or receiver's browser; Hide and Reveal perform crypto server-side.
- **Receiver:** Sign out and sign in with the receiver's account, open Reveal → Inbox → Refresh (if needed) → select a message → **Load** → **Reveal**. No stego password is required. A logged-in, authorized receiver can also delete inbox items.
- **Manual password mode remains unchanged** (including no-password demo mode, split/spread images, and self-destruct). Automatic delivery currently supports **one text carrier or one image** per message; it does not support split/spread images or self-destruct. A maximum of 100 inbox messages per recipient and 12 MB per auto-delivered image keeps local testing bounded.
- **Local demo only.** Everyone must connect to the *same running Flask server and SQLite database*, not separate `127.0.0.1` installations. For deployment use HTTPS, secure cookies, CSRF defenses, quotas, monitoring, and real email verification (`STEGO_VERIFY_EMAIL=1` with SMTP). Email verification is OFF by default, so demo registrations do NOT prove email ownership. Emails registered only in demo mode are rechecked if real verification is subsequently enabled. Do not use this prototype for real confidential information.
- Key storage, account access controls, deletion and independent backup policies need full security review before production; this is a teaching demonstration.

New API: `GET /api/auto/inbox`, `GET /api/auto/<id>`, `DELETE /api/auto/<id>` (authenticated recipient only). Form parameter `automatic=1`, `recipient=<registered email>` on `/api/hide`; `auto_message_id=<id>` on `/api/reveal`.


## Recipient protection update (November 30, 2026)

Automatic mode now defaults to external sharing. Choose the registered receiver, copy the stego text or download the stego image, and send it normally. The receiver signs in on the same server, uploads or pastes the carrier in Reveal, leaves the password blank, and clicks Reveal. No account password or message key is embedded in the carrier. The server stores a SHA-256 identifier of the hidden packet (text) or validated stego header (image), the recipient ID, and the AES-GCM-wrapped random message secret. Only the recipient's authenticated lookup can retrieve the secret. An optional inbox copy retains the existing inbox functionality. Existing inbox entries are supported through an additive migration. External-only entries do not save the carrier itself and persist until either account is deleted (limit 10,000 per sender). Deleting an inbox copy removes the associated key.

Manual password and unencrypted modes remain available; split, spread, QR and manual expiry remain supported. Automatic mode currently supports one image or one text, without expiry. Both users must use the same running server and database. Local demo email addresses are not verified; for actual email ownership enable SMTP verification. This is not end-to-end encryption, and detectable stego data may remain. Share PNG/BMP as original files and do not resize/crop; JPEG re-encoding is tolerated only when the original algorithm can recover the payload. Text platforms may strip invisible characters.

Capacity is measured in UTF-8 bytes, not characters. The gallery displays the measured encrypted PNG baseline; the selected carrier meter recalculates for output format and lock state. Text has a 65,535-byte algorithm limit, not a visible-text-length limit.
