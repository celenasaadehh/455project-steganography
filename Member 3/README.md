# Stego Studio (Member 3)

A website for hiding a secret message inside a picture or an ordinary sentence, downloading the result, and revealing it again later. Manual mode keeps or shares the file yourself. Automatic delivery mode now stores the resulting stego payload and a protected secret for the intended receiver in a server inbox.

- **Accounts.** Sign up with an e-mail address and a password. **E-mail verification is mandatory:** a 6-digit code is e-mailed through Gmail SMTP and the account cannot sign in, hide, reveal or use any other feature until the code is typed in. A code is valid for **10 minutes**, allows **5 wrong tries**, can be re-sent only every **45 seconds**, and each network address is limited to 10 code e-mails per 15 minutes. Only a hash of the code is stored. If the sender mailbox is not set up (see below), registration is refused with an error instead of silently skipping verification.
- **Hide.** Pick a picture from the built-in gallery of 10, one of your own, or an upload (PNG, JPEG, BMP, iPhone HEIC). Write the secret and a password (at least 6 characters), choose PNG, JPEG or BMP, and the picture downloads straight away (named `picture-xxxx.png`, never anything that says what it is). A black-and-white picture stays black-and-white. *Text* mode hides the secret in invisible characters inside a visible sentence; copy it or save it as `.txt`. A meter shows how much the picture can hold, and **Compare** (slider) and **Changes** (a map of every pixel that changed) show what the hiding did. **Generate with AI** makes a brand-new picture to hide in (see below).
- **Reveal.** Upload (or drop) the picture, or paste the text, enter the password, and the message appears. After 5 wrong passwords in 15 minutes the account has to wait; Sign in is limited the same way.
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

### Verification e-mails (mandatory) and the Gmail setup

Every account must confirm its e-mail with a 6-digit code, so the site needs a sender mailbox. It uses **Gmail SMTP** (`smtp.gmail.com`, port 587, STARTTLS) with an **App Password** (the Google account needs 2-Step Verification; create one at https://myaccount.google.com/apppasswords).
The sender settings live in **`Member 3/data/mail.env`**, never in source code. `data/` is git-ignored, so the password is not committed. Easiest way, from the Member 3 folder:

```sh
python setup_email.py        # asks for the address and App Password, tests the login, saves data/mail.env
```

or copy `mail.env.example` to `data/mail.env` and fill in `SMTP_USER` and `SMTP_PASS` (spaces in the App Password are ignored). In GitHub Codespaces you can instead add `SMTP_USER` and `SMTP_PASS` as Codespaces secrets. **Restart the server afterwards.** On the real server nothing else needs to be switched on: verification is always on.

How it behaves:

| Rule | Detail |
|---|---|
| Code | 6 digits, random, valid for 10 minutes, stored only as a hash, single use |
| Wrong codes | 5 tries, then the code is void and a new one must be requested |
| Re-sending | at least 45 seconds apart; at most 10 code e-mails per network address per 15 minutes |
| Not verified yet | sign-in re-sends a code and shows the code box; every other page and API call is refused |
| No mailbox set up | the server prints a warning at start and **registration is refused**; it never pretends an e-mail was sent |
| Failed SMTP login or send | the user sees a plain error and no code is claimed to be sent |

Only for tests: `STEGO_VERIFY_EMAIL=0` switches verification off so the automated tests can create hundreds of throw-away accounts in a temporary database. **Never set it on a real server.** `STEGO_CONSOLE_CODE_DEMO=1` prints codes to the console instead of mailing them (private development machine only; it proves nothing about the e-mail address).

**Accounts live on one computer.** `data/stego.db` belongs to the machine or Codespace that runs the site. An account created on a friend's copy does not exist on yours. Use `python manage_users.py list` / `reset-password` / `verify` / `delete` to manage accounts on the machine that hosts them.

When testing real SMTP, use an email address you own; do not use real user credentials or sensitive secrets in this local prototype.

JPEG, PNG, BMP and text all work out of the box; no compiled helper is needed any more.

## Files

| File | Purpose |
|---|---|
| `app.py` | Flask server: pages, auth, profile, gallery, hide and reveal API |
| `db.py` | SQLite schema and helpers (`data/stego.db`): accounts and own gallery pictures |
| `mailer.py`, `mail.env.example`, `setup_email.py` | Gmail SMTP sending of verification codes; settings template; guided setup that writes `data/mail.env` |
| `imagegen.py` | Makes a new cover picture from a prompt or at random (OpenAI, Pollinations or a local fallback) |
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
| `GET /api/image/generate/options`, `POST /api/image/generate` | Sizes and capacities on offer; make a new picture (prompt optional) |
| `POST /api/image/changes` | Map of changed pixels for a built-in gallery cover, drawn on the server (the original never reaches the browser) |
| `GET /gallery/<id>/thumb`, `/gallery/<id>/preview` | Small lossy, login-only pictures for the gallery. There is no full-size built-in picture address |
| `POST /api/hide` | `carrier=image`: returns the stego picture as a download. `carrier=text`: returns `{ok, text}` |
| `POST /api/reveal` | Picture upload or pasted text (+ password) → `{ok, message}` |


## Generate with AI

In **Hide → choose a picture → Generate with AI** the website makes a brand-new cover picture. The prompt is optional (**Random idea** fills one in; leave it empty for a random picture). It asks for the **size** (640 × 480 up to 1920 × 1080) and **how much you want to hide** (a sentence up to a document), shows how many bytes each size holds as PNG and as WhatsApp-safe JPEG, and disables sizes that are too small for the chosen amount.
Engines (`STEGO_IMAGE_ENGINE`, or `ENGINE=` in `data/image.env`): `openai` (needs `OPENAI_API_KEY`), `pollinations` (free, no key) or `local` (made on this computer from noise and colour). Default `auto` tries OpenAI if a key is set, then Pollinations, then falls back to `local` and says so.
Privacy: with an AI engine the **prompt is sent to that service** (the page says so). The picture is never stored on the server and uses a fresh random seed, so nobody can recreate it from the prompt. A little film grain is added so smooth areas do not give the changes away.

## Why the built-in gallery pictures cannot be downloaded

The 10 gallery pictures are public, so anyone could compare one with a downloaded result and see exactly which pixels changed. The website therefore never sends them at full size: `/static/gallery` is blocked, thumbnails and previews are lossy, login-only and `no-store`, right-click and drag are disabled on them, and the **Changes** map for a built-in cover is computed on the server with a rate limit and a size limit. A browser cannot be made truly unable to save what it shows, but the exact original pixels are not available to it. For the strongest protection use **Generate with AI**, your own picture or an upload: nobody else has those originals.

## Tests

```sh
cd "Member 3"
python -m unittest discover -s tests -v      # 88 tests; 3 of them need:  pip install aiosmtpd  (otherwise they are skipped)
```

The 3 `aiosmtpd` tests talk to a real local SMTP server (login with the App Password, STARTTLS-style conversation, full sign-up). `test_email_verification.py` (25) covers the mandatory code flow with a fake Gmail server: codes sent and hashed, 10-minute expiry, 5 tries, resend gap, per-address limit, unverified users refused everywhere, the password kept out of the source code, and the `mail.env` parsing. `test_gallery_names_generator.py` (35) covers neutral file names, the protected gallery, the Changes map and the generator.

## Update (December 1, 2026): inbox removed, full Arabic

- **Inbox removed from the website.** The Reveal-page Inbox and the "save a copy in the receiver's inbox" switch are gone; automatic mode always works by sending the result yourself (the receiver uploads it to Reveal while signed in). The `/api/auto/inbox` routes below are kept only for old records and the tests. The sections below describe the earlier inbox design.
- **Arabic everywhere.** `static/i18n.js` now also translates whole paragraphs (`BLOCKS`) and loads each member's own translations: `Member 4/static/member4-ar.js`, `Member 4/static/member4-ask-ar.js`, `Member 5/static/member5-ar.js` (see `i18n.add()`). Open any page with `?lang=ar` to check it.

## NEW: automatic symmetric-key delivery (KDC-inspired demo)

This is a **small custom trusted-server key manager**, not an implementation of Kerberos.

- **Sender:** Sign in, choose Hide → Text or Image, check **Automatically encrypt & send to a registered user**, enter the registered receiver's email address, write secret, and press Hide.
- The Flask server uses `secrets.token_urlsafe(32)` to create a **fresh high-entropy secret**. The existing image/text algorithms apply scrypt with their own random salts to derive AES-256-GCM keys (image also derives its password-dependent placement route). Thus, strictly speaking, the server creates a *secret used to derive the AES key*, not the final AES key itself.
- The server stores that secret wrapped using AES-GCM and an app-specific derived vault key. It also stores the encrypted stego output in a per-recipient inbox. The secret does not travel to the sender's or receiver's browser; Hide and Reveal perform crypto server-side.
- **Receiver:** Sign out and sign in with the receiver's account, open Reveal → Inbox → Refresh (if needed) → select a message → **Load** → **Reveal**. No stego password is required. A logged-in, authorized receiver can also delete inbox items.
- **Manual password mode remains unchanged** (including no-password demo mode and split/spread images). Automatic delivery currently supports **one text carrier or one image** per message; it does not support split/spread images. A maximum of 100 inbox messages per recipient and 12 MB per auto-delivered image keeps local testing bounded.
- **Local demo only.** Everyone must connect to the *same running Flask server and SQLite database*, not separate `127.0.0.1` installations. For deployment use HTTPS, secure cookies, CSRF defenses, quotas, monitoring, and keep the Gmail App Password only in `data/mail.env` (or as an environment secret). E-mail verification is always on, so every account has proven it can read its address. Do not use this prototype for real confidential information.
- Key storage, account access controls, deletion and independent backup policies need full security review before production; this is a teaching demonstration.

New API: `GET /api/auto/inbox`, `GET /api/auto/<id>`, `DELETE /api/auto/<id>` (authenticated recipient only). Form parameter `automatic=1`, `recipient=<registered email>` on `/api/hide`; `auto_message_id=<id>` on `/api/reveal`.


## Recipient protection update (November 30, 2026)

Automatic mode now defaults to external sharing. Choose the registered receiver, copy the stego text or download the stego image, and send it normally. The receiver signs in on the same server, uploads or pastes the carrier in Reveal, leaves the password blank, and clicks Reveal. No account password or message key is embedded in the carrier. The server stores a SHA-256 identifier of the hidden packet (text) or validated stego header (image), the recipient ID, and the AES-GCM-wrapped random message secret. Only the recipient's authenticated lookup can retrieve the secret. An optional inbox copy retains the existing inbox functionality. Existing inbox entries are supported through an additive migration. External-only entries do not save the carrier itself and persist until either account is deleted (limit 10,000 per sender). Deleting an inbox copy removes the associated key.

Manual password and unencrypted modes remain available; split, spread, QR and manual expiry remain supported. Automatic mode currently supports one image or one text, without expiry. Both users must use the same running server and database. Local demo email addresses are not verified; for actual email ownership enable SMTP verification. This is not end-to-end encryption, and detectable stego data may remain. Share PNG/BMP as original files and do not resize/crop; JPEG re-encoding is tolerated only when the original algorithm can recover the payload. Text platforms may strip invisible characters.

Capacity is measured in UTF-8 bytes, not characters. The gallery displays the measured encrypted PNG baseline; the selected carrier meter recalculates for output format and lock state. Text has a 65,535-byte algorithm limit, not a visible-text-length limit.
