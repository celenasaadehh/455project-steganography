/* Member 4: "Ask a question" assistant for the Learn tab.
 *
 * It answers from the prepared answers below (no AI service, no internet): it finds the answer whose
 * key words best match the question, understanding synonyms ("photo" = "picture") and small typos.
 * Every answer is short and links to the Learn part that explains more.
 *
 * To add an answer: add an entry to KB with
 *   id    unique name
 *   cat   group shown in "Browse all questions"
 *   q     the question as shown to the user
 *   k     key words (any wording a student might use; synonyms are handled below)
 *   a     the answer (plain text; **bold** allowed)
 *   part  the Learn part to open with "Read more" (basics, pictures, text, lock, extras, walk, labs, compare, quiz, ask)
 *   rel   ids of related questions to suggest next
 * Loaded by member4.js the first time the Ask part opens. Also runs in Node for the tests.
 */
(function (root) {
  'use strict';

  const KB = [
    /* ---------------------------------------------------------------- basics */
    { id: 'what', cat: 'Basics', q: 'What is steganography?', k: 'steganography stego what meaning definition define covered writing',
      a: 'Steganography means hiding a secret inside something ordinary, like a picture or a sentence, so nobody even suspects a secret is there. The word is Greek for "covered writing".',
      part: 'basics', rel: ['vscrypto', 'app', 'why'] },
    { id: 'vscrypto', cat: 'Basics', q: 'How is steganography different from encryption?', k: 'difference different encryption cryptography versus compare unreadable invisible',
      a: 'Encryption makes a secret **unreadable** (everyone can see something secret is being sent). Steganography makes it **invisible** (people only see a normal picture). Stego Studio does both when the password lock is on.',
      part: 'basics', rel: ['what', 'lockhow', 'app'] },
    { id: 'app', cat: 'Basics', q: 'What is Stego Studio (this app)?', k: 'stegostudio app application website project about purpose',
      a: 'Stego Studio is our EECE 455 project (Project 17): a website that hides a secret inside a picture or a sentence, optionally locked with a password. You download the result, and later upload it to Reveal to read the secret. It also teaches how it works in the Learn tab.',
      part: 'basics', rel: ['use', 'flow', 'team'] },
    { id: 'use', cat: 'Basics', q: 'How do I use Stego Studio?', k: 'use start steps guide tutorial begin first time instructions hide secret',
      a: '1) In **Hide**, pick a picture or write a sentence, type your secret, and add a password (or turn on automatic mode and type the receiver\'s e-mail). 2) Download the picture or copy the text; it looks normal. 3) The receiver opens **Reveal**, uploads or pastes it, and types the password (blank in automatic mode).',
      part: 'basics', rel: ['flow', 'reveal', 'share'] },
    { id: 'flow', cat: 'Basics', q: 'What happens when I press Hide?', k: 'press hide happens process inside behind scenes',
      a: 'Your secret becomes bits (0s and 1s), gets encrypted with your password (or an automatic key) if the lock is on, and is hidden in tiny changes to the picture or in invisible characters in the sentence. The app then checks it can read the secret back before giving you the file.',
      part: 'basics', rel: ['pichow', 'texthow', 'walk'] },
    { id: 'reveal', cat: 'Basics', q: 'How does Reveal work?', k: 'reveal extract read get back decode recover open see secret receiver',
      a: 'Reveal does the hiding steps backwards: it finds the hidden bits in the picture or text, unlocks them with the password, and turns them back into the secret. For split or spread secrets, upload all the pictures in any order.',
      part: 'basics', rel: ['wrong', 'split', 'chain'] },
    { id: 'carrier', cat: 'Basics', q: 'What is a carrier (cover)?', k: 'carrier cover term word called name original',
      a: 'The **carrier** (or cover) is the ordinary picture or sentence that holds the secret. After the secret is hidden in it, it is called the **stego** picture or stego text.',
      part: 'basics', rel: ['what', 'bits'] },
    { id: 'bits', cat: 'Basics', q: 'What is a bit?', k: 'bit bits byte bytes binary zero one',
      a: 'A bit is a single 0 or 1. 8 bits make a byte, about one English letter. Every secret is turned into bits before it is hidden.',
      part: 'basics', rel: ['lsb', 'flow'] },
    { id: 'server', cat: 'Basics', q: 'Does the server keep my secret?', k: 'server save database privacy secret delete',
      a: 'With a normal password, no: Hide sends the stego picture or text straight back to you, and Reveal forgets the upload once it has read it. In automatic mode the server keeps an encrypted key (and, if you ask, an inbox copy) for the receiver. History stores only the length of a secret, never the secret itself.',
      part: 'basics', rel: ['autotrust', 'histprivacy', 'pwstored'] },
    { id: 'why', cat: 'Basics', q: 'Why would someone use steganography?', k: 'why useful purpose real life example reason people needs hide secret',
      a: 'When even *sending* a secret could draw attention: for example to pass information privately where encrypted messages look suspicious, or to watermark pictures. It hides that a message exists at all.',
      part: 'basics', rel: ['what', 'vscrypto'] },
    { id: 'goals', cat: 'Basics', q: 'What makes a good steganography method?', k: 'good method goals tradeoff trade balance capacity invisibility robustness security',
      a: 'Four goals: hold a lot (**capacity**), look unchanged (**invisibility**), survive changes (**robustness**) and resist detection (**security**). Improving one usually costs another, e.g. hiding more makes it easier to detect.',
      part: 'basics', rel: ['capacity', 'detect', 'breaks'] },

    /* ---------------------------------------------------------------- pictures */
    { id: 'pichow', cat: 'Pictures', q: 'How is a secret hidden in a picture?', k: 'hide picture pixel colour color value method change',
      a: 'Each colour value of a pixel is a number from 0 to 255; changing it by 1 is invisible. In **PNG mode**, the secret is stored in those tiny changes, only in busy areas, in a random order, changing at most 1 value in every group of 7. The default **JPEG · WhatsApp-safe** mode instead nudges the picture\'s JPEG frequency values, so it survives chat apps.',
      part: 'pictures', rel: ['lsb', 'busy', 'matrix'] },
    { id: 'lsb', cat: 'Pictures', q: 'What is LSB?', k: 'lsb least significant bit last plain basic',
      a: 'LSB means **least significant bit**, the last bit of a number. Changing it moves a colour value by at most 1. Plain LSB writes one secret bit into every colour value from the top-left, which is easy to detect because the changes are packed together.',
      part: 'pictures', rel: ['pichow', 'busy', 'comparemethods'] },
    { id: 'busy', cat: 'Pictures', q: 'Why hide only in busy areas?', k: 'busy texture textured area areas tiles tile smooth sky why only half',
      a: 'In busy areas like leaves, waves or hair, a change of 1 blends into the texture; in a smooth sky it could stand out to detectors. The picture is cut into 8×8 tiles and only the busier half is used.',
      part: 'pictures', rel: ['matrix', 'plain', 'detect'] },
    { id: 'matrix', cat: 'Pictures', q: 'What is matrix embedding?', k: 'matrix embedding seven 7 group groups three 3 change one many pixel fewer',
      a: 'Colour values are put in groups of 7, numbered 1 to 7. XOR the numbers of the values whose last bit is 1: the 3-bit result is the hidden data. To make it say the 3 bits you want, you change **at most one** value by 1, about 41% fewer changes than plain LSB.',
      part: 'pictures', rel: ['xor', 'walk', 'busy'] },
    { id: 'xor', cat: 'Pictures', q: 'What is XOR?', k: 'xor exclusive',
      a: 'XOR compares two bits: same gives 0, different gives 1. It is used twice in Stego Studio: to read 3 bits from a group of 7 values (matrix embedding) and to split a secret into two random halves.',
      part: 'pictures', rel: ['matrix', 'split'] },
    { id: 'salt', cat: 'Pictures', q: 'Why a random order, and what is the salt?', k: 'random order salt scatter scattered positions which pixels',
      a: 'The **salt** is 16 random bytes chosen for every secret. Together with the password (if any), it decides the order in which pixel groups are used, so every picture uses different pixels spread over the whole image instead of packing them at the top.',
      part: 'pictures', rel: ['busy', 'header'] },
    { id: 'header', cat: 'Pictures', q: 'What is the header (ILAB)?', k: 'header ilab tag 43 bytes front',
      a: 'Before the secret, the app hides a 43-byte header: the tag ILAB, version, method, whether it is locked, the length, the salt, the nonce and a CRC. It sits in a fixed public order so the receiver can find it first. Downside: anyone with our code can read it.',
      part: 'pictures', rel: ['headerweak', 'salt'] },
    { id: 'capacity', cat: 'Pictures', q: 'How much can a picture hold?', k: 'capacity much hold fit bytes limit amount space secret large png',
      a: 'It depends on the format. **JPEG · WhatsApp-safe** (the default) holds about 1.3 KB. **PNG** holds about 0.64 bits per pixel: about 55 KB in a 960×720 picture and almost 1 MB in a 12-megapixel photo. The meter on the Hide page shows the exact amount before you type.',
      part: 'pictures', rel: ['size', 'chain', 'textcap'] },
    { id: 'size', cat: 'Pictures', q: 'Does any picture size work?', k: 'size any small large dimensions odd width height megapixel resolution 40 mb minimum upload',
      a: 'Yes, any width and height works (even odd ones like 37×251). Pictures smaller than about 25×25 are refused because they can hold nothing. The upper limits are 25 megapixels and 40 MB.',
      part: 'pictures', rel: ['capacity', 'plain'] },
    { id: 'plain', cat: 'Pictures', q: 'What if my picture is plain, not busy?', k: 'plain solid simple flat white black one colour screenshot not busy boring empty',
      a: 'It still works: the app uses the less-plain half anyway, and the eye still sees nothing. But detection tools find secrets more easily when there is no texture to hide in, so detailed photos are the safest choice.',
      part: 'pictures', rel: ['busy', 'detect', 'gallerysafe'] },
    { id: 'format', cat: 'Pictures', q: 'Which format should I use: PNG, BMP or JPEG?', k: 'format png bmp jpeg which best choose choice output save',
      a: '**JPEG · WhatsApp-safe** (the default): send it as a normal photo, even through chat apps; holds about 1.3 KB, but is much easier to detect. **PNG**: holds far more (about 55 KB), changes the picture the least and is hard to detect, but must be sent as a file. **BMP**: like PNG, with bigger files.',
      part: 'pictures', rel: ['jpegdetect', 'whatsapp', 'capacity'] },
    { id: 'jpeg', cat: 'Pictures', q: 'How does JPEG mode work?', k: 'jpeg mode qim dct compression frequency coefficients works',
      a: 'Chat apps re-compress photos, which would erase last-bit changes. So JPEG mode nudges the picture\'s JPEG frequency values (QIM on DCT coefficients) and repeats every bit with error correction. Big pictures are shrunk to at most 1024 px so chat apps do not resize them. It survives re-compression, but not resizing or cropping.',
      part: 'pictures', rel: ['format', 'jpegsetup'] },
    { id: 'jpegsetup', cat: 'Pictures', q: 'Does JPEG mode need any setup?', k: 'jpeg unavailable error jpegtool build setup install helper need',
      a: 'In the current version JPEG mode is built in and needs no setup. Older versions needed a helper program built on the server; if you still see a "not available" message, the server is running an older version.',
      part: 'pictures', rel: ['jpeg', 'run'] },
    { id: 'heic', cat: 'Pictures', q: 'Can I use iPhone (HEIC) photos?', k: 'heic iphone apple phone photo camera',
      a: 'Yes. A HEIC photo can be the starting picture; the result is saved as PNG, BMP or JPEG. Phone photos are turned upright first.',
      part: 'pictures', rel: ['format', 'size'] },
    { id: 'othermedia', cat: 'Pictures', q: 'Can I hide a secret in a video, audio or PDF?', k: 'video audio sound music mp3 mp4 wav pdf document gif other files media',
      a: 'Not in Stego Studio: it hides secrets in pictures (JPEG, PNG, BMP; HEIC photos as the starting picture) and in text. Steganography in audio and video exists, but it was outside this project.',
      part: 'pictures', rel: ['format', 'texthow'] },
    { id: 'grey', cat: 'Pictures', q: 'What about black-and-white pictures?', k: 'grey black white monochrome colour color',
      a: 'They stay black-and-white, so no stray colour gives the secret away. They hold about a third as much as a colour picture of the same size.',
      part: 'pictures', rel: ['capacity', 'plain'] },
    { id: 'visible', cat: 'Pictures', q: 'Can you see the change in the picture?', k: 'see visible look eye change human',
      a: 'Not by eye. In PNG, each changed value moves by at most 1 out of 255, and even a full picture scores above 60 dB in picture quality (above about 40 dB looks identical). JPEG · WhatsApp-safe changes more and scores about 40 dB, so faint changes can sometimes be seen.',
      part: 'pictures', rel: ['psnr', 'detect'] },
    { id: 'psnr', cat: 'Pictures', q: 'What is PSNR?', k: 'psnr quality db decibel decibels score measure',
      a: 'PSNR (Peak Signal-to-Noise Ratio) scores how close the new picture is to the original, in dB. Above about 40 dB the eye sees no difference. PNG stego pictures score about 60 to 80 dB; JPEG · WhatsApp-safe about 40 dB.',
      part: 'pictures', rel: ['visible', 'walk'] },
    { id: 'gallerysafe', cat: 'Pictures', q: 'Should I use the gallery pictures for a real secret?', k: 'gallery built pictures public own photo safe original compare',
      a: 'They work fine for practice, but they are public: anyone can compare your picture with the original and see every changed value. For a real secret, use your own detailed photo.',
      part: 'pictures', rel: ['plain', 'detect'] },
    { id: 'verify', cat: 'Pictures', q: 'Does the app check that the hidden secret works?', k: 'check verify self test works sure correct',
      a: 'Yes. Before giving you the picture, the app reads the secret back out of the finished file and checks it matches exactly.',
      part: 'pictures', rel: ['flow', 'reveal'] },

    /* ---------------------------------------------------------------- text */
    { id: 'texthow', cat: 'Text', q: 'How is a secret hidden in text?', k: 'text hide how works invisible sentence',
      a: 'The secret is turned into a string of **invisible Unicode characters**, spread out after the spaces of your sentence, a few after each space. The sentence looks exactly the same, but it gets longer.',
      part: 'text', rel: ['chars', 'arabic', 'textlonger'] },
    { id: 'chars', cat: 'Text', q: 'Which invisible characters are used?', k: 'invisible characters zero width unicode which u200b joiner separator four',
      a: 'Four of them, each standing for 2 bits: U+200B (00), U+200C (01), U+2060 (10) and U+2063 (11). They exist to control how letters join in languages like Arabic and Persian, and take no space on screen.',
      part: 'text', rel: ['arabic', 'texthow'] },
    { id: 'arabic', cat: 'Text', q: 'Does text hiding work in Arabic?', k: 'arabic persian language',
      a: 'Yes. If the sentence has Arabic letters, only two invisible characters are used (1 bit each), so they never break how Arabic letters join. It takes twice as many characters.',
      part: 'text', rel: ['chars', 'arabicui'] },
    { id: 'where', cat: 'Text', q: 'Where in the sentence is the secret placed?', k: 'where position first space spaces spread distributed insert place location hide',
      a: 'Spread out after the spaces of the sentence: the invisible characters are shared out, in order, a few after each space. A sentence with no spaces gets them at the end. (Older secrets were one run after the first word; Reveal still reads those.)',
      part: 'text', rel: ['textsurvive', 'texthow'] },
    { id: 'textlonger', cat: 'Text', q: 'Does the text get longer?', k: 'longer length count characters size bigger grow',
      a: 'Yes. Each secret byte adds 4 invisible characters (8 in Arabic). A 10-letter secret adds 72 characters, or 224 with a password. The visible words do not change, but a character counter would notice.',
      part: 'text', rel: ['textdetect', 'textcap'] },
    { id: 'textcap', cat: 'Text', q: 'How much can a sentence hold?', k: 'text capacity hold sentence much limit 65535 max long length',
      a: 'Up to 65,535 bytes of secret, whatever the sentence; even a one-word sentence can carry it. But a long secret makes the text much longer than it looks.',
      part: 'text', rel: ['textlonger', 'capacity'] },
    { id: 'textsurvive', cat: 'Text', q: 'Can I copy, paste or edit the stego text?', k: 'copy paste edit survive change modify type',
      a: 'Copy and paste works in many apps, and so do edits to visible letters, as long as no invisible character is deleted. Retyping the text by hand, deleting words, or apps that remove invisible characters destroy the secret.',
      part: 'labs', rel: ['breaks', 'where'] },
    { id: 'textwhy', cat: 'Text', q: 'Why invisible characters and not other text methods?', k: 'why choose chose chosen other text methods synonym whitespace spaces alternative instead zerowidth invisible characters',
      a: 'Other methods were researched: extra spaces at line ends (often deleted), synonym swaps (very little space) and a BERT language-model experiment (about 0.15 bits per word, meaning could change). Invisible characters keep the visible text untouched and hold far more.',
      part: 'text', rel: ['bert', 'comparemethods'] },
    { id: 'bert', cat: 'Text', q: 'What was the BERT experiment?', k: 'bert language model ai experiment machine learning word replacement',
      a: 'The team tested hiding bits by letting the BERT language model pick natural-sounding replacement words. It worked for short messages, but in one experiment it held only about 0.15 bits per word and sometimes changed the meaning, so it was not used in the app.',
      part: 'text', rel: ['textwhy'] },
    { id: 'textdetect', cat: 'Text', q: 'Can hidden text be detected?', k: 'text detect scanner found counter noticed',
      a: 'By people, no. By software, yes: a simple scanner that counts invisible characters finds every stego text. Text steganography hides the secret from readers, not from programs.',
      part: 'compare', rel: ['textlonger', 'detect'] },

    /* ---------------------------------------------------------------- password */
    { id: 'lockhow', cat: 'Password', q: 'How does the password lock work?', k: 'password lock encryption protect algorithm use',
      a: 'Your password and a random salt go through **scrypt** to make a 256-bit key, and the secret is encrypted with **AES-256-GCM**. For pictures, the password also decides which pixels hold the secret. The lock is on by default. Automatic mode uses the same lock with a random key kept by the server.',
      part: 'lock', rel: ['aes', 'auto', 'share'] },
    { id: 'aes', cat: 'Password', q: 'What is AES-256-GCM?', k: 'aes gcm 256 encryption algorithm cipher seal tag authentication',
      a: 'AES-256 is a strong, standard encryption method with a 256-bit key. GCM adds a 16-byte "seal" (authentication tag), so a wrong password or a single changed bit is detected and the secret is refused instead of showing garbage.',
      part: 'lock', rel: ['scrypt', 'wrong'] },
    { id: 'scrypt', cat: 'Password', q: 'What is scrypt?', k: 'scrypt key derivation slow function',
      a: 'scrypt turns a password into a 256-bit key. It is deliberately slow and memory-hungry, so trying millions of password guesses becomes very expensive.',
      part: 'lock', rel: ['aes', 'guess'] },
    { id: 'wrong', cat: 'Password', q: 'What happens with a wrong password?', k: 'wrong incorrect password mistake refuse refused error typo',
      a: 'Reveal refuses and shows nothing, because the AES-GCM seal does not match. After 5 wrong passwords in 15 minutes, the account has to wait before trying again.',
      part: 'lock', rel: ['guess', 'forgot'] },
    { id: 'forgot', cat: 'Password', q: 'What if I forget the password?', k: 'forget forgot lost recover reset password',
      a: 'The secret cannot be recovered by anyone, on purpose: the app never stores your password or the secret, so there is no back door. (In automatic mode there is no password to forget: the receiver just signs in.)',
      part: 'lock', rel: ['share', 'auto'] },
    { id: 'share', cat: 'Password', q: 'How should I share the password?', k: 'share send give password receiver friend email tell',
      a: 'Share it **another way** than the picture, for example by phone or in person. Never send the password together with the stego file. If the receiver has a Stego Studio account, automatic mode avoids sharing a password at all.',
      part: 'lock', rel: ['auto', 'forgot', 'lockhow'] },
    { id: 'lockoff', cat: 'Password', q: 'What if I turn the lock off?', k: 'nopassword off optional disable unprotected',
      a: 'With automatic mode off, you can switch off "Manual password protection". The secret is then only hidden, not protected: anyone with the app can reveal it, and it is checked only by a CRC, which an attacker can fool. The page warns you.',
      part: 'lock', rel: ['crc', 'birthday'] },
    { id: 'pwstored', cat: 'Password', q: 'Is my password stored or encrypted?', k: 'password stored saved hashed account store encrypted database',
      a: 'Your **account** password is stored only as a hash (scrambled one way). The password you use to lock a secret is **never stored at all**: it is only turned into a key while hiding or revealing.',
      part: 'lock', rel: ['server', 'forgot'] },
    { id: 'crc', cat: 'Password', q: 'What is CRC?', k: 'crc checksum check value 32',
      a: 'CRC-32 is a 32-bit check value that detects accidental damage. It has no key, so it does not stop someone from changing the secret on purpose. That is why the password lock matters.',
      part: 'lock', rel: ['birthday', 'lockoff'] },
    { id: 'birthday', cat: 'Password', q: 'What is the birthday attack?', k: 'birthday attack paradox collision',
      a: 'Like the "birthday paradox" (23 people likely share a birthday), two messages with the same 32-bit CRC appear after only about 80,000 tries, not 4.3 billion. The team\'s tests used this to swap an unlocked secret for a fake one that still passed the check. Locked secrets are safe.',
      part: 'lock', rel: ['crc', 'lockoff'] },
    { id: 'guess', cat: 'Password', q: 'Can someone guess my password?', k: 'guess brute force try attempts limit crack hack',
      a: 'The website allows only 5 wrong tries in 15 minutes per account, and scrypt makes every guess slow. Someone with a copy of the file can still guess offline, so a long password is the real protection.',
      part: 'lock', rel: ['scrypt', 'wrong'] },
    { id: 'auto', cat: 'Password', q: 'What is automatic recipient protection?', k: 'automatic receiver email nopassword share sharing kdc',
      a: 'An option on Hide for sending to another Stego Studio account without sharing a password. You type the receiver\'s registered e-mail; the server makes a random 256-bit key, locks the secret with it (same scrypt + AES-256-GCM), and stores the key encrypted for that receiver only. The receiver signs in and reveals with the password box blank.',
      part: 'lock', rel: ['autotrust', 'inbox', 'autolimits'] },
    { id: 'autotrust', cat: 'Password', q: 'In automatic mode, can the server read my secret?', k: 'automatic server read trust trusted e2e see admin',
      a: 'Yes, it could: the server holds the keys, so this is a trusted-server design, not end-to-end encryption. Anyone else who gets the picture or text, even another signed-in user, cannot unlock it. For full privacy, use a normal password shared another way.',
      part: 'lock', rel: ['auto', 'share'] },
    { id: 'inbox', cat: 'Password', q: 'What is the Inbox?', k: 'inbox received copy messages from sender',
      a: 'In automatic mode, the sender can also put a copy of the stego picture or text in the receiver\'s Inbox on the Reveal page. Each message starts with "From:" and the sender\'s account. Without that option, only the encrypted key is stored.',
      part: 'lock', rel: ['auto', 'autotrust'] },
    { id: 'autolimits', cat: 'Password', q: 'What are the limits of automatic mode?', k: 'automatic limits limitations split spread self destruct same server one',
      a: 'Both people must use the same Stego Studio server; it works for one picture or one text (no split, spread or self-destruct yet); and the server is trusted with the keys. Like any lock, it hides what the secret says, not that a secret exists.',
      part: 'lock', rel: ['auto', 'autotrust'] },

    /* ---------------------------------------------------------------- extra options */
    { id: 'destruct', cat: 'Extra options', q: 'How does self-destruct work?', k: 'self destruct expire date timer delete automatically',
      a: 'With a password, a secret can expire after 1 hour, 1 day, 7 days or 30 days. The date is hidden inside the encrypted part, and after it Reveal refuses the secret. (Not available in automatic mode yet.)',
      part: 'extras', rel: ['destructlock', 'lockhow'] },
    { id: 'destructlock', cat: 'Extra options', q: 'Why does self-destruct need a password?', k: 'self destruct need password lock why require',
      a: 'Without encryption, anyone could edit the hidden date and recompute the CRC, so the secret would never expire. Inside AES-GCM, changing even one bit of the date breaks the seal. (The date is checked by the website, not by the maths.)',
      part: 'extras', rel: ['destruct', 'aes'] },
    { id: 'split', cat: 'Extra options', q: 'What does "split into two pictures" do?', k: 'split two pictures halves half both',
      a: 'The secret becomes two halves, each hidden in its own picture. Picture 1 holds a random pad R, picture 2 holds secret XOR R. Only both together give the secret; Reveal accepts them in any order.',
      part: 'extras', rel: ['onehalf', 'xor', 'chain'] },
    { id: 'onehalf', cat: 'Extra options', q: 'What if someone gets only one of the two split pictures?', k: 'one half alone only intercept noise random pad useless',
      a: 'They learn nothing: one half alone is pure random noise, like a one-time pad. Try the "Split it" demo in Part 5 to see it.',
      part: 'extras', rel: ['split', 'xor'] },
    { id: 'chain', cat: 'Extra options', q: 'What does "add another picture" do?', k: 'add another more several spread pieces chain long too',
      a: 'When a secret is too long for one picture, it is cut into numbered pieces over up to 10 pictures. Reveal puts them back in order, whatever order you upload them, and says which one is missing ("Add picture 2 of 3").',
      part: 'extras', rel: ['capacity', 'split'] },
    { id: 'qr', cat: 'Extra options', q: 'What is the QR code option?', k: 'qr code scan phone camera',
      a: 'Stego text can be shown as a QR code to scan with a phone and paste into Reveal. Each invisible character takes 3 bytes in the code, so only short secrets fit.',
      part: 'extras', rel: ['texthow', 'textlonger'] },

    /* ---------------------------------------------------------------- website */
    { id: 'learntab', cat: 'The website', q: 'What is in the Learn tab?', k: 'learn tab parts this page contents',
      a: 'Ten short parts: the basics, pictures, text, the password lock, extra options, a step-by-step walkthrough, two labs, comparisons and limits, a quiz, and this Ask assistant. Use the numbered buttons at the top, or Back/Next at the bottom.',
      part: 'basics', rel: ['walk', 'labs', 'quizq'] },
    { id: 'mustlearn', cat: 'The website', q: 'Do I have to do the Learn tab first?', k: 'have must required mandatory first start welcome skip need learn',
      a: 'No. The first time an account signs in, it opens on Learn with a welcome, because it is the best place to start. You can press "Skip for now" and go straight to Hide, and come back to Learn any time from the menu.',
      part: 'basics', rel: ['learntab', 'use'] },
    { id: 'walk', cat: 'The website', q: 'What does the step-by-step walkthrough show?', k: 'step by walkthrough show demo watch example',
      a: 'It runs the real Hide code on your picture (in PNG mode) or sentence and shows every step: the secret as bits, the header, the busy areas, the real groups of 7 values before and after, which pixels changed, the quality score, and the secret being read back.',
      part: 'walk', rel: ['matrix', 'labs'] },
    { id: 'history', cat: 'The website', q: 'What does the History tab show?', k: 'history log save previous activity list see',
      a: 'Every hide and reveal you did, including failures like a wrong password: date, picture or text, method, file names, length, locked or not, and whether it was split, spread or set to self-destruct. You can filter it, delete entries or export it to CSV.',
      part: 'basics', rel: ['histprivacy'] },
    { id: 'histprivacy', cat: 'The website', q: 'Does History save my secret?', k: 'history save secret privacy content',
      a: 'No, only its length. Saving secrets in a log would defeat the purpose of hiding them.',
      part: 'basics', rel: ['server', 'history'] },
    { id: 'gallery', cat: 'The website', q: 'What is the Gallery?', k: 'gallery tab pictures built own saved',
      a: 'The Gallery has 10 built-in cover pictures plus your own saved pictures, so you can hide a secret without uploading one each time.',
      part: 'pictures', rel: ['gallerysafe', 'capacity'] },
    { id: 'xray', cat: 'The website', q: 'What is the X-ray view?', k: 'xray show view layer bits last',
      a: 'X-ray, on the Hide and Reveal pages, shows the layer of last bits of a picture, so you can see where the secret went.',
      part: 'pictures', rel: ['walk', 'lsb'] },
    { id: 'testingtab', cat: 'The website', q: 'What is the Testing tab?', k: 'testing tab tests run live',
      a: 'The Testing tab runs the team\'s automated tests live, shows demos of the damage test and the birthday attack, and runs every detector the team built on one picture or text. The Learn labs explain; the Testing tab proves.',
      part: 'labs', rel: ['tests', 'detect'] },
    { id: 'settings', cat: 'The website', q: 'What can I change in Settings?', k: 'settings dark mode accent profile name preferences theme',
      a: 'Your name, password and profile picture, dark mode, accent colour, the language (English or Arabic), and deleting your account.',
      part: 'basics', rel: ['arabicui', 'account'] },
    { id: 'arabicui', cat: 'The website', q: 'Is the website available in Arabic?', k: 'arabic website translate translation right left rtl switch',
      a: 'Yes. In Settings you can switch the website to Arabic (right-to-left). The Learn, History and Testing tabs stay in English. Text hiding itself also works with Arabic sentences.',
      part: 'text', rel: ['arabic', 'settings'] },
    { id: 'account', cat: 'The website', q: 'Do I need an account?', k: 'account sign up login register verification code',
      a: 'Yes, you sign up with an e-mail and a password. Once the server is set up to send e-mails, new accounts get a 6-digit code to prove the e-mail is theirs. Wrong sign-in passwords are limited like wrong Reveal passwords.',
      part: 'basics', rel: ['pwstored', 'settings'] },

    /* ---------------------------------------------------------------- labs & security */
    { id: 'labs', cat: 'Labs & security', q: 'What do the labs do?', k: 'labs lab experiment try',
      a: 'Part 7 has two labs: "Can it be detected?" attacks a hidden secret with the chi-square detector, comparing plain LSB with Stego Studio\'s PNG mode. "What breaks the secret?" applies everyday changes (JPEG, resizing, cropping...) to PNG and JPEG · WhatsApp-safe pictures and checks if the secret survives.',
      part: 'labs', rel: ['chi', 'breaks'] },
    { id: 'chi', cat: 'Labs & security', q: 'What is the chi-square attack?', k: 'chi square attack westfeld pairs',
      a: 'A classic detector: LSB hiding makes pairs of values like 100 and 101 almost equally common. The attack reads the picture from the top and measures how "suspiciously equal" the pairs are. It catches plain LSB easily but barely sees Stego Studio\'s scattered changes.',
      part: 'labs', rel: ['detect', 'labs'] },
    { id: 'detect', cat: 'Labs & security', q: 'Can someone detect my hidden secret?', k: 'detect find attacker steganalysis caught tell suspect',
      a: 'Harder than with textbook methods: in the team\'s tests on real photos, classic detectors caught plain LSB in up to 100% of pictures but Stego Studio\'s PNG mode in about 16 to 37% at the largest size. Smaller secrets are harder to detect. But someone with our code can always read the public header.',
      part: 'labs', rel: ['headerweak', 'chi', 'undetectable'] },
    { id: 'headerweak', cat: 'Labs & security', q: 'Can someone tell a file holds a secret without the password?', k: 'tell without password know exists header public format signature fact',
      a: 'Yes, if they have our code: the 43-byte picture header (and the text tags DS/DL) is public by design, so it shows that a secret exists and how long it is, even when locked. The password protects the content, not the fact that there is a secret. A future fix is to hide the header with the password too.',
      part: 'compare', rel: ['header', 'detect', 'future'] },
    { id: 'jpegdetect', cat: 'Labs & security', q: 'Is JPEG mode harder or easier to detect than PNG?', k: 'jpeg png detect easier harder safer which compare whatsapp safe',
      a: 'Easier. To survive chat apps, JPEG · WhatsApp-safe changes the picture far more: about 34 to 40 dB of picture quality, against 60 to 90 dB in PNG mode, even for a 2-letter secret. Use JPEG only when the picture must survive a chat app; otherwise send a PNG as a file.',
      part: 'compare', rel: ['format', 'psnr', 'detect'] },
    { id: 'censor', cat: 'Labs & security', q: 'Can someone destroy my secret without finding it?', k: 'censor wipe destroy without finding active warden randomise random last bits',
      a: 'Yes. A censor can randomise the last bit of every value in every picture: invisible to people, and it destroys every PNG or BMP secret without ever finding it. Only the JPEG mode survives that. The Testing tab has a "wipe it like a censor" button to try it.',
      part: 'compare', rel: ['breaks', 'jpeg'] },
    { id: 'ml', cat: 'Labs & security', q: 'Can machine learning detect it?', k: 'machine learning ai neural network deep model trained spam classifier',
      a: 'The team tested only classic detectors (chi-square, RS, SPA and WS). Machine-learning detectors, trained on thousands of pictures, are much stronger, so our method is probably easier to detect than the team\'s results show.',
      part: 'compare', rel: ['detect', 'undetectable'] },
    { id: 'steganalysis', cat: 'Labs & security', q: 'What is steganalysis?', k: 'steganalysis',
      a: 'Steganalysis is the science of detecting hidden messages, the opposite of steganography. The chi-square attack, RS analysis, SPA and WS are classic examples; modern ones use machine learning.',
      part: 'labs', rel: ['chi', 'detect'] },
    { id: 'breaks', cat: 'Labs & security', q: 'What destroys a hidden secret?', k: 'break robust robustness resize crop rotate change filter brightness screenshot',
      a: 'Resizing, cropping, rotating, brightness changes, filters and screenshots destroy any picture secret. JPEG conversion destroys a PNG secret, but JPEG · WhatsApp-safe survives it. For text: deleting invisible characters or retyping. Accidental damage never gives a wrong secret; Reveal refuses instead.',
      part: 'labs', rel: ['whatsapp', 'textsurvive'] },
    { id: 'whatsapp', cat: 'Labs & security', q: 'Can I send the picture on WhatsApp or Instagram?', k: 'chatapp send share social media post platform',
      a: 'Yes, if you hide it as **JPEG · WhatsApp-safe** (the default): it is built to survive chat apps re-compressing photos, though it is easier to detect. A **PNG or BMP** must be sent as a file (in WhatsApp: as a Document), because chat apps convert photos to JPEG, which erases a PNG secret.',
      part: 'labs', rel: ['jpegdetect', 'format', 'breaks'] },
    { id: 'undetectable', cat: 'Labs & security', q: 'Is Stego Studio secure and undetectable?', k: 'undetectable secure perfect impossible completely totally hide',
      a: 'No method is undetectable. Stego Studio\'s PNG mode resists classic detectors much better than plain LSB, but JPEG · WhatsApp-safe is easy to detect, machine-learning detectors are stronger, and anyone with our code can read the public header. The password keeps the content safe.',
      part: 'compare', rel: ['jpegdetect', 'ml', 'headerweak'] },
    { id: 'hardening', cat: 'Labs & security', q: 'How could it be made harder to detect?', k: 'harder detect hardening plus minus matching stronger resist',
      a: 'The team tested "±1" changes (adding or subtracting 1 at random instead of flipping the last bit). It made every classic detector close to guessing, without changing quality or capacity. It is recommended as a future improvement.',
      part: 'compare', rel: ['future', 'detect'] },
    { id: 'comparemethods', cat: 'Labs & security', q: 'How does it compare to other hiding methods?', k: 'compare methods better plain f5 uniward other ways',
      a: 'Versus plain LSB: our PNG method holds about a fifth as much, but changes about 41% fewer values and is much harder to detect. Research methods like F5 or J-UNIWARD are harder still. Our JPEG · WhatsApp-safe mode survives JPEG re-saving, which plain LSB does not.',
      part: 'compare', rel: ['lsb', 'compareapps'] },
    { id: 'compareapps', cat: 'Labs & security', q: 'How is it different from other steganography apps?', k: 'apps tools openstego steghide stegonline stegcloak snow existing different unique special',
      a: 'Tools like OpenStego, Steghide, StegCloak and SNOW work, but most are "black boxes" with no explanation. Stego Studio adds a step-by-step walkthrough on the real code, labs, a gallery, an X-ray view, a history, self-destruct, split and multi-picture secrets.',
      part: 'compare', rel: ['comparemethods', 'learntab'] },
    { id: 'limits', cat: 'Labs & security', q: 'What are the limitations and weaknesses?', k: 'limitations limits limit weakness weaknesses problems disadvantages cons downsides bad',
      a: 'No method is undetectable; the public header shows a secret exists; JPEG · WhatsApp-safe is easy to detect; edited or resized pictures lose the secret, and a censor can wipe PNG secrets; invisible characters can be found or stripped; gallery pictures are public; split or spread secrets need every picture; and automatic mode trusts the server with the keys.',
      part: 'compare', rel: ['undetectable', 'breaks', 'future'] },

    /* ---------------------------------------------------------------- project */
    { id: 'team', cat: 'Project', q: 'Who built which part?', k: 'team who built members made worked parts responsible did',
      a: 'Member 1: picture hiding. Member 2: text hiding and its research. Member 3: the website and its extra options. Member 4: the Learn tab, labs, History and research on similar apps. Member 5: testing, detection experiments and the birthday attack.',
      part: 'basics', rel: ['tech', 'course'] },
    { id: 'tech', cat: 'Project', q: 'What technologies were used?', k: 'technology technologies python flask programming language written code stack libraries tools',
      a: 'Python with Flask for the website, SQLite for accounts and history, NumPy and Pillow for pictures, the cryptography library for scrypt and AES-GCM, segno for QR codes, and HTML, CSS and JavaScript for the pages.',
      part: 'basics', rel: ['run', 'team'] },
    { id: 'run', cat: 'Project', q: 'How do I run the app on my computer?', k: 'run install start launch computer setup laptop locally',
      a: 'With Python 3.11+, open the "Member 3" folder, create a virtual environment, run pip install -r requirements.txt, then python app.py, and open http://127.0.0.1:5000. The main README has the exact commands.',
      part: 'basics', rel: ['tech', 'jpegsetup'] },
    { id: 'tests', cat: 'Project', q: 'How was it tested?', k: 'tested tests testing unit automated number checks',
      a: 'With automated tests: over 260 tests covering both algorithms, the website and its extras, History, detection and the birthday attack maths, and the Learn tab has its own tests. They can be run live from the Testing tab.',
      part: 'labs', rel: ['testingtab', 'detect'] },
    { id: 'course', cat: 'Project', q: 'Which course is this for?', k: 'course eece 455 632 17 professor class university',
      a: 'EECE 455/632, Fall 2026, Project 17: Steganography (Message and Image). The task: let a user hide a message in a text or image carrier, research the methods for each, and implement the best ones.',
      part: 'basics', rel: ['app', 'team'] },
    { id: 'future', cat: 'Project', q: 'What could be improved in the future?', k: 'future improve improvement next better public key',
      a: 'Hide the header with the password so locked secrets cannot be spotted; use ±1 changes to resist detectors; and use public-key encryption so users do not need to share a password at all.',
      part: 'compare', rel: ['headerweak', 'hardening'] },

    /* ---------------------------------------------------------------- small talk */
    { id: 'hello', cat: null, q: 'Hello', k: 'hello hi hey salam marhaba morning evening',
      a: 'Hi! Ask me anything about Stego Studio, for example how the password lock works or how much a picture can hold.', part: null, rel: ['what', 'use', 'lockhow'] },
    { id: 'thanks', cat: null, q: 'Thank you', k: 'thanks thank merci shukran great cool nice perfect ok okay',
      a: 'You are welcome! Ask another question any time.', part: null, rel: ['quizq', 'limits'] },
    { id: 'help', cat: null, q: 'What can I ask?', k: 'help ask questions topics options can',
      a: 'Anything about the project: how hiding works in pictures and text, the password lock, the extra options, detection, what breaks a secret, the website\'s tabs, the team and how to run it. Tap "Browse all questions" to see them all.',
      part: null, rel: ['what', 'pichow', 'lockhow'] },
    { id: 'quizq', cat: null, q: 'Is there a quiz?', k: 'quiz test myself practice exam',
      a: 'Yes, Part 9 has a quiz: 5 questions picked at random from 22, with the answers shuffled, so every try is different. Each answer explains why and links to the part that covers it.', part: 'quiz', rel: ['learntab'] },
  ];

  const PART_TITLES = { basics: 'The basics', pictures: 'Pictures', text: 'Text', lock: 'Password lock', extras: 'Extra options',
    walk: 'Step by step', labs: 'Labs', compare: 'Compare & limits', quiz: 'Quiz', ask: 'Ask a question' };
  const PART_NUM = { basics: 1, pictures: 2, text: 3, lock: 4, extras: 5, walk: 6, labs: 7, compare: 8, quiz: 9, ask: 10 };
  const STARTERS = ['what', 'pichow', 'lockhow', 'auto', 'detect', 'whatsapp', 'split', 'compareapps'];

  /* ---------------------------------------------------------------- matching */
  const STOP = new Set(('a an the is are was were be been being do does did doing i me my mine you your it its this that these those ' +
    'of to in on for with and or but how what which whom when can could would should will shall may might must ' +
    'about please tell explain mean means meaning our we us there their they them as at by from into if so than then too very ' +
    'just get got gets give some any all also has have had not no yes am im ill id ive dont doesnt cant isnt does whats hows make makes made simply simple simplest basically briefly short quick quickly exactly actually really ' +
    'thing things stuff like want know need one way work works working happen happens happened').split(' '));
  // Phrases first (before splitting into words), then single-word synonyms.
  const PHRASES = [
    [/x[\s-]?ray/g, 'xray'], [/chi[\s-]?squared?|chi2|χ2/g, 'chi square'], [/self[\s-]?destruct\w*/g, 'self destruct'],
    [/one[\s-]?time[\s-]?pad/g, 'pad'], [/zero[\s-]?width/g, 'zerowidth invisible'], [/black[\s-]?and[\s-]?white|b\s?&\s?w/g, 'grey'],
    [/least[\s-]?significant[\s-]?bits?/g, 'lsb'], [/step[\s-]?by[\s-]?step/g, 'step walkthrough'], [/sign[\s-]?(up|in)|log[\s-]?in/g, 'account'],
    [/aes[\s-]?(256)?[\s-]?gcm|aes[\s-]?256/g, 'aes'], [/crc[\s-]?32/g, 'crc'], [/stego\s?studio/g, 'stegostudio'],
    [/100\s?%|\b(100|hundred)\s?percent|fully hidden|completely hidden|totally hidden/g, 'undetectable'], [/\b(same as|vs\.?|versus|compared? to)\b/g, 'difference'],
    [/(social|chat)[\s-]?(media|apps?)/g, 'chatapp'], [/automatic\s+(recipient\s+)?protection|auto[\s-]?mode|automatic\s+mode/g, 'automatic'], [/end[\s-]?to[\s-]?end|e2ee?/g, 'e2e'], [/\b(not|isnt|doesnt|wont|cant|cannot)\s+(working|work|available|load\w*|show\w*|open\w*)/g, 'unavailable'],
    [/\b(without|no need to|no need for)\s+(sharing|giving|sending|telling)\s+(a\s+|any\s+|the\s+)?(password|key)|\bno\s+shared\s+password/g, 'automatic'],
    [/\b(no|without)\s+(a\s+|any\s+|the\s+)?(password|lock)|\b(turn|switch)\w*\s+(the\s+)?(lock|password)\s+off|unlocked/g, 'nopassword'], [/\bpng\b/g, 'png'], [/e[\s-]?mail/g, 'email'], [/\bu\+?200b\b/g, 'u200b'],
    [/\b(\d+)\s?x\s?(\d+)\b/g, 'size dimensions'], [/mega[\s-]?pixels?|\bmp\b/g, 'megapixel'], [/brute[\s-]?force/g, 'brute force'],
  ];
  const SYN = {
    image: 'picture', images: 'picture', photo: 'picture', photos: 'picture', pic: 'picture', pics: 'picture', pictures: 'picture', img: 'picture', imgs: 'picture', photograph: 'picture', cover: 'carrier',
    pwd: 'password', pass: 'password', passcode: 'password', passphrase: 'password', passwords: 'password', key: 'password',
    encrypt: 'encryption', encrypted: 'encryption', encrypting: 'encryption', cipher: 'encryption', crypto: 'encryption', cryptography: 'encryption', scramble: 'encryption',
    detect: 'detect', detected: 'detect', detection: 'detect', detecting: 'detect', detector: 'detect', detectors: 'detect', discover: 'detect', catch: 'detect', caught: 'detect', spot: 'detect', noticed: 'detect', notice: 'detect', identify: 'detect', expose: 'detect',
    hide: 'hide', hidden: 'hide', hiding: 'hide', hides: 'hide', embed: 'hide', embeds: 'hide', conceal: 'hide', concealed: 'hide', put: 'hide', placed: 'hide',
    save: 'save', saved: 'save', saves: 'save', saving: 'save', keep: 'save', keeps: 'save', kept: 'save', store: 'save', stores: 'save', stored: 'save', storing: 'save', record: 'save', records: 'save',
    click: 'press', clicking: 'press', tap: 'press', button: 'press', site: 'website', web: 'website', interface: 'website', ui: 'website', webpage: 'website',
    anyone: 'people', someone: 'people', person: 'people', somebody: 'people', usage: 'use', using: 'use', uses: 'use', used: 'use',
    reveal: 'reveal', revealing: 'reveal', reveals: 'reveal', extract: 'reveal', extraction: 'reveal', decode: 'reveal', decoding: 'reveal', retrieve: 'reveal', unhide: 'reveal', decrypt: 'reveal',
    message: 'secret', messages: 'secret', msg: 'secret', secrets: 'secret', data: 'secret', information: 'secret', info: 'secret',
    sentence: 'text', sentences: 'text', texts: 'text', words: 'text', paragraph: 'text', string: 'text',
    hold: 'capacity', holds: 'capacity', fit: 'capacity', fits: 'capacity', room: 'capacity', space: 'capacity', storage: 'capacity',
    big: 'large', huge: 'large', bigger: 'large', larger: 'large', tiny: 'small', little: 'small', smaller: 'small',
    destroy: 'break', destroyed: 'break', destroys: 'break', lose: 'break', lost: 'break', loses: 'break', breaks: 'break', broken: 'break', damage: 'break', damaged: 'break', ruin: 'break', ruined: 'break', erase: 'break', erased: 'break', survive: 'break', survives: 'break', kill: 'break',
    expire: 'expire', expires: 'expire', expiry: 'expire', expiration: 'expire', expired: 'expire', timer: 'expire', disappear: 'expire',
    max: 'capacity', maximum: 'capacity',
    stego: 'steganography', stegano: 'steganography', stegnography: 'steganography',
    change: 'change', changed: 'change', changes: 'change', changing: 'change', modify: 'change', modified: 'change', modifies: 'change', alter: 'change', altered: 'change', edit: 'change', edited: 'change', edits: 'change', editing: 'change',
    resize: 'resize', resized: 'resize', resizing: 'resize', scale: 'resize', scaled: 'resize', shrink: 'resize', compress: 'compression', compressed: 'compression',
    past: 'previous', previous: 'previous', earlier: 'previous', old: 'previous', before: 'previous',
    pick: 'choose', picking: 'choose', select: 'choose', selected: 'choose', choosing: 'choose', chose: 'choose', chosen: 'choose', prefer: 'choose',
    'العربية': 'arabic', 'عربي': 'arabic', 'عربية': 'arabic', 'بالعربي': 'arabic', 'بالعربية': 'arabic',
    persian: 'arabic', farsi: 'arabic', arab: 'arabic',
    whatsapp: 'chatapp', instagram: 'chatapp', telegram: 'chatapp', facebook: 'chatapp', messenger: 'chatapp', snapchat: 'chatapp', twitter: 'chatapp', discord: 'chatapp', signal: 'chatapp', imessage: 'chatapp',
    safe: 'secure', security: 'secure', secured: 'secure', protected: 'secure', protect: 'secure', protection: 'secure', private: 'secure',
    jpg: 'jpeg', jpegs: 'jpeg', gray: 'grey', greyscale: 'grey', grayscale: 'grey', monochrome: 'grey',
    color: 'colour', colors: 'colour', colours: 'colour', pixels: 'pixel',
    tab: 'tab', page: 'tab', section: 'tab', screen: 'tab',
    members: 'team', member: 'team', group: 'group', groups: 'group', creators: 'team', authors: 'team',
    forgotten: 'forget', forgetting: 'forget', remember: 'forget',
    hack: 'crack', hacker: 'crack', attacker: 'attacker', attackers: 'attacker', attack: 'attack', attacks: 'attack', enemy: 'attacker', hacking: 'crack',
    wrongly: 'wrong', incorrect: 'wrong', mistyped: 'wrong',
    visible: 'visible', invisible: 'invisible', noticeable: 'visible', see: 'see', seen: 'see', look: 'see', looks: 'see',
    length: 'length', long: 'long', longer: 'longer',
    secure: 'secure',
  };
  const stem = (w) => {
    if (w.length > 5 && w.endsWith('ing')) return w.slice(0, -3);
    if (w.length > 4 && w.endsWith('ed')) return w.slice(0, -2);
    if (w.length > 5 && w.endsWith('sses')) return w.slice(0, -2);
    if (w.length > 4 && w.endsWith('es') && !w.endsWith('ses')) return w.slice(0, -2);
    if (w.length > 3 && w.endsWith('s') && !w.endsWith('ss') && !w.endsWith('us')) return w.slice(0, -1);
    return w;
  };
  function words(text) {
    let s = String(text || '').toLowerCase().normalize('NFKC').replace(/[’']/g, '');
    for (const [re, rep] of PHRASES) s = s.replace(re, ` ${rep} `);
    return s.replace(/[^a-z0-9\u0600-\u06ff+]+/g, ' ').split(' ').filter(Boolean);
  }
  function norm(w) {
    if (SYN[w]) return SYN[w];
    const st = stem(w);
    return SYN[st] || st;
  }
  const tokens = (text) => words(text).filter(w => !STOP.has(w)).map(norm).filter(w => w && !STOP.has(w));

  // Index: each entry's key words (from k and q), weighted by how rare they are across all entries.
  const ENTRIES = KB.map(e => ({ ...e, title: new Set(tokens(e.q)), keys: new Set([...tokens(e.k), ...tokens(e.q)]) }));
  const DF = new Map();
  ENTRIES.forEach(e => e.keys.forEach(t => DF.set(t, (DF.get(t) || 0) + 1)));
  const N = ENTRIES.length;
  const idf = (t) => 1 + Math.log(N / (DF.get(t) || N));
  const VOCAB = [...DF.keys()];
  const BY_ID = Object.fromEntries(ENTRIES.map(e => [e.id, e]));

  function editDistance(a, b, max) {
    if (Math.abs(a.length - b.length) > max) return max + 1;
    let prev = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
      const cur = [i];
      let best = i;
      for (let j = 1; j <= b.length; j++) {
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        best = Math.min(best, cur[j]);
      }
      if (best > max) return max + 1;
      prev = cur;
    }
    return prev[b.length];
  }
  // A word we don't know is matched to the closest known word if it is a small typo ("pasword", "stegonography").
  function fixTypo(t) {
    if (DF.has(t) || t.length < 5 || /\d/.test(t)) return t;
    const max = t.length >= 9 ? 2 : 1;
    let best = null, bestD = max + 1;
    for (const v of VOCAB) {
      if (Math.abs(v.length - t.length) > max) continue;
      const d = editDistance(t, v, max);
      if (d < bestD || (d === bestD && best && (DF.get(v) || 0) < (DF.get(best) || 0))) { best = v; bestD = d; }
    }
    return best || t;
  }

  /** Ranks every answer for a question. Returns [{entry, score}] best first. */
  function rank(question) {
    const q = [...new Set(tokens(question).map(fixTypo))];
    if (!q.length) return [];
    const qWeight = q.reduce((s, t) => s + (DF.has(t) ? idf(t) : 1.5), 0);
    return ENTRIES.map(e => {
      let hit = 0, hits = 0;
      for (const t of q) if (e.keys.has(t)) { hit += idf(t); hits++; }
      if (!hits) return { entry: e, score: 0 };
      const coverQ = hit / qWeight;                  // how much of the question this answer explains
      const coverE = hits / Math.min(e.keys.size, 6); // how many of the answer's own key words were asked about
      let inTitle = 0;
      for (const t of e.title) if (q.includes(t)) inTitle++;
      const coverT = e.title.size ? inTitle / e.title.size : 0; // how close the question is to this answer's own question
      return { entry: e, score: hit * (0.55 + 0.45 * coverQ) + 1.2 * Math.min(coverE, 1) + 1.5 * coverT };
    }).filter(r => r.score > 0).sort((a, b) => b.score - a.score);
  }
  const MIN_SCORE = 3.2;
  /** The best answer, or null if nothing matches well enough. */
  function answer(question) {
    const r = rank(question);
    if (!r.length || r[0].score < MIN_SCORE) return { entry: null, suggestions: r.slice(0, 3).map(x => x.entry) };
    // Off-topic guard: if words we have never heard of ("pizza", "weather") make up most of the question,
    // a match on one common word ("best") is a coincidence, not an answer.
    const q = [...new Set(tokens(question).map(fixTypo))];
    // (Arabic words are not counted as off-topic: they are simply not understood.)
    const unknown = q.filter(t => !DF.has(t) && !/[\u0600-\u06ff]/.test(t)).length, matched = q.filter(t => r[0].entry.keys.has(t)).length;
    if (unknown && matched <= unknown && matched < 2) return { entry: null, suggestions: [] };
    const close = r.slice(1, 4).filter(x => x.score >= r[0].score * 0.8 && x.entry.cat).map(x => x.entry);
    return { entry: r[0].entry, alternatives: close.slice(0, 2) };
  }

  /* ---------------------------------------------------------------- chat window (browser only) */
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const rich = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/\*(.+?)\*/g, '<i>$1</i>');
  const chip = (e) => `<button type="button" class="m4-chip-q" data-m4-q="${esc(e.id)}">${esc(e.q)}</button>`;

  function init(box) {
    if (!box || box.dataset.ready) return;
    box.dataset.ready = '1';
    const chat = box.querySelector('[data-m4-chat]'), form = box.querySelector('[data-m4-askform]'),
      input = box.querySelector('[data-m4-askin]'), sugg = box.querySelector('[data-m4-suggest]');

    const scroll = () => { chat.scrollTop = chat.scrollHeight; };
    function say(html, who) {
      const div = document.createElement('div');
      div.className = `m4-msg ${who}`;
      div.innerHTML = html;
      chat.appendChild(div); scroll();
      return div;
    }
    function reply(question, fromChip) {
      say(esc(question), 'me');
      const res = fromChip ? { entry: BY_ID[fromChip], alternatives: [] } : answer(question);
      if (res.entry) {
        const e = res.entry;
        const more = e.part && e.part !== 'ask'
          ? `<button type="button" class="m4-linkbtn" data-m4-go="${e.part}">Read more: Part ${PART_NUM[e.part]}, ${esc(PART_TITLES[e.part])} →</button>` : '';
        const rel = (e.rel || []).map(id => BY_ID[id]).filter(Boolean);
        const alts = (res.alternatives || []).filter(a => !rel.includes(a) && a !== e);
        say(`<p>${rich(e.a)}</p>${more}` +
          (alts.length ? `<div class="m4-related"><span>Or did you mean:</span>${alts.map(chip).join('')}</div>` : '') +
          (rel.length ? `<div class="m4-related"><span>Related:</span>${rel.map(chip).join('')}</div>` : ''), 'bot');
      } else {
        const s = (res.suggestions && res.suggestions.length ? res.suggestions : STARTERS.slice(0, 3).map(id => BY_ID[id])).filter(x => x.cat);
        say(`<p>I'm not sure I understood that. I can answer questions about Stego Studio and steganography. Did you mean one of these?</p>` +
          `<div class="m4-related">${(s.length ? s : STARTERS.slice(0, 3).map(id => BY_ID[id])).map(chip).join('')}</div>` +
          `<p class="m4-muted" style="margin:6px 0 0">Tip: use a key word, like "password", "capacity", "Arabic" or "detect".</p>`, 'bot');
      }
    }

    say(`<p>Hi! Ask me anything about Stego Studio: how it hides secrets, the password lock, detection, the website, the team…</p>` +
      `<div class="m4-related"><span>Popular questions:</span>${STARTERS.map(id => chip(BY_ID[id])).join('')}</div>`, 'bot');

    const cats = [...new Set(KB.filter(e => e.cat).map(e => e.cat))];
    sugg.innerHTML = `<details class="m4-browse"><summary>Browse all questions (${KB.filter(e => e.cat).length})</summary>` +
      cats.map(c => `<div class="m4-browsecat"><h4>${esc(c)}</h4>${KB.filter(e => e.cat === c).map(chip).join('')}</div>`).join('') + '</details>';

    form.addEventListener('submit', (ev) => {
      ev.preventDefault();
      const q = input.value.trim(); if (!q) return;
      input.value = '';
      reply(q);
    });
    box.addEventListener('click', (ev) => {
      const c = ev.target.closest('[data-m4-q]'); if (!c) return;
      const e = BY_ID[c.dataset.m4Q]; if (!e) return;
      reply(e.q, e.id);
      if (c.closest('.m4-browse')) chat.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
  }

  const api = { KB, answer, rank, tokens, init };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.M4Ask = api;
})(typeof window !== 'undefined' ? window : globalThis);
