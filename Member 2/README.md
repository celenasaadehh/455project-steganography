# Member 2 — Text Steganography (distributed version)

- **What stays the same:** English: 2 bits per zero-width Unicode character; Arabic: 1 bit per character. UTF-8 packets, scrypt and optional AES-256-GCM, CRC32 for unlocked messages, backward-compatible decoding.
- **Improved placement:** The code now distributes invisible symbols evenly after successive spaces. A short carrier still works, but may need many symbols per space (easy to detect).
- **Packet tags:** DS (new distributed unlocked), DL (new distributed locked); original TS/TL and early website ZW can still be read.
- **Automatic key management:** No new AES algorithm is needed. In Member 3, `secrets.token_urlsafe(32)` creates a fresh random secret per message. The Flask app calls `text_stega.hide(carrier, secret, generated_secret)`; this module derives the AES key via scrypt and encrypts with AES-GCM. The server maintains the receiver inbox and secure storage of the generated secret.
- **Manual password remains:** `hide(carrier, secret, "shared password")`; `reveal(stego, "shared password")`.
- **Optional old placement for experiments:** `hide(carrier, secret, password, placement="block")`, preserving older Testing demonstrations.
- **No original carrier required** for decoding.
- **Limitations:** A Unicode scanner can detect symbols; some transport systems strip them. Spreading symbols improves distribution, not cryptographic secrecy or guaranteed undetectability. Short carriers can still have conspicuous groups. Longer cover paragraphs are preferable.

## Installation in your extracted automatic-key website

1. Back up the project and close Flask using Ctrl+C in its terminal.
2. Copy the included `Member 2`, `Member 4`, and `Member 5` files **into their corresponding folders** in the extracted project, preserving folder paths. If Windows asks, replace those files.
3. Keep `Member 3/app.py` as it is, since it already passes the random secret through `hide()`.
4. Re-run `py app.py` inside `Member 3`.
5. Test Hide -> Text -> Manual password, then automatic receiver inbox, then Reveal. Old messages should still decode.

Only local text encode/decode compatibility tests have been run here (including English, Arabic, encrypted and wrong passwords). Flask was not available in this container, so **run the whole website and its Member 4/5 test suites locally before you push changes to GitHub.**
