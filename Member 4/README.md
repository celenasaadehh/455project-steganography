# Member 4: Educational & Convenience Features

Adds two tabs to Stego Studio (Member 3's website):

- **Welcome**: the first time an account signs in, it opens on Learn with a welcome banner ("Start with part 1" or "Skip for now, go to Hide"). It is recommended, never forced, and shown only once per account (table `member4_welcome`, deleted with the account).
- **Learn**: explains how *our* app hides messages, in **10 short parts** shown one at a time, with part buttons, Back/Next buttons and a progress bar. The Back/Next buttons use the same names as the part buttons, and the browser remembers the last part and which parts were visited. Every part starts with an "In short" summary.
  1. **The basics**: a "See it in 5 seconds" demo (colour values changing by 1 while the colours look the same, and a sentence whose hidden characters can be shown), what steganography is, how it differs from encryption, what happens when you press Hide, key words.
  2. **Pictures**: Member 1's method (last bit, busy areas, matrix embedding, random order, header), a hands-on matrix-embedding puzzle (make a group of 7 values hide 3 bits with at most one change), capacity, and which format to choose (JPEG · WhatsApp-safe, PNG, BMP) with its trade-off.
  3. **Text**: Member 2's invisible characters (including Arabic sentences), spread after the spaces, and why this method was chosen. Interactive: type a word and see it become invisible characters.
  4. **Password lock**: scrypt + AES-256-GCM, sharing the password, automatic recipient protection, and what happens without a lock (CRC and the birthday attack). Interactive: lock a real secret, try wrong and right passwords, and change one hidden character to see even the right password refused.
  5. **Extra options**: self-destruct, split into two XOR halves (live demo), more pictures, QR codes.
  6. **Step by step**: a walkthrough that runs the team's real `embed()` / `hide()` code and shows what happened inside (bits, header, busy-area map, the real groups of 7 values before/after, changed pixels, PSNR, reveal). One-click examples (short, password, Arabic, long, no spaces), a **Play** button with three speeds, and "Predict first" questions built from the run's real numbers (for example, which value of a real group must change).
  7. **Labs**: the detection lab and the robustness lab below.
  8. **Compare & limits**: a "Which format should I use?" picker, comparison with other methods and existing apps, honest limits, and a summary.
  9. **Quiz**: 5 questions picked at random from a bank of 22, with the answers shuffled, so every try is different. Instant feedback and a link back to the part that explains each answer.
  10. **Ask a question**: a question assistant that answers in short from about 90 prepared answers about the whole project (no AI service and no internet needed). It understands different wordings, synonyms and small typos, suggests related questions after each answer, says so when a question is off-topic, and links to the part that explains more.
- **Detection lab** ("Can it be detected?", in the Learn tab): hides the same random message with plain LSB and with our app, runs the **chi-square attack** (Westfeld & Pfitzmann) on both and on the clean picture, and shows a chart, a verdict (none / weak / strong signal) and a map of where each method changed the picture.
- **Robustness lab** ("What breaks the message?", in the Learn tab): hides a message with the team's real code, applies everyday changes (re-saving, rotating, brightness, cropping, resizing, JPEG; for text: added text, Unicode normalisation, emoji, stripping invisible characters, retyping) and tries to reveal it after each.
- **History**: every Hide and Reveal is recorded automatically, with filters, delete, clear and CSV export. Each entry shows whether a hide was split into 2 pictures, spread over N pictures or set to self-destruct, and the names of all the pictures used. "Locked" is read from the message itself, so an unlocked message revealed with a password typed in is not marked as locked. The secret message is **never stored**, only its length.

The saved-image library is Member 3's **Gallery** tab (10 built-in pictures plus the user's own). The Learn walkthrough uses the same gallery.

## Files

| File | Purpose |
|---|---|
| `member4.py` | Flask blueprint: Learn API, History API, records Hide/Reveal automatically |
| `learn_trace.py` | Runs Member 1's and Member 2's real functions and collects every step for the walkthrough |
| `labs.py` | Detection lab (chi-square attack) and robustness lab |
| `templates/member4/learn.html` | Learn tab content (shown inside the Tutorial/Learn view) |
| `templates/member4/history.html` | History tab |
| `static/member4.css`, `static/member4.js` | Styling (uses Member 3's colours, accent and dark mode) and page behaviour: parts, quiz, labs, History |
| `static/member4-ask.js` | The question assistant: prepared answers and the matching (loaded the first time part 10 opens) |
| `tests/test_member4.py` | 17 automated tests |
| `tests/ask_questions.js`, `tests/test_ask.py` | Checks that 159 differently worded questions get the right answer and 7 off-topic ones are refused (needs Node.js; skipped without it) |
| `docs/research-similar-apps.md` | Research on similar existing applications |

## How it is connected to Member 3's app
With Member 3's agreement, a few lines were added to their files so the two tabs appear in the website. Nothing of theirs was removed except the short "How it works" box, which the Learn section replaces.

- `Member 3/app.py`: adds `Member 4` to the import path, `import member4`, and `member4.init_app(app)` (3 lines).
- `Member 3/templates/index.html`: loads `member4.css` and `member4.js`, renames the Tutorial menu item to **Learn**, adds a **History** menu item and view, and shows the Learn content under the 4 "how to use" steps.
- `Member 3/static/app.js`: adds `history: 'History'` and the "Learn" title to `TITLES` (1 line).

Nothing in Member 1's folder was changed.

## API

| Method and path | Purpose |
|---|---|
| `POST /api/learn/image` | `message`, `gallery` id or `image` upload, optional `password` → full trace |
| `POST /api/learn/text` | `cover`, `message`, optional `password` → full trace |
| `POST /api/learn/check-text` | `text`, optional `password` → is a message hidden in it? |
| `POST /api/learn/detect` | `gallery` id or `image`, `size` (small / medium / large) → detection lab results |
| `POST /api/learn/robust-image` | `gallery` id or `image`, `message`, optional `password` → robustness of a picture |
| `POST /api/learn/robust-text` | `cover`, `message` → robustness of a text |
| `GET /api/learn/welcome` · `POST /api/learn/welcome` | Has this account seen the welcome? / mark it as seen |
| `GET /api/history` · `DELETE /api/history/<id>` · `DELETE /api/history` · `GET /api/history.csv` | History |

All routes require sign-in. History is stored in the same SQLite file (`Member 3/data/stego.db`, table `member4_history`) and is deleted when the user deletes their account.

## Run and test
Start the app as described in Member 3's README, then open **Learn** or **History** in the left menu.

```sh
python -m unittest discover -s "Member 4/tests" -v     # from the repository root
node "Member 4/tests/ask_questions.js"                  # only the question assistant
```

To add an answer to the assistant, add an entry to `KB` in `static/member4-ask.js` (the comment at the top explains each field) and a question for it in `tests/ask_questions.js`.

`learn_trace.py` reads a few internal helpers of Member 1's `image_stego.py` (`_prepare`, `_Spatial`, `_HSEED`, `_HEADER`, `_keys`) to show which pixels were used. If those names change, update `_image_internals()`; the tests will catch it.

## Detection lab results on the gallery
150 tests: 10 gallery pictures, 5 runs each, at 3 message sizes (2, 12 and 40 KB).

| Message size | Plain LSB | Our app |
|---|---|---|
| Small, 2 KB | Caught 50 / 50 | 47 clean, 3 weak signals (all on one picture) |
| Medium, 12 KB | Caught 50 / 50 | 40 clean, 10 weak signals |
| Large, 40 KB | Caught 50 / 50, all strong | 30 clean, 15 weak, 5 strong |

For the same message, our app changes about **41% fewer** colour values than plain LSB. The more is hidden, the easier any method is to detect: ours is much harder to catch, but not undetectable.

Smooth areas (like a sky) can make the chi-square attack raise a false alarm even on a clean picture, so the lab always compares against the clean picture. RS analysis and the "last-bit layer" visual attack were tried too, but they are unreliable on these computer-generated pictures, so they are not shown.
