# Update: mandatory e-mail verification, gallery protection, AI pictures, full-width pages

## What changed
- **Mandatory Gmail verification.** Every account must type a 6-digit code e-mailed through Gmail SMTP (STARTTLS, port 587). Codes expire after 10 minutes, allow 5 wrong tries, can be re-sent every 45 s, and are limited per network address. Unverified users cannot sign in or call any API. The App Password is read from `Member 3/data/mail.env` (git-ignored; spaces are ignored) and is not in any source file. If no sender mailbox is set up, registration is refused. `STEGO_VERIFY_EMAIL=0` is for the automated tests only.
- **Self-destruct removed.** It was only a date label inside the message that the website enforced; it is not a cryptographic guarantee, so it gave a false sense of safety. Pictures made while it existed still read normally (the label is stripped and the date ignored).
- **X-ray removed.** It displayed the least-significant-bit layer and invited comparing against the cover. **Compare** and **Changes** remain for covers the user owns.
- **No "stego" in file names.** Downloads are `picture-xxxx.png`, `qr-code.png`, `text.txt`. The "close to the original but small changes are visible" sentence is gone; the green "Looks identical" line shows only at PSNR 40 dB or more.
- **Built-in gallery protected.** Full-size originals are never sent; thumbnails and previews are lossy, login-only and `no-store`; right-click and drag are disabled; the Changes map for a gallery cover is drawn on the server with a rate limit.
- **Generate with AI.** A new cover picture from a prompt or at random, with a size and capacity chooser (`Member 3/imagegen.py`).
- **Layout.** Learn, History and Testing now use the full page width.
- **Member 1 patch.** The +/-1 (LSB-matching) fix from "Hi Rachel!" was applied to `Member 1/image_stego.py`, its tests and its technical guide.

## Tests on the final code
Member 1: 31 pass. Member 3: 88 pass (the 3 real-SMTP tests need `pip install aiosmtpd`). Member 4: 18 pass. Member 5: 265 pass (1 expected failure, issue 8). Browser check: 32 of 32 UI checks pass. Real Gmail delivery and the real AI services could not be reached from the build sandbox, so they were tested only against a local SMTP server and mocks.

---

# Recipient protection and capacity update

## What changed
- External automatic sharing for text and image: signed-in receiver can reveal directly without a password, using a recipient-scoped SHA-256 identifier and the existing encrypted server-side secret vault. No carrier is stored unless the sender selects the optional inbox copy. Legacy inbox records are supported.
- Manual password and unencrypted options remain intact. Existing split, spread, self-destruct, QR, gallery and testing modules are retained. Automatic mode remains limited to a single carrier without self-destruct.
- Carrier-first message input, UTF-8 byte counters, remaining capacity, stale-request protection, and gallery PNG capacity labels. All ten existing 960 × 720 gallery images measure 55,483 encrypted PNG payload bytes each.
- Learn and History clarify automatic protection and privacy. Image codec changes only factor out its existing header reader; AES-GCM, scrypt, matrix embedding and JPEG QIM/ECC remain unchanged.

## Validation performed on a separate copy
- All 19 image tests passed, including 2 new header identifier tests and original JPEG, HEIC, capacity, wrong-password and corruption tests. Native JPEG helper built to a temporary location (not bundled).
- 4 English/Arabic text round trips, 4 wrong/missing password checks and 4 capacity checks passed.
- Actual gallery capacities computed for all 10 images. Python syntax compilation and JavaScript syntax check passed.
- Full Flask integration tests could not run in the provided environment because Flask, Werkzeug and segno are unavailable, and the package installer could not resolve Flask. New integration tests are included in Member 3/tests/test_automatic_delivery.py. Browser UI, SMTP, QR and live platform transfer are not verified here. Do not claim production-ready or fully tested.

## Run locally
Follow the existing project startup instructions. Install the requirements from Members 3 and 5 and build the JPEG helper as documented by Member 1. Run `python -m unittest discover -s tests -v` in Member 3; it uses temporary accounts and a temporary database, not real data. For the demo, make three test accounts on the same server. Hide for Aya; send the output as original file or exact text, reveal with Aya logged in and password blank, then show that Hawraa cannot reveal the same carrier. Keep `data/secret.key` private and backed up, and enable real SMTP verification before claiming verified email ownership. No live accounts or Drive files were modified.

## Latest fix round (Member 1 request)
- **JPEG no longer needs the native helper.** The DCT engine is now pure Python/NumPy (`Member 1/image_stego.py`). This removes "JPEG is not available on this server yet" for good (it happened on GitHub Codespaces, where the helper was never built).
- **WhatsApp-safe JPEG mode** (default on the website): output is at most 1024 px on the long side, so WhatsApp/Telegram/Instagram only re-compress it and the message survives. Tested with a simulated chat pipeline. PNG/BMP must be sent as a *Document*, because chat apps convert them to JPEG photos (which erases LSB data).
- **Reveal** now reads either method whatever the file type, and says in plain words when a picture holds no message (and why a WhatsApp photo of a PNG stego image loses it).
- **HEIC** (iPhone) is listed on Hide and Reveal, with a server-side preview for browsers that cannot show it.
- **E-mail codes:** automatic once SMTP is configured (`python setup_email.py` or Codespaces secrets); mail errors are shown clearly; STARTTLS required. `manage_users.py` repairs accounts. Accounts are per machine/Codespace.
- Fixed: MPO ("JPEG from a phone") and 16-bit PNG inputs.
- Obsolete: `Member 1/support/native/jpegtool.c` and `support/CMakeLists.txt` (kept for reference only).
