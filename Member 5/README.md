# Testing, Evaluation and Birthday Attack (Member 5)

This folder tests the team's steganography algorithms and the website, measures how well the algorithms work, tests whether hidden messages can be detected and how to make them harder to detect, and contains the birthday attack experiment.

Two algorithms are covered, both used by the website (Member 3):

- `Member 1/image_stego.py`: the image carrier (PNG, BMP, JPEG).
- `Member 2/text_stega.py`: the text carrier. Its current default distributes hidden characters across word spaces (older messages used one block after the first space): 2 bits per invisible character for English text, 1 bit per character when the cover has Arabic letters, with an optional password.

The website tests also cover Member 4's History and Learn tabs.

This folder also adds a **Testing** tab to the website, so the tests and experiments can be shown live during the demo (see "The Testing tab" below).

Nothing here copies the code under test. Every script imports it directly from its folder, so the tests always run against the latest version in the repository.

## What is in this folder

| File | Purpose |
|---|---|
| `tests/test_image_algorithm.py` | 58 automated tests of the image carrier: round trips, passwords, capacity limits, distortion, bad input, tampering, JPEG, black-and-white covers staying grey |
| `tests/test_text_algorithm.py` | 40 automated tests of the text carrier through the names the website calls (`hide`, `reveal`): round trips, invisibility, limits, passwords, tampering, emoji and Persian covers, and the fixed issue 1 |
| `tests/test_text_steganography_folder.py` | 29 automated tests of the text carrier through its own names (`encode_text`, `decode_text`): round trips, hidden characters spread over the spaces, Arabic mode, bad input, tampering |
| `tests/test_integration.py` | 30 tests of the algorithms together and through the website: register, hide and download, upload and reveal, privacy, password rules (including the lock switched off) and wrong-password limits, split and spread pictures, QR code, History and Learn tabs, one known issue |
| `tests/test_extras.py` | 18 tests of the website's extras (`Member 3/extras.py`): the two XOR halves of a split message, the numbered pieces of a spread message, old self-destruct labels being stripped, the QR code |
| `tests/test_detect.py` | 45 tests of the detectors behind "Can it be detected?": WS, chi-square and ALE on known answers, the picture checks (our header, also in black-and-white files, locked JPEGs and damaged messages, the gallery originals, grey pictures, plain LSB caught, clean photos not flagged, pictures too large or too small), the attacker tools (blind heatmap, size estimate, comparison with an original, the wipe, which the JPEG mode survives), the text checks (our format, invisible characters, spaces at line ends, look-alike letters, unusual spaces, tag characters; emoji, flags, Arabic, Indic and CJK writing and French spacing not flagged) and a broken PNG, which gets a clear message |
| `tests/test_birthday_attack.py` | 8 tests of the mathematics and the collision search used by the experiment |
| `tests/test_steganalysis.py` | 11 tests of the detection experiment: the detectors on photos with a known answer, the AUC and 5% metrics, the hiding methods, the black-and-white and known-gallery-cover checks, the text scanner |
| `tests/test_hardening.py` | 10 tests of the hardening experiment: the ±1 version changes the same values by the same amount, reads back with Member 1's unchanged reader (with and without a password), is never refused, beats RS, SPA and WS, the flips baseline only flips, Member 1's code is left as it was, and the switch only affects the thread that made it |
| `tests/test_ml_steganalysis.py` | 40 tests of the machine-learning experiment: SPAM features and the FLD ensemble on known answers, no photo ever on both sides of a test, the metrics and their chance levels, the final detector |
| `tests/test_pooled_steganalysis.py` | 37 tests of the pooled and size experiments: changes per hidden bit, pools never reusing a tile or mixing photos, the tables built from known answers |
| `tests/test_jpeg_steganalysis.py` | 22 tests of the JPEG attack: covers identical to what the team's code hides in, only the 4 used coefficients change, the calibration detectors on known answers |
| `tests/test_srm_steganalysis.py` | 22 tests of the rich-model benchmark: the residual kernels, quantisation and symmetries, the feature count, identical folds and stego pictures for every detector, thresholds set on training photos only |
| `tests/test_text_benchmark.py` | 32 tests of the text benchmark: each text hiding method round-trips, the corpus and its categories, the rates and the known blind spots |
| `tests/test_fusion_steganalysis.py` | 5 tests of the fusion experiment: the classifier learns the right weights, photos never end up on both sides, every picture gets 7 finite scores, messages are capped at what fits |
| `tests/test_testing_tab.py` | 27 tests of the Testing tab: the test list matches what unittest runs, every test file is a level with its bullets and diagram, the levels run in their order, a live run reports every test, a failing set-up or an unloadable file is still reported, only real tests' code can be shown, the demos never return a wrong message, the numbers (including the Fix it part's) come from the result tables, sign-in is required, and the game: a round hides, inspects and lets Bob read, a JPEG letter is held, Wendy with the team's code holds every letter, a full letter fills the photo, safe ±1 wins where flips lose, Wendy forges the letter the player wrote, Wendy suspects any JPEG letter and no clean JPEG photo, a round carries the map of changed pixels and the gauge limits, the damage round shows every damaged copy, bad choices are refused |
| `evaluate_images.py` | Measures image capacity, distortion (MSE, PSNR, SSIM), robustness and speed |
| `evaluate_text.py` | Measures text overhead (English and Arabic, with and without a password), robustness and whether the visible text is unchanged |
| `steganalysis.py` | The detection experiment: four classic detectors against the team's method and plain LSB on many pictures, format-aware (header) detection, WS calibration, the verdicts of the Testing tab's detection panel, plus text detection |
| `hardening.py` | The hardening experiment: the team's method with ±1 changes instead of flips, against the four classic detectors and three made for ±1 |
| `fusion_steganalysis.py` | The fusion experiment: all seven detectors (four classic, three made for ±1) combined by a learned classifier, against the best single one |
| `ml_steganalysis.py` | The machine-learning experiment: SPAM features and an FLD ensemble, tested on photos it never saw |
| `pooled_steganalysis.py` | How big is the message (quantitative steganalysis), and how many pictures from one sender give it away (pooled steganalysis) |
| `jpeg_steganalysis.py` | The attack on the team's JPEG mode (calibration) |
| `srm_steganalysis.py` | A reduced spatial rich model (4,290 residual features) and one fair benchmark of every picture detector on unseen photos |
| `text_benchmark.py` | The text-detection benchmark: 517 clean texts in many languages and 516 stego texts made by 8 methods |
| `detect.py` | The detectors themselves, shared by the experiments and the Testing tab's "Can it be detected?" panel, which runs them on one picture or text; also the attacker tools (size estimate, comparison with an original, the censor's wipe) |
| `birthday_attack.py` | The birthday attack experiment |
| `member5.py`, `live_runner.py`, `templates/member5/`, `static/` | The Testing tab of the website: the server part, the live test runner, the page, its script and style |
| `game.py`, `templates/member5/game.html`, `static/member5-game.js`, `static/member5-game.css` | The Testing tab's game view (Alice, Bob and Wendy): one round of the game on the server, and its page, script and style |
| `common.py`, `charts.py` | Shared helpers: test pictures, result tables, chart style |
| `results/` | Tables (CSV, open in Excel) and charts (PNG) produced by the scripts, ready for the report |

## How to run

Python 3.10 or newer is needed. From this folder:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows use `py -m venv .venv` and `.venv\Scripts\activate` for the first two lines. On a Mac, do not use the Python that comes with macOS (3.9): it cannot run scrypt, which every password feature needs.

Then, still in this folder:

```sh
python -m unittest discover -s tests -v
python evaluate_images.py
python evaluate_text.py
python steganalysis.py
python hardening.py
python fusion_steganalysis.py
python ml_steganalysis.py
python pooled_steganalysis.py
python jpeg_steganalysis.py
python srm_steganalysis.py
python text_benchmark.py
python birthday_attack.py
```

The tests can also be run from the repository root, like the other members' tests:

```sh
python -m unittest discover -s "Member 5/tests" -v
```

On a laptop that is not busy with other work, the tests take about 35 seconds, `evaluate_text.py` about 8 seconds, `evaluate_images.py` about 20 seconds, `birthday_attack.py` about 20 seconds, `hardening.py` and `fusion_steganalysis.py` about 35 seconds each, `ml_steganalysis.py` about a minute and a half, `text_benchmark.py` about 5 seconds, and `steganalysis.py`, `pooled_steganalysis.py`, `jpeg_steganalysis.py` and `srm_steganalysis.py` about two to five minutes each. The experiments use fixed random seeds, so most results repeat exactly from run to run. Two things can move slightly: every embedding with the team's method uses a fresh random salt, so its distortion and detection figures change a little, and timings depend on the computer.

JPEG output needs no extra program (Member 1's JPEG mode is pure Python), so the JPEG tests always run and the JPEG rows are always in the tables.

## The Testing tab (for the demo)

The website has a **Testing** tab (between History and Settings) that shows this folder's work live. It is plugged in the same way as Member 4's tabs: `member5.py` is a Flask blueprint, and Member 3's `app.py` adds three lines (`sys.path.append(...)`, `import member5`, `member5.init_app(app)`), while `index.html` adds the menu button and `{% include "member5/testing.html" %}`. Start the website with the Python from this folder, so every test can run: the detection experiment needs scikit-image (and uses SciPy when it is installed), which are not in Member 3's requirements (with only those, `test_steganalysis.py` is reported as skipped, as are the checks that need its sample photos or every test file to load, and the rest run):

```sh
cd "../Member 3"
"../Member 5/.venv/bin/python" app.py
```

The tab is laid out like the Learn tab: a header with a "parts visited" bar, numbered part buttons, one part at a time with a part number, a title and an "In short" line, and Back/Next buttons at the bottom. Details stay folded until clicked. The seven parts follow the work: tester, then hacker, then defender.

1. **Overview.** The three steps (does it work, can it be broken, can it be fixed), each with links to its parts, and the key numbers.
2. **Run the tests.** The tests as a game: each test file is a level (16 levels), in three worlds that follow the same three steps: Pictures, Text, English & Arabic, Extras, Website and This tab; then Birthday attack, Detectors, Detection experiment, Machine learning, Rich model, Fusion, Many pictures, JPEG attack and Text benchmark; then Hardening. A scoreboard counts the tests passed, the levels cleared and the time. Play runs every level, or only the level picked on the level map. The level being played lights up, and a card shows what it proves in three bullets and a small diagram of what its tests do; each level stays on screen for at least 1.5 seconds so it can be read. A feed shows the latest results, and a level turns green with a star when all its tests pass, or red when one fails. The levels and their bullets are listed in `LEVELS` in `member5.py`, and the tests run in that order (`STEGO_TEST_ORDER`, read by `live_runner.py`). Under the game, every test is listed level by level in plain words with its time, and clicking one shows its real code; a level with a failed test opens by itself. The tests run in a separate Python process (`live_runner.py`, which prints one JSON line per result), so they never touch the running website or its database; the website tests use their own temporary database as always. The whole suite takes about 35 seconds. If a class's set-up fails or a test file cannot be loaded, each test it holds is shown with that error, and a run that takes longer than 5 minutes is stopped.
3. **Damage test.** Hides a message (your own words, with or without a password) in the Beach walk gallery picture or in a sentence, checks an untouched copy, then damages it in seven ways (re-saved, one hidden change undone, brighter, cropped, rotated, resized, JPEG for pictures; reply added, word changed, spaces cleaned, one hidden character of the message deleted or swapped, cut, invisible characters stripped for text). Each step shows "Same message" or "Rejected with an error", and the last step checks that no damaged copy gave a different message.
4. **Birthday attack.** The same attack as `birthday_attack.py` Part 3, live: it finds two messages with the same CRC-32 in about a tenth of a second (a table of 131,072 versions of the harmless message, then versions of the harmful one until one matches: 32,768 tries on average), swaps them inside a stego sentence and a stego picture without a password (both accepted, no error), then shows that one changed encrypted character is rejected when a password is used.
5. **Detect it.** Runs the detectors of `detect.py` on one picture or text you give it (see "Can it be detected?" below), and optionally compares a picture with its original. The verdict comes first, then one line per check with its result; clicking a line shows its explanation, and for pictures the last-bit picture, the blind heatmap, the chi-square curve or the map of changed values. A "Wipe it, like a censor" button then destroys any last-bit message and shows that the team's reader finds nothing.
6. **Fix it.** The safe ±1 fix (see "Hardening" below): why flips are detected, the fix in three steps, and the before-and-after detection of RS, SPA and WS with the number of photos whose message could not be read back, all read from `results/hardening_*.csv`.
7. **Results.** Every headline number, read from the tables in `results/` (so they always match the latest run of the experiments), and one chart at a time, chosen from a bar.

Every part needs a signed-in user, like the rest of the website.

**The game view.** A bar at the top of the tab switches between this classic view and a game with the same features, told as the prisoners' problem (Simmons, 1983), the standard model of steganography: Alice and Bob are in prison, and Wendy the warden reads every letter; if she even suspects a hidden message, she wins. The player is Alice and writes the letter.

- **Screens.** A title screen (Play, Settings, How to play), a map of six missions with the badges earned, and one mission at a time. Settings: speed, play by itself or press Next, Wendy normal or hard (hard: she has the team's code and reads the public header), animations on or calm.
- **One stage, one step at a time.** Every mission plays on the same animated stage: the three characters, the letter moving between them, the photo with the map of the pixels that really changed, Wendy's detectors as gauges with the marks where a reading starts to count, her stamp (Passed, Suspicious, Held), and Bob opening the letter. Under the stage one card explains the step; Back, Pause, Next, "Skip to the result" and the arrow keys move through the steps. The server answers a round in one piece (about 0.2 s), and the page replays that real answer step by step and says so under the controls.
- **The missions.** (1) Check the mail: the same tests as "Run the tests", as 16 checks on the letter's route. (2) Past the warden (a passive warden): write the letter, choose one of four scikit-image photos (not the public gallery pictures, which Wendy could compare with their originals), how to hide it (PNG with flips, PNG with safe ±1, or the JPEG mode), how full, and a password; then Alice's letter, the changed pixels, each of Wendy's checks from `detect.py` (for JPEG, the calibrated blockiness attack of `jpeg_steganalysis.py`), her decision, and Bob reading it. A picture or a text of your own can be inspected too. (3) Wendy's scissors (an active warden): the damage test with a picture of every damaged copy, and the wipe. (4) The forged letter (a malicious warden): the birthday attack on the letter the player wrote (Wendy's fake is cut or padded to the same number of bytes, as the swap needs). (5) Alice's trick: safe ±1 on a number line, the before-and-after bars, and a rematch with the same photo and letter, whose result card compares the two rounds. (6) Final score: who wins in each situation, from the measured results, then every number and chart.
- **Score and badges.** A point or a badge is given only when it really happens in a round. One round is `game.send_letter()`. Wendy holds a letter when she is sure (the header, the JPEG attack above a score of 1, two strong signs, or three signs together) and calls it suspicious with two signs, or with a JPEG score above 0.6 (twice the highest clean version of the four photos; a one-letter note in the Coffee photo scores about 1.0); as in the prisoners' problem, suspicion is enough for her to win the round, so Alice and Bob score only when the letter passes and Bob reads it. Clean photos and safe ±1 letters give at most one weak sign. Measured on the four photos with a full letter: flips are held or suspected in almost every round, safe ±1 always passes. The game's hiding switch (`hardening.py`) only affects the thread that made it, so a real Hide at the same moment keeps Member 1's own step.

## Website extras: split, spread, QR

The website (Member 3's `extras.py` and `app.py`) adds three options to Hide (a self-destruct option used to be a fourth; it was removed because a date label inside the message gave no real protection). Each is tested twice: on its own in `tests/test_extras.py`, and through the real Hide and Reveal pages in `tests/test_integration.py`.

| Option | How it works | What the tests check |
|---|---|---|
| **Split into two pictures** | 2-of-2 XOR secret sharing: half 1 holds a random pad R as long as the message, half 2 holds message XOR R. When the lock is on, both halves are also encrypted with the password. | The two pictures differ and reveal in either order; one half alone gets `need_part`; halves of two different messages, the same half twice or three halves are refused; each half alone is uniformly random (a chi-square test on 65,536 bytes of a message of all "A"s), and any other message of the same length would fit the same half |
| **Spread over several pictures** | A message too long for one picture is cut into numbered pieces, one per picture (17 bytes of each picture go to the label). Reveal needs all of them. | A 600-byte message over three 64 x 64 pictures reveals in all 6 orders; a missing piece gives "Add picture 2 of 3"; a short message with extra pictures still gives one normal picture; a message too long even for all the pictures is refused; an ordinary picture among them gives "Picture 2 has no hidden message" |
| **QR code** of a stego text | Made with the `segno` package (in `requirements.txt`). | A stego text becomes a PNG; text too long for a QR code gives a clear error; signing in is needed |

A security note:

- **Split halves are only as strong as the random pad.** The pad comes from the operating system's secure random generator (`os.urandom`) and is as long as the message, so each half alone is a one-time pad and says nothing about the message except its length. That is fine here; it would stop being true only if the pad were reused or predictable.

## Test results

| Test file | Tests | Result |
|---|---:|---|
| `test_image_algorithm.py` | 58 | 58 pass, including the 7 JPEG tests |
| `test_text_algorithm.py` | 40 | 40 pass |
| `test_text_steganography_folder.py` | 29 | 29 pass |
| `test_integration.py` | 30 | 29 pass; 1 expected failure (issue 8) |
| `test_birthday_attack.py` | 8 | 8 pass |
| `test_steganalysis.py` | 11 | 11 pass |
| `test_testing_tab.py` | 27 | 27 pass |
| `test_extras.py` | 18 | 18 pass |
| `test_detect.py` | 45 | 45 pass |
| `test_hardening.py` | 10 | 10 pass |
| `test_fusion_steganalysis.py` | 5 | 5 pass |
| `test_ml_steganalysis.py` | 40 | 40 pass |
| `test_pooled_steganalysis.py` | 37 | 37 pass |
| `test_jpeg_steganalysis.py` | 22 | 22 pass |
| `test_srm_steganalysis.py` | 22 | 22 pass |
| `test_text_benchmark.py` | 32 | 32 pass |
| **Total** | **434** | **433 pass, 1 expected failure (issue 8)** |

An "expected failure" (marked with `@unittest.expectedFailure`) is a test that describes how the code should behave but does not yet; the run still ends with `OK (expected failures=1)`. Issues 1 and 2 were covered this way: issue 1's test now passes normally, and issue 2's test was removed when the website stopped sending messages. Issues 3 to 7 were fixed or resolved and are checked by normal tests (issue 7, about documents, by reading them). Issue 8 is open.

The other members' own tests were also run on the same code: Member 1's 31 tests (including JPEG and HEIC) and Member 4's 18 tests all pass, and so do Member 3's 92 tests, except 3 that are skipped unless `aiosmtpd` is installed (checked on 2 December, with the team's latest changes). Member 1's tests need the `Member 1` folder on Python's path, for example `PYTHONPATH="Member 1" python -m unittest discover -s "Member 1/support/tests"` from the repository root.

The most important property checked for every carrier is this: after an accidental change to the stego picture or text (any single changed character or colour value, random bit flips, cropping, recompression), the algorithm returns either the original message or an error, and never a wrong message. This held in every test, for both algorithms. A deliberate change is different: without a password it can produce a different message (see the birthday attack experiment, Part 3).

## Image carrier: capacity

Measured with `capacity()`, without a password unless stated.

| Image size | PNG or BMP | PNG with password | Bits per pixel (PNG) | JPEG |
|---|---:|---:|---:|---:|
| 256 x 256 | 5,219 bytes | 5,207 bytes | 0.637 | 59 bytes |
| 512 x 512 | 21,017 bytes | 21,005 bytes | 0.641 | 443 bytes |
| 960 x 720 (website gallery) | 55,495 bytes | 55,483 bytes | 0.642 | 1,281 bytes |
| 1920 x 1080 | 166,581 bytes | 166,569 bytes | 0.643 | 3,981 bytes |
| 4032 x 3024 (12 MP phone photo) | 979,728 bytes | 979,716 bytes | 0.643 | 23,745 bytes |

- Capacity grows in proportion to the number of pixels, at about 0.64 bits per pixel.
- This is about 21.4% of what plain LSB replacement could hold (3 bits per pixel). The method gives up capacity on purpose: it uses only the more textured half of the picture and changes at most one value in every group of seven.
- For opaque pictures whose sides are multiples of 8, like every size above, capacity depends only on the size, not on what the picture shows: all ten gallery pictures hold exactly 55,495 bytes, and three very different colour test pictures of 256 x 192 (gradient, noise, one solid colour) all hold 3,902 bytes. The black-and-white checkerboard holds 1,269 bytes, because it is kept grey (one value per pixel; see "Black-and-white photos" below). For other sizes the cut-off 8 x 8 tiles at the edges make it depend slightly on the content (2,153 to 2,219 bytes at 201 x 131 for the four generated pictures). Fully transparent pixels are never used, so a picture with transparent areas holds less.
- A password costs 12 bytes of capacity.
- The smallest pictures that can hold anything are 22 or 23 pixels square without a password (1 or 2 bytes) and 25 x 25 with one (5 to 23 bytes on the four generated pictures). Smaller pictures are refused with a clear error.
- JPEG holds about 2.1 to 2.4% of what PNG holds in pictures of 512 x 512 and larger, and less in small ones (1.1% at 256 x 256), because its header always takes the same 2,064 coefficients (43 bytes, error-corrected and stored three times). It uses only 4 coefficients per 8 x 8 block and stores every bit several times with error correction so it can survive recompression.

Chart: `results/image_capacity_by_size.png`. Tables: `results/image_capacity.csv`, `results/image_capacity_by_cover.csv`.

## Image carrier: distortion

Measured on 14 cover pictures (the 10 gallery pictures and 4 generated ones), with random messages from 1% to 100% of each picture's capacity. "Sequential LSB" is the classic textbook method, implemented in `evaluate_images.py` only as a comparison, hiding the same number of bits.

| Message size | Team's method PSNR | Sequential LSB PSNR | Values changed (team) | Values changed (LSB) |
|---|---:|---:|---:|---:|
| 1% of capacity | 78.83 dB | 76.76 dB | 0.09% | 0.14% |
| 10% | 70.01 dB | 67.98 dB | 0.65% | 1.06% |
| 50% | 63.17 dB | 61.16 dB | 3.14% | 5.13% |
| 100% | 60.18 dB | 58.17 dB | 6.24% | 10.20% |

- Even a completely full picture stays above 60 dB PSNR (lowest 60.16 dB), with mean SSIM 0.9998 (lowest 0.9985, the checkerboard). A change above about 40 dB is not visible to the eye.
- No colour value ever changes by more than 1 level out of 255 in PNG or BMP output.
- The team's method is about 2.0 to 2.1 dB better than sequential LSB at every message size, because it hides about 3.3 bits for every value it changes and sequential LSB hides 2.0.
- At full capacity distortion is almost the same on every cover (all 14 are within 0.1 dB of each other), because it depends on how many values change and not on the content. At small message sizes the four 256 x 192 covers read up to 5 dB lower (74.5 to 77.6 dB, against 79.8 dB for the gallery pictures at 1%), because the fixed 43-byte header is a larger share of their small message.
- These numbers measure how much the picture changes, not how easy the hidden data is to detect. That is measured separately in the detection experiment below.

**JPEG output** works differently: it changes DCT coefficients, and one changed coefficient shifts all 64 pixels of its block. It distorts much more, and it is measured against the same picture saved as a JPEG at quality 95.

| Message size | JPEG PSNR, all 14 covers (lowest) | JPEG PSNR, gallery pictures | SSIM, gallery pictures |
|---|---:|---:|---:|
| 10% of capacity | 36.9 dB (29.8 dB) | 38.9 dB | 0.956 |
| 50% | 33.1 dB (29.3 dB) | 33.9 dB | 0.861 |
| 100% | 31.0 dB (28.5 dB) | 31.2 dB | 0.768 |

- On the four small 256 x 192 covers the fixed JPEG header alone uses two thirds of the 3,072 coefficients the method can use (4 per 8 x 8 block), so even a small message distorts them almost as much as a full one. That is why the all-cover mean and lowest values at 10% are low; the gallery pictures show the normal case.
- Below about 40 dB a change can be visible, so a full JPEG may show faint block patterns; Member 1's technical guide also warns that JPEG changes can be visible. Pixel values change by up to 60, also on the gallery pictures.
- The black-and-white checkerboard has the lowest SSIM (0.32 when full) and PSNR (28.5 dB), and the solid-colour cover the next lowest SSIM (0.57), because neither has texture inside its 8 x 8 blocks to hide the change.
- JPEG trades picture quality and capacity for surviving recompression (next section). PNG is the better choice whenever the file can be sent unchanged.

Chart (PNG output only): `results/image_quality_vs_payload.png`. Tables: `results/image_distortion.csv` (every cover; the gallery-only JPEG figures above are the mean of its ten gallery rows) and `results/image_distortion_summary.csv` (averages over all 14 covers).

## Image carrier: robustness and speed

Measured on a 512 x 384 test picture.

| Edit of the stego picture | Result |
|---|---|
| PNG saved again as PNG, converted to BMP, alpha channel added | Message recovered |
| PNG saved as JPEG, cropped by one column, resized, rotated, mirrored, brightness +1, greyscale | Rejected with an error |
| JPEG saved again as JPEG at quality 95, 85, 75, 60, 40 or 20, or converted to PNG | Message recovered |
| JPEG resized to 75% | Rejected with an error |

- A PNG survives every lossless copy, and every whole-picture edit tested destroys it. Accidental damage never produces a wrong message. Apps that recompress pictures (most messaging apps) will destroy it, so a PNG has to be sent as a file.
- A JPEG survives being saved again as a JPEG down to quality 20 on all 14 covers. It does not survive resizing. Converting it to PNG keeps the message, because the reader now tries both methods whatever the file type. Most messaging apps also resize pictures, so a JPEG is safest sent as a file too.

Hiding a 100-byte message in a 960 x 720 picture took about 105 ms without a password and 154 ms with one (median of 11 runs). Extracting took about 36 ms and 85 ms. The password adds about 50 ms, almost all of it the scrypt key derivation (about 40 to 50 ms, depending on how busy the computer is), which is slow on purpose. These times depend on the computer: an earlier run on the same laptop was about a quarter faster.

Tables: `results/image_robustness.csv`, `results/image_jpeg_resave_by_cover.csv`, `results/image_timing.csv`.

## Text carrier (`text_stega.py`): capacity and overhead

- Capacity is fixed at 65,535 bytes of secret, whatever the cover text is. A one-word cover can carry it.
- English text, and any other cover without an Arabic letter (French, Japanese, emoji...): every secret byte becomes 4 invisible characters. The fixed overhead is 32 invisible characters without a password and 184 with one (8 and 46 bytes).
- Arabic text (any cover with an Arabic letter, including Persian): only 2 invisible characters are used, 1 bit each, so every secret byte becomes 8 characters. The overhead doubles too: 64 without a password and 368 with one.
- The visible text does not change, but the stored text grows by 12 bytes for every secret byte in English (24 in Arabic), because each invisible character takes 3 bytes in UTF-8.

Measured with the English cover "Hello there, see you at lunch tomorrow." (39 characters, 39 bytes) and an Arabic sentence of 27 characters (50 bytes in UTF-8, because each Arabic letter takes 2 bytes).

| Secret | English: invisible characters | English: size vs the 39-byte cover | Arabic: invisible characters | Arabic: size vs the 50-byte cover |
|---|---:|---:|---:|---:|
| 10 bytes | 72 | 6.5 times larger | 144 | 9.6 times larger |
| 100 bytes | 432 | 34 times larger | 864 | 53 times larger |
| 1,000 bytes | 4,032 | 311 times larger | 8,064 | 485 times larger |
| 10,000 bytes | 40,032 | 3,080 times larger | 80,064 | 4,805 times larger |

So the hidden message cannot be seen, but a long secret in a short sentence is easy to notice from the size of the text. Without a password, hiding or revealing even 10,000 bytes took under 20 ms in English and under 30 ms in Arabic. With a password every operation took about 37 to 67 ms; almost all of the extra time is the scrypt key derivation (about 35 to 50 ms, depending on how busy the computer is), which is slow on purpose, so for short secrets it is almost the whole time.

Chart: `results/text_overhead.png`. Table: `results/text_overhead.csv`.

## Text carrier (`text_stega.py`): robustness and visibility

The same edits were made to a stego text with an English cover and one with an Arabic cover. Both behaved the same.

| Edit of the stego text | Result |
|---|---|
| Text added before or after, upper case, trimming, collapsing spaces, wrapping lines at 40 columns, Unicode normalisation (NFC, NFKC), JSON, UTF-16 | Message recovered |
| A reply that contains an emoji built from joined characters | Message recovered |
| Text cut after the last hidden character | Message recovered (new messages are spread over the spaces up to the last one, so only the last word can be cut) |
| One invisible character deleted, text cut halfway through the hidden characters, another stego text pasted after it | Rejected with an error |
| Sent through a system that keeps only ASCII or only printable characters | Rejected with an error (the message is gone) |

The visible text stayed exactly as typed for every cover tested, with and without a password: an English sentence, one word, French with accents, Japanese, Arabic, a family emoji joined with U+200D and a Persian word written with U+200C. Arabic and Persian covers switch to the Arabic mode automatically. This works because a cover that already has invisible characters of its own gets the older one-block format, in which only a run of 8 or more invisible characters counts as the hidden message, so the single joiners that emoji and Persian words need are left alone; the spread format never uses U+200D. Line breaks between the hidden characters are allowed, which is why wrapped lines still work. A rare cover that used to crash the text code is fixed (issue 1).

Tables: `results/text_robustness.csv`, `results/text_visibility.csv`.

## Detection experiment (steganalysis)

PSNR shows that a stego picture *looks* the same. This experiment asks the question that matters for steganography: can someone *tell* that a picture or a text hides a message, without the password and without the original?

**Detectors.** Four classic attacks from the research literature, implemented in `detect.py`, run on many pictures by `steganalysis.py`, and checked by `tests/test_steganalysis.py` and `tests/test_detect.py` on photos with a known answer:

- **Chi-square attack** (Westfeld and Pfitzmann, 1999). Flipping last bits makes the counts of each value pair (2k, 2k+1) equal. The attack scans the picture from the top-left corner and reports the probability of hidden data.
- **RS analysis** (Fridrich, Goljan and Du, 2001). Estimates the share of colour values carrying a hidden bit from how small groups of pixels react when their last bits are flipped.
- **Sample pair analysis, SPA** (Dumitrescu, Wu and Wang, 2003). Estimates the same share from neighbouring pixel pairs.
- **Weighted stego analysis, WS** (Fridrich and Goljan, 2004, with the predictor of Ker and Böhme, 2008). Predicts every value from its eight neighbours and measures how far the values lean towards their "flipped" partner, giving most weight to smooth areas where the prediction is good. Values of 0 and 255 get no weight, because they cannot be predicted past the end of the range (with them, dark or saturated pictures read as hidden data). On the 51 photo tiles with a known share of last bits overwritten at random positions, its median reading is 0.06, 0.12, 0.23 and 0.53 for true shares of 0.05, 0.1, 0.2 and 0.5 (`results/detect_ws_calibration.csv`).

On clean photos RS and SPA read about 0.02 to 0.03 on average and WS about 0.01, but single textured photos (grass, gravel) read up to about 0.3.

**Set-up.** 51 tiles of 256 x 256 cut from 15 real photos that come with scikit-image (portraits, a cat, coffee, textures, space and microscope images), and separately the 10 website gallery pictures. Each picture was tested clean and with random messages of 0.01 to 0.2 hidden bits per colour value (the team's method holds up to about 0.21; a black-and-white tile counts one value per pixel, because the team's code keeps it grey, and the two LSB methods follow the same rule), using three methods at the same message size: the team's method (Member 1's `embed()`, PNG), sequential LSB (last bits overwritten in reading order from the top-left corner, the same order the chi-square scan reads) and LSB at random positions. Results are given as the share of stego pictures caught when the detector's threshold wrongly flags at most 5% of clean pictures, and as AUC (0.5 means guessing, 1.0 means always caught).

**Results on the real photos.**

| Detector | Method | 0.05 bits per value | 0.1 | 0.2 |
|---|---|---:|---:|---:|
| Chi-square | **Team's method** | 6% (0.50) | 6% (0.52) | 6% (0.51) |
| Chi-square | Sequential LSB | 22% (0.77) | 28% (0.79) | 35% (0.81) |
| Chi-square | Random LSB | 6% (0.51) | 8% (0.54) | 8% (0.54) |
| RS analysis | **Team's method** | 4% (0.69) | 10% (0.79) | 16% (0.88) |
| RS analysis | Sequential LSB | 12% (0.78) | 28% (0.88) | 86% (0.97) |
| RS analysis | Random LSB | 10% (0.81) | 22% (0.91) | 96% (0.98) |
| SPA | **Team's method** | 8% (0.71) | 18% (0.81) | 37% (0.89) |
| SPA | Sequential LSB | 20% (0.79) | 39% (0.91) | 100% (0.99) |
| SPA | Random LSB | 14% (0.81) | 49% (0.94) | 100% (0.99) |
| WS | **Team's method** | 8% (0.72) | 6% (0.84) | 16% (0.91) |
| WS | Sequential LSB | 6% (0.80) | 16% (0.92) | 82% (0.97) |
| WS | Random LSB | 12% (0.83) | 16% (0.91) | 86% (0.98) |

Each cell: share of the 51 stego pictures caught when at most 5% of clean pictures are wrongly flagged (here 2 of the 51 clean tiles), with the AUC in brackets. The team's rows are from one run: each embedding uses a fresh random salt, so a rerun moves them by a few points. The sequential and random LSB rows repeat exactly.

- **Sequential LSB is the easiest to catch at small sizes, but only by the chi-square scan**, which reads the picture in the order it was written and sees exactly where the message stops (`results/detect_chi_square_scan.png`). RS and SPA detect random LSB at least as well as sequential LSB (higher AUC at every size), WS at every size but 0.1 (0.91 against 0.92), and they often catch it more often (at 0.1, SPA 49% against 39%; at 0.2, RS 96% against 86%).
- **The team's method is the hardest of the three hiding methods to detect, but it is not undetectable.** At the largest size, RS, SPA and WS catch plain LSB in 82 to 100% of the photos, but the team's method in 16 to 37%. Two likely reasons, not tested separately: it changes about 41% fewer values for the same message (about 3.4 bits per change against 2), and it changes them only in textured areas, where these detectors are known to be less accurate. The chi-square scan barely sees it, because the changes are scattered.
- Small messages (0.02 bits per colour value or less, about 490 bytes in a 256 x 256 picture) are rarely caught by RS, SPA and WS: 10% of pictures or fewer, for every method. Only the chi-square scan still catches some sequential LSB pictures (12 to 14%).
- These are classic detectors. In the research literature, machine-learning detectors trained on thousands of pictures are much stronger. On these 15 photos the SPAM + FLD ensemble was weaker than WS against the team's flips (AUC 0.60 against 0.86 at 0.2; see "Machine-learning steganalysis" below).

**Black-and-white photos.** A black-and-white photo has identical red, green and blue values. The team's code used to turn a black-and-white upload into a colour picture with PNG or BMP output, so hiding even 10 bytes made the three channels differ in all 26 black-and-white tiles, which anyone can check in one line (issue 5). Member 1's code now keeps such pictures in grey mode (one value per pixel), and after the fix all 26 tiles come back as greyscale files with no colour. The cost is capacity: a grey picture holds about a third as much as a colour one of the same size.

**On the website's gallery pictures** (real camera photos since 4 December: family, animals, nature, food, travel) the clean pictures read close to zero, as on the scikit-image photos (2% hidden for RS and for SPA). Against the team's method RS reaches AUC 0.61 to 0.83 and SPA 0.59 to 0.81, catching at most 20%. WS is the strong one there: it catches every stego picture from 0.05 bits per value up (AUC 1.0), and 60% and 70% at 0.01 and 0.02. The chi-square scan works there against sequential LSB only (AUC 0.91 to 0.98). But the 10 gallery pictures are public: they are in the repository and every user of the website can open them. Comparing a stego picture with the original gallery picture shows every changed value. Even a 10-byte message was found in all 10 gallery pictures (129 to 139 changed values), and a clean copy showed no changes. **For real secrecy, users should hide messages in their own photos, not in a built-in gallery picture.**

**Text.** A three-line scanner that flags a text with 8 or more zero-width characters caught every stego text, English or Arabic, with or without a password (the smallest has 36 hidden characters), and flagged none of the clean texts, including a text with three family emoji (6 zero-width characters) and a Persian sentence (2). Text steganography hides the message from people, not from software.

**The strongest detector is the format itself (format-aware steganalysis).** The team's code is public, so an attacker can simply look for Member 1's 43-byte header: a picture is flagged when its 4-byte tag `ILAB`, its CRC-32 and its fields are valid, which a clean picture does by chance at most about once in 2^64 tries. A valid header is reported even when the message after it is damaged. Measured by `steganalysis.py` (`results/detect_format.csv`):

| Pictures | Flagged | Message length read exactly |
|---|---:|---:|
| Clean: 340 photo tiles of 128 x 128 and 51 of 256 x 256 (overlapping crops of 15 photos), the 10 gallery pictures | 0 of 401 | – |
| Team's method, no password, 10 bytes or nearly full, flips or safe ±1 | 204 of 204 | 204 of 204 |
| Team's method, **with a password**, 10 bytes or nearly full, flips or safe ±1 | 204 of 204 | 204 of 204 |
| Team's JPEG mode, with a password | 10 of 10 | – |
| Texts: 8 made by the website (English and Arabic, with and without a password) against 4 clean texts | 8 of 8, and 0 of 4 | – |

So the header gives away every Hide picture and its exact message length, even when it is locked. The password protects the *content*, not the *fact* that there is a message or its size, and ±1 changes do not help against this check. The fix would be for Member 1: for locked messages, place the header at positions derived from the password and encrypt its length, so that without the password the header looks like any other last bits (the reader, which has the password, still finds it). Only the statistical detectors would then remain.

**What could make the team's method harder to detect.** It flips the last bit (2 becomes 3, 3 becomes 2), which leaves the pair pattern that all four detectors look for. The next section tests the fix from the research: changing values by +1 or −1 at random instead.

Limits: 51 tiles from 15 photos is a small set (research uses about 10,000 pictures), and this experiment uses only the four classic detectors (their fusion, machine learning and pooling over many pictures are tested in their own sections below). 26 of the 51 tiles come from black-and-white photos; since issue 5 was fixed they stay grey, so all three methods hide in one value per pixel there. The team's JPEG mode changes DCT coefficients, which none of these four detectors models; it is attacked in its own section below.

Charts: `results/detect_auc_photos.png`, `results/detect_chi_square_scan.png`, `results/detect_auc_gallery.png`. Tables: `results/detect_photos.csv`, `results/detect_gallery.csv`, `results/detect_chi_square_scan.csv`, `results/detect_ws_calibration.csv`, `results/detect_verdicts.csv`, `results/detect_format.csv`, `results/detect_greyscale_cover.csv`, `results/detect_known_gallery_cover.csv`, `results/detect_text.csv`.

## Hardening: ±1 changes instead of flips

The detection experiment shows that RS, SPA and WS catch some of the team's pictures when the message is nearly as large as the picture allows. All four classic detectors use the same weakness of flipping the last bit: a value only ever moves between 2k and 2k+1 (100 and 101, never 101 and 102), which leaves a pattern in the statistics. The fix from the research is LSB matching: when a last bit has to change, add or subtract 1 at random instead. The last bit ends up the same, so the message, the number of changed values and the PSNR stay the same, but the pattern disappears. `hardening.py` tests this on Member 1's real code without changing Member 1's file: it runs Member 1's own write step, then turns each flip into +1 or −1.

**Simple ±1 breaks the reader.** Member 1's code hides only in the busier half of the picture's 8 x 8 tiles, and measures how busy a tile is from the top 7 bits of every value, so that the reader, which only has the finished picture, picks the same tiles. Of +1 and −1, exactly one keeps the top 7 bits, and it is the flip (100 + 1 = 101 keeps them, 100 − 1 = 99 does not). Simple ±1 therefore changes the busyness of some tiles, the reader picks different tiles, and `embed()`'s own check refuses the picture (it never returned a wrong message).

**Safe ±1** fixes this: before the picture is saved, the tile choice is made again on the changed picture, and in any tile that would drop out, the changes go back to flips. A flip never changes the top 7 bits, so that tile gets back its exact busyness and the reader picks the same tiles as before.

| Message size (bits per colour value) | Refused: flips (today) | Refused: simple ±1 | Refused: safe ±1 | Changes turned back into flips |
|---|---:|---:|---:|---:|
| 0.05 | 0 of 51 | 27 of 51 | 0 of 51 | 0.17% |
| 0.1 | 0 of 51 | 28 of 51 | 0 of 51 | 0.18% |
| 0.2 | 0 of 51 | 30 of 51 | 0 of 51 | 0.20% |

**Detection.** The four classic detectors, plus three made for ±1 so that the test is fair: **HCF-COM** (Harmsen and Pearlman, 2003, calibrated by Ker, 2005), which measures how much the histogram of values is blurred compared with a half-size copy of the picture; **adjacency HCF-COM** (Ker, 2005), the same on pairs of neighbouring values; and **ALE** (Zhang, Cox and Doërr, 2007, with the adjacency version of Cancelli et al., 2008), which measures how much the peaks and dips of the histogram shrink. AUC on the 51 photo tiles (0.5 = guessing, 1.0 = always caught):

| Detector | Method | 0.05 bits per value | 0.1 | 0.2 |
|---|---|---:|---:|---:|
| Chi-square | Flips (today) | 0.51 | 0.50 | 0.52 |
| Chi-square | **Safe ±1** | 0.50 | 0.50 | 0.50 |
| RS analysis | Flips (today) | 0.70 | 0.78 | 0.89 |
| RS analysis | **Safe ±1** | 0.52 | 0.55 | 0.54 |
| SPA | Flips (today) | 0.71 | 0.81 | 0.91 |
| SPA | **Safe ±1** | 0.52 | 0.53 | 0.53 |
| WS | Flips (today) | 0.74 | 0.81 | 0.91 |
| WS | **Safe ±1** | 0.53 | 0.54 | 0.53 |
| HCF-COM | Flips (today) | 0.53 | 0.53 | 0.56 |
| HCF-COM | **Safe ±1** | 0.49 | 0.49 | 0.49 |
| Adjacency HCF-COM | Flips (today) | 0.50 | 0.50 | 0.49 |
| Adjacency HCF-COM | **Safe ±1** | 0.50 | 0.50 | 0.51 |
| ALE | Flips (today) | 0.51 | 0.51 | 0.50 |
| ALE | **Safe ±1** | 0.50 | 0.50 | 0.51 |

- **With safe ±1, every classic detector is close to guessing at every size** (AUC 0.50 to 0.55), where today's flips reach 0.89 to 0.91 at the largest size.
- **The three ±1 detectors catch neither version on these photos** (AUC at most 0.56). They work best on large messages in grey pictures that were never compressed; many of these photos were JPEG-compressed before, which already blurs their histograms.
- Picture quality and capacity do not change: the same values change, by 1, as before.
- ±1 is not undetectable: the machine-learning detector below still sees it, weakly (AUC 0.60 at 0.2 bits per value), and a small leak remains in pure black or white areas (see "Many pictures"). It removes the weakness that the classic detectors use.

**Applied by Member 1 on 1 December.** Member 1 added safe ±1 to `_Spatial.write` and `_Spatial.render` of `image_stego.py` (the version in her code re-checks the tiles in a loop; a one-pass version with the same result, faster on pictures with many equal tiles, was sent to her afterwards): in the write step, add or subtract 1 at random instead of flipping (0 can only go up, 255 only down); before saving, compute the tile choice again on the changed picture and turn the changes in any tile that dropped out back into flips. The reader and the file format do not change, so pictures made before and after the change open the same way. JPEG output is not affected.

Limits: the same 51 tiles as the detection experiment and one run (each embedding uses a fresh random salt, so the flips rows move by a few points from run to run). The three ±1 detectors are simple versions of the published ones.

Chart: `results/hardening_detection.png`. Tables: `results/hardening_works.csv`, `results/hardening_detection.csv`.

## Fusion: all seven detectors together

An attacker does not have to pick one detector. `fusion_steganalysis.py` gives the seven scores of every picture (the four classic detectors chi-square, RS, SPA and WS, and the three ±1 detectors HCF-COM, adjacency HCF-COM and ALE) to a Fisher linear discriminant (Fisher, 1936; the base learner of the ensemble classifier of Kodovský, Fridrich and Holub, 2012), which learns from clean and stego pictures how to weigh them. Pictures: 225 tiles of 128 x 128 (at most 24 per photo). The photos are split into 5 groups; the classifier learns on 4 and is tested on the fifth, so it never sees a test photo while learning.

| Method | Bits per value | Fusion of 7 detectors (AUC) | Best single detector (AUC) |
|---|---:|---:|---:|
| Plain LSB (random) | 0.05 | 0.77 ± 0.05 | WS: 0.80 |
| Team's method (flips) | 0.05 | 0.65 ± 0.02 | RS analysis: 0.70 |
| Team's method (safe ±1) | 0.05 | 0.52 ± 0.02 | WS: 0.53 |
| Plain LSB (random) | 0.1 | 0.86 ± 0.09 | WS: 0.89 |
| Team's method (flips) | 0.1 | 0.76 ± 0.04 | WS: 0.77 |
| Team's method (safe ±1) | 0.1 | 0.52 ± 0.02 | WS: 0.53 |
| Plain LSB (random) | 0.2 | 0.96 ± 0.04 | WS: 0.95 |
| Team's method (flips) | 0.2 | 0.83 ± 0.07 | WS: 0.86 |
| Team's method (safe ±1) | 0.2 | 0.52 ± 0.02 | SPA: 0.53 |

- **Combining does not clearly beat the best single detector.** RS, SPA and WS read the same trace (the 2k ↔ 2k+1 pattern of flips), and the three ±1 detectors add nothing on these photos. So the learned combination stays within its spread of the best single detector: slightly below it in 8 of the 9 rows and 0.01 above it in one (plain LSB at 0.2). It has to learn its weights from about 180 tiles. The "best single detector" column is also a little optimistic, because it is picked after seeing the test results.
- **Safe ±1 stays at guessing** whichever way the seven detectors are combined.

Limits: a small set of pictures, one linear classifier, and one run (the team's rows move by a few points from run to run because of the random salt). Tests: `tests/test_fusion_steganalysis.py`.

Chart: `results/fusion_detection.png`. Table: `results/fusion_detection.csv`.

## Machine-learning steganalysis: SPAM features and an FLD ensemble

The classic detectors each look for one known weakness. Modern steganalysis is "blind": it describes a picture with hundreds of numbers that hidden data disturbs a little, and a classifier learns from examples where clean ends and stego begins. `ml_steganalysis.py` builds the standard version from scratch in numpy: **SPAM** features (Pevný, Bas and Fridrich, IEEE Transactions on Information Forensics and Security, 2010: how the difference between neighbouring values follows the two before it, 686 features) and the **FLD ensemble** (Kodovský, Fridrich and Holub, IEEE Transactions on Information Forensics and Security, 2012: 51 Fisher linear discriminants on random sets of 200 features, majority vote). Pictures: 225 tiles of 128 x 128 from the 15 photos. The test is 5-fold cross-validation **by photo**: the detector is always tested on photos it never saw, and a tile and its stego version stay together. The whole experiment was run 5 times. Tests: `tests/test_ml_steganalysis.py` (40).

| Method | ML AUC at 0.05 | 0.1 | 0.2 (lowest–highest of 5 runs) | WS AUC at 0.2, same tiles |
|---|---:|---:|---:|---:|
| Random LSB (flips) | 0.57 | 0.59 | 0.66 (0.64–0.69) | 0.94 |
| LSB matching (random ±1) | 0.58 | 0.60 | 0.67 (0.65–0.68) | 0.51 |
| **Team's method (flips)** | 0.55 | 0.56 | 0.60 (0.59–0.63) | 0.86 |
| **Team's method (safe ±1)** | 0.55 | 0.56 | 0.60 (0.57–0.62) | 0.52 |

- **Against flips, the classic WS beats machine learning at every size** (team's method: 0.75 to 0.86 against 0.55 to 0.60).
- **Against ±1, WS is guessing; only machine learning sees anything, and weakly**: 0.60 for the team's safe ±1 at 0.2, mostly from two very smooth black-and-white photos (moon and cell). Without them its pooled AUC drops from 0.59 to 0.53 at 0.2, and is 0.51 at 0.05.
- So **safe ±1 beats the classic detectors (WS 0.86 → 0.52) and makes no difference to machine learning** (0.60 and 0.60), because SPAM measures added noise in general, not the 2k ↔ 2k+1 pattern.
- **The team's method is harder for machine learning than textbook ±1**: at 0.2 the gap is about 0.07 for both (0.67 against 0.60; 0.04 to 0.09 and 0.03 to 0.11 across the 5 runs), with photo-bootstrap intervals above 0, because matrix embedding changes fewer values and only in busy tiles.
- **Testing on tiles from the training photos flatters**: the AUC rises from 0.60 to 0.70–0.71. A small detector learns the photos as much as the hidden data (cover-source mismatch).
- **Not in the panel.** A final detector trained on all tiles, at a threshold that flags 4.0% of clean tiles, catches only 4.9% of the team's pictures: its score mostly says what kind of photo it is. It is saved with its measured rates (`results/ml_detector.npz`), but the Testing tab does not use it.

Limits: 225 tiles from 15 photos is tiny for machine learning (research uses about 10,000 pictures from one source), so an attacker with many photos like the victim's would do better. SPAM is an early feature set; richer models (the spatial rich model, 34,671 features) and deep networks are stronger but need far more training pictures.

Chart: `results/ml_detection.png`. Tables: `results/ml_detection.csv` and the other `results/ml_*.csv` files (runs, significance, per photo, transfer, features, heavy messages, the final detector).

## Rich-model steganalysis (SRM-lite): one fair benchmark of every picture detector

`srm_steganalysis.py` builds a reduced **spatial rich model** in numpy (Fridrich and Kodovský, IEEE Transactions on Information Forensics and Security, 2012; the full model has 34,671 features). It takes 1st-, 2nd- and 3rd-order, SQUARE 3x3 and EDGE 3x3 residuals and their min and max. Each is quantised with q = c and 2c, cut to −2..2, and counted as 4-D co-occurrences with the paper's symmetries: **4,290 features**. The classifier is the FLD ensemble of `ml_steganalysis.py` (51 learners, 300 features each, fixed in advance). Every detector uses the same tiles, stego pictures and photo folds as `ml_steganalysis.py` (3 of its 5 runs). It is tested on photos it never saw, with its 5% threshold set on the training photos. Tests: `tests/test_srm_steganalysis.py` (22).

| Method (0.2 bits per value) | SRM-lite | SPAM | WS | Best classic | Fusion of 7 | Caught at 5% (false alarms): SRM-lite / WS | Upper bound: SRM-lite / WS |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Team's method (flips)** | 0.67 (0.64–0.68) | 0.58 | **0.86** | 0.86 | 0.86 | 0.1% (0%) / 14.5% (6%) | 18% / 52% |
| **Team's method (safe ±1)** | **0.65** (0.62–0.66) | 0.60 | 0.52 | 0.50 | 0.51 | 1% (0%) / 6% (6%) | 18% / 7% |
| Random LSB (flips) | 0.75 (0.74–0.76) | 0.67 | 0.935 | 0.93 | **0.943** | 2% (0.1%) / 62% (6%) | 28% / 73% |
| LSB matching (±1) | **0.71** (0.70–0.73) | 0.67 | 0.50 | 0.57 | 0.55 | 4% (0.4%) / 6.5% (6%) | 22% / 9% |

AUC: mean of 3 runs (lowest–highest in brackets). Caught: share of stego tiles above the training-photo threshold, with the share of clean test tiles it flags in brackets. Upper bound: threshold set on the test photos, which is not usable in practice.

- **The rich model beats SPAM, but only modestly.** Its AUC is higher in all 12 combinations of method and size, in every run (+0.02 to +0.09). The photo bootstrap (20,000 draws) confirms this only for random LSB at 0.1 and 0.2. It is borderline for the team's flips at 0.2 (+0.09), and for LSB matching and the team's safe ±1 at 0.1 (lower end 0.000 to 0.003). SPAM reads 0.58 here and 0.60 in the section above only because of the classifier's random draws. Against those SPAM runs, SRM-lite still wins 35 of 36.
- **Against ±1 changes it has the highest AUC.** On the team's safe ±1 at 0.2 its P_E is 0.35, against 0.46 with no signal. The bootstrap confirms its lead over WS, the best classic detector and the fusion in 17 of the 18 ±1 comparisons. Its lead over SPAM is not confirmed.
- **Against flips WS still wins clearly.** For the team's flips, the best classic detector is WS in 15 of 15 folds at every size, and the fusion adds nothing. Only on random LSB at 0.2 does the fusion edge past WS. The Fusion section's 0.83 used that script's own folds and pictures and one run. Here the fusion reaches 0.86, the same as WS.
- **A good AUC does not mean pictures get caught.** On new photos the SRM-lite vote share shifts from photo to photo, and its threshold comes from weaker inner ensembles. For the team's pictures at 0.2 the threshold needs 44 to 51 of the 51 votes; in one fold it needs all 51, so nothing there can be flagged. Even the upper bound is only 18%. On safe ±1, WS's 6% equals its false alarms, so it detects nothing.

Limits: a learner's bootstrap holds only about 114 different clean tiles. So 300 features per learner already relies on the ridge term, and the learned numbers are pessimistic. SRM-lite is about an eighth of the full SRM: no 5x5 kernels, no q = 1.5c, fewer minmax groupings, and scans only along the residual's direction. 3 runs instead of 5, to stay under 5 minutes. The fusion's threshold comes from its own training scores, so it raises 5–10% false alarms on new photos instead of 5%. PNG mode only.

Chart: `results/srm_benchmark.png`. Tables: `results/srm_benchmark.csv` (all sizes, P_E and its chance level, thresholds per fold), `results/srm_comparison.csv`, `results/srm_submodels.csv`, `results/srm_subspace.csv`.

## Many pictures, and how big the message is (pooled and quantitative steganalysis)

`pooled_steganalysis.py` measures what an attacker learns beyond yes or no. Everything is seeded, so a rerun gives the same numbers. Tests: `tests/test_pooled_steganalysis.py` (37).

**How big is the message?** RS, SPA and WS count changed values and assume each hidden bit changes its value half the time. Estimated size divided by true size at 0.2 bits per value (median of the 51 photo tiles):

| Method | RS | SPA | WS |
|---|---:|---:|---:|
| Random LSB | 1.06 | 1.03 | 1.11 |
| **Team's method (flips)** | 0.49 | 0.45 | 0.46 |
| **Team's method (safe ±1)** | 0.06 | 0.07 | 0.02 |

Plain LSB is sized about right. The team's flips are read at about half their size: matrix embedding changes only 7 values for every 24 hidden bits (measured 0.291 changes per bit, against 0.5 for plain LSB), so the estimators should read 7/12 of the size. Safe ±1 reads as almost nothing. For messages of 0.02 bits per value (about 210 bytes in a tile) the clean reading alone is close to the message size for RS and SPA (median 135 and 159 bytes; WS about 0, but it varies widely from tile to tile). An attacker with the team's code does not need any of this: the public header holds the exact length.

**Many pictures from one sender** (Ker, "Batch steganography and pooled steganalysis", Information Hiding 2006). A small message may pass in one picture, but the attacker can combine a detector over all K pictures of one sender. Set-up: 205 tiles of 128 x 128; clean and stego pools always come from different photos; 1,000 random splits. AUC when the attacker takes the median WS reading of K pictures:

| Method | Message (bits per value) | 1 picture | 5 | 10 | 20 | 50 |
|---|---|---:|---:|---:|---:|---:|
| **Team's method (flips)** | 0.02 | 0.63 | 0.77 | 0.87 | 0.95 | 1.00 |
| **Team's method (flips)** | 0.05 | 0.70 | 0.89 | 0.96 | 1.00 | 1.00 |
| **Team's method (safe ±1)** | 0.02 | 0.50 | 0.48 | 0.48 | 0.46 | 0.42 |
| **Team's method (safe ±1)** | 0.05 | 0.51 | 0.52 | 0.53 | 0.53 | 0.52 |

- **With flips, a small message that passes in one picture is caught after 11 to 20 pictures** (0.95 at 20 pictures), and at 0.05 bits per value after 6 to 10. The median works far better than the plain mean of Ker (2006), which reaches only 0.74 after 50 pictures, because a few textured photos drag a mean around.
- **With safe ±1, no pooled detector reaches 0.75 within 50 pictures.** (A median below 0.5 is expected here: random changes with no direction lower the median of a pool.)
- **The square root law** (Ker, IEEE Signal Processing Letters 2007; Ker, Pevný, Kodovský and Fridrich, ACM MM&Sec 2008): the evidence against a sender grows with the square root of the number of pictures, so the message that can be hidden safely grows only like the square root of the cover size. For flips, median pooling follows the law's prediction closely.
- **A small leak of safe ±1 in pure black or white areas.** At 0 a ±1 change can only go up and at 255 only down, which is exactly the flip. WS reads it clearly on 2 tiles of one photo (black retina corners whose green channel is about 99% zeros). A refinement, "no forced flips" (in a group of 7, changing position t has the same effect as changing two positions a and b with a XOR b = t, so a pair of other values can change instead), cuts such flips from 15% to 4% of the changes on the 17 tiles with at least 1% of values at 0 or 255 (on the two leaking retina tiles from about 43% to 5–10%); one tile still leaks. Suggested to Member 1 as an optional addition to safe ±1.

Limits: 15 photos is a small set; the mean-pooled results at 20 to 50 pictures move by about ±0.1 depending on which photos are included, while the median-pooled answers for flips are the robust ones. Only WS and SPA were pooled.

Charts: `results/size_estimate.png`, `results/pooled_detection.png`, `results/pooled_leak.png`. Tables: `results/size_*.csv`, `results/pooled_*.csv`.

## Attacking the team's JPEG mode (calibration)

The JPEG mode is built to survive re-compression: in every 8 x 8 block it moves 4 DCT coefficients onto a coarse grid (dithered quantisation index modulation with step 48; Chen and Wornell, 2001). `jpeg_steganalysis.py` attacks it blind, with the **calibration attack** (Fridrich, Goljan and Hogea, Information Hiding 2002; Fridrich, Information Hiding 2004): decompress the picture, crop 4 pixels on each side, compress it again with the same quantisation, and compare the picture with this estimate of its cover. Covers are exactly the files the team's code writes when nothing is hidden (quality 98, the same colour planes), so there is no cover-source mismatch. Pictures: the 51 photo tiles; runs are seeded and repeat exactly. Tests: `tests/test_jpeg_steganalysis.py` (22).

| Detector | What it knows | 10-byte message | Full (59 bytes) |
|---|---|---:|---:|
| RS, SPA, WS (pixel detectors) | nothing | 14–28% (0.54–0.63) | 18–31% (0.54–0.65) |
| **Calibrated blockiness** | nothing | **100% (1.00)** | 100% (1.00) |
| Calibrated histogram | the 4 coefficients | 100% (1.00) | 100% (1.00) |
| Fisher discriminant on calibrated features | nothing (trained on other photos) | 94% (0.99) | 100% (1.00) |
| Optimised Huffman tables (file structure) | nothing | 0% (0.50) | 0% (0.50) |
| Our own format (header) | the team's code | 100% | 100% |

Each cell: share of the 51 pictures caught when at most 5% of clean pictures are wrongly flagged, with the AUC in brackets. **The same 10 bytes in the PNG mode**: the best of seven detectors reaches AUC 0.55 with flips and 0.51 with safe ±1 (4 to 6% caught, about the false-alarm rate).

- **The JPEG mode is far easier to detect than the PNG mode**: a blind calibration detector catches every JPEG, even with a 10-byte message.
- **Why, both measured.** The step size: to survive re-saving, each bit must move its coefficient further than the new rounding can undo, and blind blockiness rises from 0.62 at step 4 to 1.00 at the team's step 48. The rate: the public header alone takes 2,064 of the 4,096 usable coefficients of a 256 x 256 picture, so even 10 bytes change 60% of them (PSNR 33.2 dB, against 77.4 dB for the same message in the PNG mode).
- **No step size is both robust and hidden** at 256 x 256: every step that survives re-saving at quality 75 is caught by the calibrated histogram with AUC 0.98 or more.
- **The trace survives re-compression too**: after re-saving at quality 85 the message is still read in 51 of 51 tiles, and calibration still catches 86 to 100%.
- **No file fingerprint any more**: the old C helper wrote optimised Huffman tables, which gave every JPEG away (100%) before re-saving. Member 1's pure-Python writer saves with Pillow's standard tables, like the cover, so this check is now at guessing (AUC 0.50).
- **The panel's pixel detectors do not see these JPEGs** (AUC 0.51 to 0.65), which is why the panel calls their signs on JPEGs unreliable; only the header check finds them.
- The dither hides nothing: 98.5% of the hidden bits can be read as (value mod 96) ≥ 48 without it. Today that gives nothing away (the header is public and locked messages are encrypted).

**Recommendation for the website.** Use PNG (with safe ±1) whenever the file can be sent unchanged. Choose JPEG only when the picture has to survive re-compression, knowing that the message is then easy to detect, even by someone without the team's code. The Hide page could say so next to the JPEG option. Since 1 December the website's default picture output is the WhatsApp-safe JPEG mode (Member 1), chosen so that messages survive chat apps; this experiment shows the price: such pictures are easy to detect. For secrecy rather than robustness, PNG sent as a file is the better choice.

Limits: 51 tiles (plus 13 larger ones for some checks); only quality-98 covers (what the team's code writes); no password (a password changes which coefficients carry the message, not the size of the changes); 6 simple calibration features where Fridrich's 2004 set has 23; settings chosen on these same tiles.

Charts: `results/jpeg_vs_png.png`, `results/jpeg_detection.png`, `results/jpeg_histogram.png`, `results/jpeg_mode_map.png`, `results/jpeg_tradeoff.png`. Tables: `results/jpeg_*.csv`.

## Can it be detected? (one picture or text, in the Testing tab)

The detection experiment above measures the detectors on many pictures. The Testing tab's **Detect it** part runs the same detectors (`detect.py`) on **one** picture or text that the user gives it, the way an attacker without the password would, and shows every step and a verdict. Its purpose is to answer, for any file the team's app made, "how hidden is this message really?".

**Research: detection methods for each carrier, and what was implemented.**

| Carrier | Method (source) | What it looks for | In `detect.py`? |
|---|---|---|---|
| Picture | Blind heatmap (local WS) | Where in the picture the hidden data probably is | Yes |
| Picture | Pooled steganalysis (Ker, 2006) | Many pictures from one sender together | In `pooled_steganalysis.py` (the experiment) |
| Picture | Visual attack (Westfeld and Pfitzmann, 1999) | The last bit of every value drawn as a picture: overwritten bits look like even noise | Yes |
| Picture | Chi-square attack (Westfeld and Pfitzmann, 1999) | Value pairs (2k, 2k+1) made equally common by last-bit replacement, scanned from the top-left | Yes |
| Picture | RS analysis (Fridrich, Goljan and Du, 2001) | How groups of pixels react when their last bits are flipped | Yes |
| Picture | Sample pair analysis (Dumitrescu, Wu and Wang, 2003) | Statistics of neighbouring pixel pairs | Yes |
| Picture | Weighted stego analysis (Fridrich and Goljan, 2004; Ker and Böhme, 2008) | Values leaning towards their flipped partner, compared with a prediction from the neighbours | Yes |
| Picture | Format signature (any known tool) | The tool's own header; our 43-byte header is public by design | Yes, for Stego Studio's format |
| Picture | Known cover | Comparison with the original picture, when it is public | Yes, against the 10 gallery pictures |
| Picture | Colour noise in a grey picture | A black-and-white picture whose channels differ by 1 | Yes |
| Picture | LSB matching detectors: HCF-COM and adjacency HCF-COM (Harmsen and Pearlman, 2003; Ker, 2005), ALE (Zhang, Cox and Doërr, 2007) | The blur that ±1 changes leave in the histogram of values, and how much its peaks and dips shrink | In `hardening.py` and `fusion_steganalysis.py` (the experiments; ALE's code is in `detect.py`), not in the panel: on these photos they catch neither version |
| Picture | Machine-learning detectors (SPAM features with an FLD ensemble; rich models such as SRM; neural networks such as SRNet) | Patterns learned from clean and stego pictures | SPAM + FLD ensemble in `ml_steganalysis.py` and a reduced rich model (SRM-lite, 4,290 features) in `srm_steganalysis.py` (the experiments), not in the panel: on our 15 photos they are too weak for one picture. Neural networks: no, they need thousands of training pictures |
| Picture | JPEG detectors (calibration: Fridrich, Goljan and Hogea, 2002; Fridrich, 2004) | Changes to DCT coefficients | In `jpeg_steganalysis.py` (the experiment): it catches 100% of the team's JPEGs. In the panel only the header check finds them |
| Text | Invisible characters | Zero-width and other format characters, and how long their runs are | Yes |
| Text | Format signature | Stego Studio's TS / TL or DS / DL packet (and the older ZW format) | Yes |
| Text | Whitespace steganography (SNOW) | Spaces and tabs at the ends of lines | Yes |
| Text | Homoglyphs | Latin words containing Cyrillic or Greek look-alike letters | Yes |
| Text | Unusual spaces | No-break, thin, em and other space characters | Yes |
| Text | Unicode tags and variation selectors | Invisible tag characters (which can spell out text) and stray variation selectors | Yes |
| Text | Linguistic steganalysis | Odd word choices left by synonym swapping or text written by a language model | No: it needs language models and training data |

**How the verdict is made.** A check that is certain (our header, a changed gallery picture, colour noise in a grey picture, our text packet) gives **Hidden data found**. Otherwise, for pictures, the statistical detectors decide: two strong signs give **Hidden data is likely**, one strong or two weak signs give **Possible hidden data**, and no sign or one weak sign gives **Nothing found**. For texts, one strong sign gives **Hidden data is likely** and one weak sign **Possible hidden data**. The chi-square pattern (high at the start, then a drop) counts as strong only when RS, SPA or WS also see something, because 5 of the 51 clean test tiles show that pattern by themselves. For JPEG files, the website's gallery pictures and pictures smaller than 64 x 64 pixels the statistical signs are reported as unclear, because such pictures read high even when clean or are too small for these statistics. Normal characters are not counted as signs: U+200D joining emoji into one (also after a variation selector, as in the rainbow flag), U+200C inside Persian words, the tag letters of the England, Scotland and Wales flags, a variation selector after an emoji or a symbol such as ©, French no-break spaces before ! ? ; : and inside « », and a single space at the end of a line or of the text.

**How well the verdict works** (measured by `steganalysis.py` with `detect.check_picture` on the 51 photo tiles, the black-and-white ones saved as real grey files, plain LSB written from the top-left; `results/detect_verdicts.csv`):

| Pictures | Hidden data is likely | Possible hidden data | Nothing found |
|---|---:|---:|---:|
| Clean | 2 | 10 | 39 |
| Plain LSB in 20% of the values | 46 | 5 | 0 |
| Plain LSB in 50% of the values | 51 | 0 | 0 |

A picture made by the Hide page is always **found**, because of the public header: that is a design choice of Member 1's code (the reader needs the header to find the message), and it means the team's method hides a message from people and from blind detectors, not from someone who has the team's code. **Nothing found** never proves that a picture or text is clean.

**Beyond yes or no: what else an attacker can do** (also in the panel, and checked by `tests/test_detect.py`):

- **Estimate the message size** (quantitative steganalysis). RS, SPA and WS estimate the share of colour values that carry a hidden bit; that share times the number of values, divided by 8, is the message size in bytes. For plain LSB spread over a photo with half the values overwritten, the estimate is within 25% of the true size on almost every photo tile; for smaller messages the error is larger. The estimators assume the message is spread over the whole picture. For the team's method the estimate is usually well below the true size for large messages (matrix embedding hides more bits per changed value), and for small messages the picture's own clean reading dominates, so it can even be too high.
- **Find where it is hidden, blind** (a heatmap, without the original). WS is measured on every block of 64 x 64 pixels and the blocks that read high are drawn in red. Checked on the photo tiles (not saved in `results/`): on clean photos about 3 to 5% of the blocks look hot by chance, mostly in very textured areas such as grass and gravel. Plain LSB written into every value of the top half of a 256 x 256 tile turns that half red in all 51 tiles; with half of those values, at least one block turns red in all 51. The team's method leaves no clear hot region: it adds at most a few hot blocks, as clean photos have, because its changes are spread thinly over all the busy tiles. The faint readings it adds can still follow where its changes are (correlation between a block's reading and its share of changed values: about 0 on the astronaut photo, above 0.9 on smooth photos such as moon, cell and retina).
- **Compare with the original** (the known-cover attack with any original the attacker can get, for example the same photo posted online; phone photos are turned upright first, as the Hide page does). For last-bit hiding (PNG and BMP output, with flips or ±1) every changed value shows up, each changed by exactly 1, and the panel draws them in red on a map. If the pictures differ by more than 1, or the picture is a JPEG (compression changes values anyway, and the team's JPEG mode changes them by more than 1), the panel says it cannot tell. Keep originals private.
- **Wipe it, like a censor** (the "active warden"). A censor who cannot tell which pictures hide something can destroy every last-bit message anyway: the panel replaces the last bit of every value with a random bit (about half the values change by 1, PSNR about 51 dB, invisible; grey pictures stay grey and the colour profile is kept), and the team's reader then finds nothing in PNG or BMP output, with or without a password. The team's **JPEG mode survives** the wipe, as it is built to: its message is in the DCT coefficients of the brightness, and the team's reader, which tries both methods on any file, finds it in the wiped PNG itself. Flipping every last bit would *not* work against the team's method: in each group of 7 values, 1 XOR 2 XOR ... XOR 7 = 0, so flipping all seven last bits leaves the 3 hidden bits unchanged. For texts the panel removes the invisible characters (zero-width characters, stray tags and variation selectors, invisible fillers, fake flag sequences), the spaces and tabs at line ends and the unusual spaces, and turns look-alike letters inside Latin words back into Latin ones; normal emoji, flags, Persian, Arabic and Indic spelling and CJK glyph variants stay. Not caught: words written entirely in look-alike letters. The price: a wiped picture reads as full of hidden data to SPA and WS (RS becomes unstable), so a censor wipes everything rather than accusing anyone.

## Text steganalysis benchmark: detection and false alarms

`text_benchmark.py` tests the text checks of the panel (`detect.check_text`) and the censor's wipe (`detect.wipe_text`) on texts built locally: 268 hand-written clean texts in 23 categories chosen to include hard cases (Arabic, Persian, Hindi, Thai and Khmer, Chinese and Japanese, Russian, Greek, Hebrew, French, emoji posts, e-mails, code, Markdown, numbers with thin spaces, text copied from web pages), 249 texts from the team's own files (reported apart), and 516 stego texts hiding 1 to 64 bytes with the team's method or seven others. Tests: `tests/test_text_benchmark.py` (32).

| Texts | Number | Likely | Possible or likely | Wipe: message gone (clean: unchanged) |
|---|---:|---:|---:|---:|
| (a) Team's method (found as our format: 100%) | 96 | 100% | 100% | 100% |
| (b) SNOW, on line ends inside the text | 27 | 67% | 100% | 100% |
| (b) SNOW, only after the last visible character | 33 | 42% | 100% | 100% |
| (c) Homoglyphs | 60 | 100% | 100% | 100% |
| (d) Zero-width character per word gap | 60 | 100% | 100% | 100% |
| (e) Tag characters | 60 | 100% | 100% | 100% |
| (f) Variation selectors | 60 | 68% | 88% | 88% |
| (g) Unusual spaces | 60 | 75% | 100% | 100% |
| (h) Joiners inside Arabic words | 60 | 0% | 0% | 0% |
| **Clean, hand-written (hard cases)** | 268 | 1.9% (5) | 13.1% (35) | 86.2% |
| **Clean, team's files** | 249 | 0% | 0.4% (1) | 99.6% |

- **Our format is found in 96 of 96 stego texts, even with a password, and in none of the 517 clean texts.**
- **The benchmark found two weaknesses in the detectors, and both were fixed:** spaces and tabs after the last word of a one-line text were ignored (in the first run, 34 of 60 SNOW texts passed unseen; now 2 or more spaces or a tab at the very end count, and all 60 are flagged), and normal zero-width spaces in Thai and Khmer, a byte-order mark at the start, soft hyphens and direction marks in right-to-left text were false alarms (now 0 in those categories).
- **One blind spot remains, by design:** zero-width joiners between Arabic letters, which Persian spelling needs, are accepted, so method (h) passes (0 of 60) and survives the wipe. A 1-byte message in variation selectors after an emoji also passes.
- **The remaining false alarms come from characters real texts use:** thin, no-break and ideographic spaces (16), spaces at line ends in code and e-mails (8 weak, 3 strong), Greek letters in science ("αvβ3"), web copy. Most are "possible", not "likely". The team's own files give 1 false alarm in 249.
- **The wipe has a price:** it changes 14% of the hard clean texts (spaces made plain, line-end spaces removed), but it removes every message except methods (f) and (h).

Limits: the categories were chosen to include hard cases and hold 6 to 43 texts each, so no rate here is a population rate. Homoglyphs use only the panel's own look-alike list. Methods (b) to (h) follow published descriptions with ASCII messages. Methods that change the words themselves (synonyms) are out of reach. One seed.

Chart: `results/text_benchmark.png`. Tables: `results/text_benchmark_methods.csv`, `results/text_benchmark_clean.csv` and the other `results/text_benchmark_*.csv` files.

## Before and after: every attack, and what fixes it

All numbers are measured in the sections above (PNG output unless stated). "With the fix" is measured on the team's real code with the change applied from outside by `hardening.py`; Member 1 has since added the change to her own code (1 December).

| Attack (what the attacker has) | Before the fix (flips) | With the fix | The fix (whose) |
|---|---|---|---|
| RS, SPA, WS on one nearly full picture | AUC 0.89–0.91 | 0.53–0.54 (guessing) | Safe ±1 changes (Member 1; reader and format unchanged) |
| Machine learning (SPAM + FLD ensemble) | AUC 0.60 | 0.60 (no change, but weak) | – |
| Rich model (SRM-lite, 4,290 features) | AUC 0.67 | 0.65: the strongest detector against ±1, but at a threshold set on other photos it catches about 1% | – |
| 20 pictures from one sender, tiny messages (median WS) | AUC 0.95 | 0.46, and never above 0.53 even with 50 pictures | Safe ±1 (Member 1) |
| Estimating the message size | about half the true size | about 0 | Safe ±1 (Member 1) |
| The public header (attacker has the team's code) | 408 of 408 found, exact length, even locked | not measured: a design change | Header at password-derived positions for locked messages (Member 1, proposal) |
| Known cover: a gallery picture | 10 of 10 found | not applicable with the user's own photo: there is no public original (the header row still applies) | Use your own photos; the Hide page could warn (Member 3) |
| The original picture | every change visible | same | Keep originals private |
| JPEG mode, calibration attack | 100% caught, even with 10 bytes | PNG: 4–6% (about the false-alarm rate) | Use PNG unless the picture must survive re-compression (Member 3: a note next to the JPEG option) |
| Swapping a message without a password (birthday attack) | accepted, no error | rejected | Password lock, on by default (Member 3, done) |
| Guessing the password | unlimited before | on the website: 5 wrong tries per 15 minutes, 6+ characters; offline with a copy of the file: still unlimited (about 0.04 s per guess, scrypt) | Member 3, done (issue 3); a long password is the real protection |
| A censor wiping last bits | PNG message destroyed | same; only the JPEG mode survives | A trade-off, not a bug |

## Birthday attack experiment

A check value of n bits has 2^n possible values, but two different messages with the same check value appear after about 2^(n/2) messages. This matters for the project because, without a password, both the image carrier and the text carrier protect the hidden message only with a CRC-32 checksum, which has 32 bits and no key. With a password both use AES-256-GCM, whose 128-bit tag depends on the key.

**Part 1, measured against theory.** Random messages were drawn until two had the same check value (SHA-256 cut to n bits, 300 runs per size).

| Check value | Measured mean | Theory | Measured / theory |
|---|---:|---:|---:|
| 8 bits | 20.5 | 20.7 | 0.99 |
| 16 bits | 333.9 | 321.5 | 1.04 |
| 24 bits | 5,041 | 5,134 | 0.98 |
| 32 bits | 80,566 | 82,138 | 0.98 |

**Part 2, the project's own checksum.** For CRC-32, 600 runs needed 82,972 messages on average (theory 82,138), and half of the runs had a collision within 79,043 messages (theory 77,163). A search of all 4.29 billion values was never needed.

**Part 3, what it means for the project.** The experiment prepares two different messages of the same length with the same CRC-32, which took 163,060 checksums and less than a second. It hides the first one with the team's code and no password, then exchanges it for the second one while keeping the stored checksum. Both `reveal()` and `extract()` return the second message without any error. With a password, changing even one value of the encrypted part is rejected by both carriers, because the AES-GCM check depends on the key and cannot be recomputed without it.

**Part 4, larger check values.** Work for a 50% chance of a collision:

| Check value | Tries | At one billion tries per second |
|---|---:|---|
| 32 bits (CRC-32, no password) | 77,163 | under a second |
| 64 bits | 5.06 billion | 5 seconds |
| 128 bits (the size of the AES-GCM tag) | 2.17 x 10^19 | 688 years |
| 256 bits (SHA-256) | 4.01 x 10^38 | 1.3 x 10^22 years |

These figures are the work to find two messages with the same check value when the attacker can compute the check but cannot change the stored value, for example if the checksum were sent separately. In this project the CRC-32 has no key and is stored with the message, so without a password an attacker does not even need a collision: they can compute a new checksum, or simply hide a new message, and a longer check without a key, such as SHA-256, would not help. The collision shows that even a checksum value the receiver already trusts cannot prove which message was hidden. The AES-GCM tag depends on the key and cannot be computed offline at all, so what protects a locked message is the password, not the 128 bits; the 688-years row is not the cost of attacking it.

**Conclusion.** The CRC-32 checksum detects accidental damage very well: in the tests, every single-character or single-value change was either caught or left the hidden message intact, and none produced a wrong message. It does not protect against a deliberate change, and it cannot prove which message was hidden. `Member 2/Research.md` says the same in its security section; this experiment measures it. A message that matters should always be hidden with a password, which both carriers offer. The website now shows a warning when the lock is switched off.

Charts: `results/birthday_tries_vs_bits.png`, `results/birthday_crc32_probability.png`. Tables: `results/birthday_digest_sizes.csv`, `results/birthday_crc32_probability.csv`, `results/birthday_attack_on_project.csv`, `results/birthday_time_estimates.csv`. Full output: `results/birthday_attack_log.txt`.

## Issues found

Checked and found correct: hiding and extracting with PNG, BMP and JPEG output (Member 1); the website never stores a hidden message as plain text; the History list and the History CSV export never contain the message, only its length (Member 4); and Learn runs on the real algorithms.

Issues found, with the folder whose code changed. **Issues 1 to 7 are fixed**; each entry keeps the original finding. **Issue 8 is open.**

1. **Fixed.** `insert_position()` now looks past spaces on both sides of the hiding spot, falls back to the end or the start of the cover, and a cover with no safe spot gives a `TextStegoError`; the website also turns any unexpected error into a clear message instead of an error page. The test in `tests/test_text_algorithm.py` now passes normally. Original finding: *A rare cover makes the text carrier crash instead of giving an error* (`Member 2/text_stega.py`). If one of the cover's own zero-width characters sits right before the space where the hidden block goes (normally the first space), or at the end of a cover with no usable space, that character joins the hidden block, because `insert_position()` only checks the two characters touching the spot while a hidden run may contain spaces. Examples: `"Hello \u200d there"` (a zero-width joiner between two spaces) and `"abc\u200b"`. `hide()` then stops with a bare `AssertionError`. The website only catches `TextStegoError`, so the user gets a server error instead of a message. Covered by an expected-failure test in `tests/test_text_algorithm.py`. Fix: skip such spots in `insert_position()`, or raise `TextStegoError`.
2. **Resolved by the website redesign.** *History tells an outsider who sent a message* (`Member 4/member4.py`). The website no longer sends messages between users (Hide returns the file to the user, Reveal reads an upload), so there are no message numbers or senders to leak, and the test was removed. Original finding: When someone who is neither the sender nor the recipient tries to reveal a message by its number, the website correctly answers "Not found", but the History recorder still saves a failed "reveal" row in the outsider's own History, with the real sender's e-mail address. Trying message numbers one by one would collect senders' addresses. Covered by an expected-failure test in `tests/test_integration.py`. Fix: record a reveal only when the user is the sender or the recipient. Note: the automatic recipient protection added on 1 December lets one chosen registered account reveal a carrier without a password; nothing is delivered (the receiver uploads the carrier to Reveal), and that mode was added after this evaluation and is not covered by these tests.
3. **Fixed.** When the lock is on (the default), Hide needs a password of at least 6 characters, and after 5 wrong passwords in 15 minutes Reveal and Sign in ask the account to wait (20 per network address, so guesses cannot be spread over many accounts). Revealing a locked message with no password typed is not counted as a wrong try. `tests/test_integration.py` checks all of this. An attacker with a copy of the picture can still guess offline, so a long password is still the real protection. Original finding: *Lock passwords can be guessed without limit* (`Member 3`). Any non-empty lock password is accepted, even one character, and the reveal page allows unlimited tries. A stored stego picture or text can also be attacked offline. scrypt makes each guess cost about 0.04 seconds on one processor core, so a million guesses take about 10 hours on one core, or about 2 hours on a 10-core laptop using every core: that slows an attacker down but does not stop one. Fix: require a longer lock password and limit wrong tries.
4. **Resolved by the website redesign.** The website now stores nothing that is hidden or revealed (no stego pictures or texts are kept), the password lock is on by default (it can be switched off, with a warning that anyone can then read the message), and the privacy text was rewritten; `test_nothing_hidden_is_stored_by_the_website` checks it. Original finding: *The website's privacy text promises more than it does* (`Member 3/templates/index.html`). It says: "Only the picture or text with the secret inside is stored. The secret itself is never saved and your lock password never leaves the moment it is used." The secret is not saved as plain text, but an unlocked message is stored inside its stego text or picture, so anyone who can read the website's data folder can reveal it: "never saved" holds in practice only for locked messages. The lock password is sent to the server with every send and reveal, where it is used and then forgotten. Note: in the automatic recipient-protection mode added on 1 December, the website keeps a fingerprint of the carrier and a wrapped key for each message; `test_nothing_hidden_is_stored_by_the_website` covers the manual password mode only.
5. **Fixed.** A picture whose red, green and blue values are equal everywhere is now hidden in and saved as a greyscale file (one value per pixel), so no colour appears; the reader makes the same check, and older files still open. Checked by `tests/test_image_algorithm.py` and the detection experiment. A grey picture now holds about a third as much. Original finding: *A black-and-white picture saved as PNG or BMP comes back as a colour picture with slightly different channels* (`Member 1/image_stego.py`). Any message, even 10 bytes, makes the red, green and blue values differ, which gives the message away (detection experiment). JPEG output keeps the three channels equal. Keeping greyscale pictures in grey mode would fix it.
6. **Fixed.** `HistoryApi` now points the website at a temporary folder before importing it, and the test accounts it had left in the real database were removed. Original finding: *Member 4's website tests write into the real website database* (`Member 4/tests/test_member4.py`). `HistoryApi` imports the website without pointing `db.DATA` at a temporary folder, so every run adds test accounts and a message to `Member 3/data/stego.db`. Fix: set `db.DATA` and `db.DB` to a temporary folder before `import app`, as `tests/test_integration.py` does.
7. **Fixed.** The documents below were updated. Original finding: *Some documents describe older versions.*
   - The root `README.md` still describes the website's first text format (U+200D, tag `ZW`, up to 10,000 bytes, 4 invisible characters per byte, which is 8 in Arabic covers). It also calls Member 2's method a "spread zero-width algorithm" (Member 2's first version) and says the `Member 3` folder holds the website's text carrier. Its capacity table gives JPEG "about 190–460 bytes" next to the 960 x 720 row, although a 960 x 720 gallery picture holds 1,281 bytes as JPEG. Its Member 1 test command fails unless `Member 1` is on Python's path.
   - `Member 3/README.md` calls the Learn tab "Tutorial" and has only Windows commands.
   - `Member 4/README.md` still calls the gallery "Member 2's", and its Learn page gives JPEG capacity only as "about 190–460 bytes in Member 1's tests" (smaller test pictures), although the walkthrough uses the 960 x 720 gallery pictures.
   - `Member 2/Research.md` section 2.4 lists "The method does not encrypt secret messages" as a limitation without saying that the team's version can encrypt with a password (section 9).

8. **Open.** *Two separate messages given to Reveal together: the second one is dropped silently* (`Member 3/extras.py`, `combine()`). If two ordinary stego pictures from two different hides are uploaded together, Reveal returns the first message and says nothing about the second. It should refuse ("These pictures belong to different messages") or reveal both. Covered by an expected-failure test in `tests/test_integration.py`.

Fixed since the first report (22 November). At that time the website used its own text module, `text_stego.py`, which has since been replaced by `Member 2/text_stega.py`:

- The cover text changed when it already contained invisible characters (joined emoji, Persian words), and a reply containing a joined emoji made the message unreadable. Fixed: only a run of 8 or more invisible characters counts as the hidden message, so the cover's own joiners stay.
- A message that was not a string raised `AttributeError`. Fixed: a cover, message or password that is not a string now raises `TextStegoError` (a `ValueError`), like the module's other input errors. Issue 1 above is a remaining case where `hide()` raises a different error.
- An empty password meant "no password" in the text module but was an error in the image module. Fixed: both refuse an empty password when hiding a message; no password means no lock.
- The second text carrier held nothing in short or non-English covers, had no password option, was not connected to the website, and its `stego_output.txt` was not ignored by git. All fixed: any non-empty cover holds up to 65,535 bytes, Arabic covers have their own mode, there is an optional password with the same scrypt settings as the image carrier, the website calls it, messages hidden by the old module (tag `ZW`) can still be read, and `Member 2/.gitignore` lists the file.
- Two tests and one experiment check could pass or fail by chance because of the random salt. Fixed in this folder: the tamper tests allow up to two unnoticed changes to unused padding bits (the message is still correct), and the birthday attack's password check changes only an encrypted value, never the header.

For the website and the report:

- Without a password a hidden message is not protected against deliberate replacement (birthday experiment). The website now says so when the lock is switched off.
- Gallery pictures are public, so a message hidden in one can be found by comparing with the original (detection experiment). The interface could recommend uploading your own photo.
- A PNG or BMP stego picture must be shared as a file: saving it as JPEG, resizing it, or sending it through an app that recompresses pictures destroys the message. A JPEG stego picture survives being saved again as JPEG (down to quality 20 on every cover tested) and conversion to PNG, but not resizing.
- A long secret in a short cover sentence makes the text hundreds of times larger than it looks, and a simple scanner finds every hidden text message.
- A secret hidden in Arabic or Persian text takes twice as many invisible characters as the same secret in English text.
