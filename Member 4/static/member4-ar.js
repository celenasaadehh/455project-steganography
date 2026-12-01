/* Member 4: Arabic for Learn and History. Loaded right after Member 3's static/i18n.js; see i18n.add() there.
   words:    exact text of one text node, button, label, placeholder, title or alt -> Arabic
   blocks:   the whole text of an element that has <b>, <a>, ... inside (spaces do not matter) -> Arabic HTML
             for its inside; keep every tag and attribute (data-m4-go, href, class) exactly as in English
   patterns: [regex, (m) => Arabic] for text that contains numbers or names */
(function () {
  'use strict';
  if (!window.i18n) return;
  const T = (s) => window.i18n.t(s);   // Arabic for a piece inside a pattern (left as it is if unknown)

  // Walkthrough step titles (also used by the "1. Title" dots and the "Step 1 of 7: Title" heading).
  const STEPS = {
    'Message → bits': 'الرسالة ← بتات',
    'Build what gets hidden': 'بناء ما سيُخفى',
    'Find the busy areas': 'إيجاد المناطق المفصّلة',
    'Hide 3 bits in each group of 7': 'إخفاء 3 بتات في كل مجموعة من 7',
    'Compare the pictures': 'مقارنة الصورتين',
    'Measure the result': 'قياس النتيجة',
    'Reveal the message': 'كشف الرسالة',
    'Bits → invisible characters': 'البتات ← أحرف غير مرئية',
    'Hide them in the sentence': 'إخفاؤها في الجملة',
  };
  const stepRe = Object.keys(STEPS).join('|');
  const MONTHS = { Jan: 'يناير', Feb: 'فبراير', Mar: 'مارس', Apr: 'أبريل', May: 'مايو', Jun: 'يونيو',
                   Jul: 'يوليو', Aug: 'أغسطس', Sep: 'سبتمبر', Oct: 'أكتوبر', Nov: 'نوفمبر', Dec: 'ديسمبر' };
  // History "details" pieces, joined with " · " by the server.
  const DETAIL = (s) => {
    let m;
    if ((m = s.match(/^Spread over (\d+) pictures$/))) return `موزّعة على ${m[1]} صور`;
    if ((m = s.match(/^(\d+) pictures$/))) return `${m[1]} صور`;
    return ({
      'Automatic recipient protection': 'حماية تلقائية للمستلم',
      'Automatic recipient protection (external only)': 'حماية تلقائية للمستلم (خارجية فقط)',
      'Automatic recipient protection (inbox copy)': 'حماية تلقائية للمستلم (نسخة في صندوق الوارد)',
      'Split into 2 pictures': 'مقسّمة على صورتين',
    })[s] || s;
  };
  const DPIECE = '(?:Automatic recipient protection(?: \\((?:external only|inbox copy)\\))?|Split into 2 pictures|Spread over \\d+ pictures|\\d+ pictures)';


  window.i18n.add({
    // text walkthrough "Not locked" note: two pieces around the <code> tag name
    'Not locked: after the 4-byte header (the': 'غير مقفلة: بعد الترويسة ذات الـ 4 بايتات (الوسم',
    'tag and the message length) come your message bytes and a 4-byte CRC check.': 'وطول الرسالة) تأتي بايتات رسالتك ثم فحص CRC من 4 بايتات.',
    ...STEPS,

    // ---- header, welcome, part buttons, progress
    'Welcome to Stego Studio!': 'مرحبًا بك في ستيغو ستوديو!',
    'Start with part 1': 'ابدأ بالجزء 1',
    'Skip for now, go to Hide': 'تخطَّ الآن، وانتقل إلى الإخفاء',
    'Learn how Stego Studio hides a secret': 'تعلّم كيف يُخفي ستيغو ستوديو سرًّا',
    '10 short parts. Start at part 1, or jump to any part.': '10 أجزاء قصيرة. ابدأ بالجزء 1، أو انتقل إلى أي جزء.',
    'Learn parts': 'أجزاء التعلّم',
    'Previous and next part': 'الجزء السابق والتالي',
    'The basics': 'الأساسيات',
    'Pictures': 'الصور',
    'Password lock': 'القفل بكلمة مرور',
    'Extra options': 'خيارات إضافية',
    'Step by step': 'خطوة بخطوة',
    'Labs': 'المختبرات',
    'Compare & limits': 'المقارنة والحدود',
    'Quiz': 'اختبار',
    'Ask a question': 'اطرح سؤالًا',
    'Picture': 'صورة',
    'Working…': 'جارٍ العمل…',
    'Something went wrong.': 'حدث خطأ ما.',

    // ---- part 1: the basics
    'See it in 5 seconds': 'شاهده في 5 ثوانٍ',
    'In a picture': 'في صورة',
    'In a sentence': 'في جملة',
    'Sixteen colour values; one changes by 1 every second': 'ست عشرة قيمة لونية؛ تتغير واحدة منها بمقدار 1 كل ثانية',
    'Change a value': 'غيّر قيمة',
    'Show the hidden characters': 'أظهر الأحرف المخفية',
    'Hide them again': 'أخفِها مجددًا',
    'What is steganography?': 'ما هي الستيغانوغرافيا؟',
    'Encryption': 'التشفير',
    'Steganography': 'الستيغانوغرافيا',
    'The message travels inside a sunset photo. Anyone looking sees only a sunset.': 'تنتقل الرسالة داخل صورة لغروب الشمس. ومن ينظر إليها لا يرى إلا غروبًا.',
    'What happens when you press Hide': 'ماذا يحدث عندما تضغط "إخفاء"',
    'Your secret': 'سرّك',
    '"Meet at 5pm"': '"نلتقي الساعة 5 مساءً"',
    'Becomes bits': 'يصبح بتات',
    '0s and 1s (8 per letter)': 'أصفار وآحاد (8 لكل حرف)',
    'Gets locked': 'يُقفل',
    'encrypted with your password (optional)': 'يُشفَّر بكلمة مرورك (اختياري)',
    'Is hidden': 'يُخفى',
    'in tiny changes to a picture, or in invisible characters in a sentence': 'في تغييرات صغيرة جدًا في صورة، أو في أحرف غير مرئية داخل جملة',
    'Looks normal': 'يبدو عاديًا',
    'you download the picture or copy the text': 'تنزّل الصورة أو تنسخ النص',
    'Words you will see': 'كلمات ستراها',
    'Carrier (cover)': 'الحامل (الغطاء)',
    'The ordinary picture or sentence that holds the secret.': 'الصورة أو الجملة العادية التي تحمل السر.',
    'Stego picture / text': 'صورة / نص ستيغو',
    'The carrier after the secret is hidden in it.': 'الحامل بعد إخفاء السر فيه.',
    'Bit': 'البت',
    'A single 0 or 1. 8 bits make a byte, about one English letter.': 'رقم واحد: 0 أو 1. كل 8 بتات تكوّن بايتًا، أي نحو حرف إنجليزي واحد.',
    'Capacity': 'السعة',
    'How much secret a carrier can hold.': 'مقدار السر الذي يتسع له الحامل.',
    'Steganalysis': 'تحليل الإخفاء',
    'The science of detecting hidden messages.': 'علم كشف الرسائل المخفية.',
    'Robustness': 'المتانة',
    'Whether the secret survives changes to the file (resizing, copying...).': 'هل يصمد السر أمام التغييرات على الملف (تغيير الحجم، النسخ...).',
    'A good method balances four goals: hold a lot (capacity), look unchanged (invisibility), survive changes (robustness) and resist detection (security). Improving one usually costs another.':
      'الطريقة الجيدة توازن بين أربعة أهداف: أن تتسع لكثير (السعة)، وأن تبدو دون تغيير (الخفاء)، وأن تصمد أمام التغييرات (المتانة)، وأن تقاوم الكشف (الأمان). وتحسين أحدها يكون عادةً على حساب آخر.',

    // ---- part 2: pictures
    'Hiding in pictures': 'الإخفاء في الصور',
    'The basic idea: the last bit': 'الفكرة الأساسية: البت الأخير',
    'How PNG mode improves on plain LSB': 'كيف يتفوّق وضع PNG على LSB العادي',
    'PNG and BMP pictures use these four steps. The default JPEG · WhatsApp-safe mode uses a different method, explained in the next box.':
      'تستخدم صور PNG وBMP هذه الخطوات الأربع. أما الوضع الافتراضي JPEG · آمن لواتساب فيستخدم طريقة مختلفة، مشروحة في المربع التالي.',
    'Hide only in busy areas': 'الإخفاء في المناطق المفصّلة فقط',
    'Matrix embedding: 3 bits in 7 values, at most 1 change': 'التضمين المصفوفي: 3 بتات في 7 قيم، بتغيير واحد على الأكثر',
    'Plain LSB needs 3 values for 3 bits and changes about 1.5 of them on average. This method changes at most 1 in 7, about 41% fewer changes for the same secret.':
      'تحتاج طريقة LSB العادية إلى 3 قيم لـ 3 بتات وتغيّر نحو 1.5 منها في المتوسط. أما هذه الطريقة فتغيّر قيمة واحدة على الأكثر من 7، أي تغييرات أقل بنحو 41% للسر نفسه.',
    'Scatter the bits in a random order': 'بعثرة البتات بترتيب عشوائي',
    'A small header in front': 'ترويسة صغيرة في البداية',
    'How much fits, and which format?': 'كم يتسع، وأي تنسيق؟',
    'Format': 'التنسيق',
    'How it hides': 'كيف يُخفي',
    'Holds (960 × 720 picture)': 'يتسع لـ (صورة 960 × 720)',
    'Send it…': 'أرسلها…',
    'About 1.3 KB (1,269 bytes with a password)': 'نحو 1.3 KB (1,269 بايت مع كلمة مرور)',
    'The four steps above': 'الخطوات الأربع أعلاه',
    'About 55 KB (55,483 bytes with a password), about 0.64 bits per pixel, a fifth of plain LSB': 'نحو 55 KB (55,483 بايت مع كلمة مرور)، أي نحو 0.64 بت لكل بكسل، خُمس LSB العادي',
    'Same as PNG': 'مثل PNG',
    'Same': 'نفسه',
    'Same as PNG (bigger files)': 'مثل PNG (ملفات أكبر)',

    // ---- part 2: matrix puzzle
    'Try it yourself.': 'جرّب بنفسك.',
    'Make this group of 7 colour values hide': 'اجعل هذه المجموعة من 7 قيم لونية تُخفي',
    '. Click a value to change it by 1 (its last bit flips). Use as few changes as you can.': '. انقر قيمة لتغييرها بمقدار 1 (ينقلب آخر بت فيها). استخدم أقل عدد ممكن من التغييرات.',
    '(need': '(المطلوب',
    'none': 'لا شيء',
    'That is the trick: at most one value ever changes.': 'هذه هي الحيلة: لا تتغير أبدًا أكثر من قيمة واحدة.',
    'New puzzle': 'لغز جديد',
    'Undo changes': 'تراجع عن التغييرات',
    'Show me how': 'أرني كيف',
    'The group says': 'المجموعة تقول',
    '. So click value': '. لذا انقر القيمة',
    ', and only that one.': '، وهي وحدها.',

    // ---- part 3: text
    'Hiding in text': 'الإخفاء في النص',
    'Invisible characters': 'الأحرف غير المرئية',
    'U+200B Zero Width Space': 'U+200B مسافة بعرض صفري',
    'U+200C Zero Width Non-Joiner': 'U+200C فاصل غير واصل بعرض صفري',
    'U+2060 Word Joiner': 'U+2060 واصل الكلمات',
    'U+2063 Invisible Separator': 'U+2063 فاصل غير مرئي',
    'How a secret goes into a sentence': 'كيف يدخل السر في جملة',
    'Reveal still reads secrets made by the older version, which put all the characters right after the first word.': 'ما زال الكشف يقرأ الأسرار التي صنعها الإصدار القديم، والذي كان يضع كل الأحرف مباشرة بعد الكلمة الأولى.',
    'The text gets longer: a 10-letter secret adds 72 invisible characters (224 with a password, twice as many in Arabic text). A character counter or a Unicode scanner would notice, and some apps, or retyping the text, remove them.':
      'يصبح النص أطول: سرّ من 10 أحرف يضيف 72 حرفًا غير مرئي (224 مع كلمة مرور، وضعف ذلك في النص العربي). سيلاحظ ذلك عدّادُ الأحرف أو ماسحُ Unicode، وبعض التطبيقات، أو إعادة كتابة النص، تزيلها.',
    'Try it: your word as invisible characters': 'جرّب: كلمتك على شكل أحرف غير مرئية',
    'Type a word': 'اكتب كلمة',
    'Arabic sentence (1 bit each)': 'جملة عربية (بت واحد لكل حرف)',
    'Type a word above.': 'اكتب كلمة في الأعلى.',
    'Letter': 'الحرف',
    'Byte(s)': 'البايت (البايتات)',
    'Bits': 'البتات',
    'Invisible characters (1 bit each)': 'الأحرف غير المرئية (بت واحد لكل منها)',
    'Invisible characters (2 bits each)': 'الأحرف غير المرئية (بتّان لكل منها)',
    '(space)': '(مسافة)',
    'letter →': 'حرف ←', 'letters →': 'أحرف ←',
    'byte →': 'بايت ←', 'bytes →': 'بايت ←',
    'invisible characters.': 'حرفًا غير مرئي.',
    'Why invisible characters?': 'لماذا الأحرف غير المرئية؟',
    'Other text methods were researched first: extra spaces at line ends (often deleted by editors), synonym swaps ("big" = 0, "large" = 1) and an experiment with the BERT language model that picks natural-sounding replacement words. The BERT version worked for short messages, but in one experiment it held only about 0.15 bits per word, and it sometimes changed the meaning. Invisible characters keep the visible text untouched and hold far more, so they were chosen.':
      'دُرست طرق نصية أخرى أولًا: مسافات إضافية في نهايات الأسطر (كثيرًا ما تحذفها المحررات)، وتبديل المترادفات ("big" = 0، "large" = 1)، وتجربة بنموذج اللغة BERT الذي يختار كلمات بديلة تبدو طبيعية. نجحت نسخة BERT مع الرسائل القصيرة، لكنها في إحدى التجارب لم تتسع إلا لنحو 0.15 بت لكل كلمة، وكانت أحيانًا تغيّر المعنى. أما الأحرف غير المرئية فتُبقي النص الظاهر كما هو وتتسع لأكثر بكثير، لذلك اختيرت.',

    // ---- part 4: password lock
    'The password lock': 'القفل بكلمة مرور',
    'How the lock works': 'كيف يعمل القفل',
    'The lock needs a password of at least 6 characters. Pictures and text use the same lock:': 'يحتاج القفل إلى كلمة مرور من 6 أحرف على الأقل. وتستخدم الصور والنصوص القفل نفسه:',
    'After 5 wrong passwords in 15 minutes, Reveal asks the account to wait, which slows down guessing.': 'بعد 5 كلمات مرور خاطئة خلال 15 دقيقة، يطلب الكشف من الحساب الانتظار، وهذا يبطّئ التخمين.',
    'Try it: lock a secret, then try to open it': 'جرّب: اقفل سرًّا، ثم حاول فتحه',
    [`This uses the real lock, on a sentence: "See you at the library tomorrow, don't be late!"`]: `يستخدم هذا القفل الحقيقي، على جملة: "See you at the library tomorrow, don't be late!"`,
    '1. Secret': '1. السر',
    '2. Password': '2. كلمة المرور',
    'Lock it': 'اقفله',
    '3. Try to open it with a password': '3. حاول فتحه بكلمة مرور',
    'Try a wrong one first': 'جرّب كلمة خاطئة أولًا',
    'Try this password': 'جرّب كلمة المرور هذه',
    'Change one hidden character, then try the right password': 'غيّر حرفًا مخفيًا واحدًا، ثم جرّب كلمة المرور الصحيحة',
    'Type a secret first.': 'اكتب سرًّا أولًا.',
    'Use a password of at least 6 characters, like on the Hide page.': 'استخدم كلمة مرور من 6 أحرف على الأقل، كما في صفحة الإخفاء.',
    'Locked. The sentence looks the same, but now carries': 'تم القفل. تبدو الجملة كما هي، لكنها تحمل الآن',
    'invisible characters: salt, nonce, your secret encrypted with AES-256-GCM, and a 16-byte seal.': 'حرفًا غير مرئي: الملح وnonce وسرّك مشفّرًا بـ AES-256-GCM وختمًا من 16 بايت.',
    'No password': 'بدون كلمة مرور',
    '→ opened:': '← فُتح:',
    'Even the right password is refused: the 16-byte seal no longer matches, so the app shows nothing rather than a damaged secret.': 'حتى كلمة المرور الصحيحة تُرفض: لم يعد الختم ذو الـ 16 بايت مطابقًا، لذا لا يُظهر التطبيق شيئًا بدل أن يُظهر سرًّا تالفًا.',
    'Sharing the password': 'مشاركة كلمة المرور',
    'No password to share: automatic recipient protection': 'لا كلمة مرور للمشاركة: الحماية التلقائية للمستلم',
    'The server makes a key': 'الخادم يصنع مفتاحًا',
    'a random 256-bit secret nobody sees': 'سرّ عشوائي من 256 بت لا يراه أحد',
    'The secret is locked': 'يُقفل السر',
    'with that key, by the same scrypt + AES-256-GCM lock': 'بذلك المفتاح، بقفل scrypt + AES-256-GCM نفسه',
    'The key is stored': 'يُخزَّن المفتاح',
    'encrypted on the server, for that receiver only': 'مشفّرًا على الخادم، لذلك المستلم فقط',
    'The receiver reveals': 'المستلم يكشف',
    'signed in, password box left blank': 'مسجّلًا دخوله، مع ترك خانة كلمة المرور فارغة',
    'Both people must use the same Stego Studio server.': 'يجب أن يستخدم الشخصان خادم ستيغو ستوديو نفسه.',
    'What if the lock is off?': 'ماذا لو كان القفل مطفأً؟',

    // ---- part 5: extra options
    'Extra options when hiding': 'خيارات إضافية عند الإخفاء',
    'Split into two pictures': 'التقسيم على صورتين',
    'Try it: type a short word': 'جرّب: اكتب كلمة قصيرة',
    'Split it': 'قسّمها',
    'Reads as': 'تُقرأ كـ',
    'Message M': 'الرسالة M',
    'Picture 1 holds R': 'الصورة 1 تحمل R',
    'Picture 2 holds M XOR R': 'الصورة 2 تحمل M XOR R',
    'Reveal: R XOR picture 2': 'الكشف: R XOR الصورة 2',
    'random noise': 'ضجيج عشوائي',
    '(not readable)': '(غير مقروء)',
    'Add another picture': 'إضافة صورة أخرى',
    'QR code for text': 'رمز QR للنص',

    // ---- part 6: step by step (form)
    'See it step by step': 'شاهده خطوة بخطوة',
    'Try an example:': 'جرّب مثالًا:',
    'Short secret': 'سرّ قصير',
    'With a password': 'مع كلمة مرور',
    'Arabic secret': 'سرّ بالعربية',
    'Longer secret': 'سرّ أطول',
    '1. Pick a picture': '1. اختر صورة',
    'Loading gallery…': 'جارٍ تحميل المعرض…',
    'or upload your own': 'أو ارفع صورتك',
    'or upload your own photo': 'أو ارفع صورتك الخاصة',
    '2. Secret message': '2. الرسالة السرية',
    '3. Password (optional)': '3. كلمة المرور (اختيارية)',
    'Password (optional)': 'كلمة المرور (اختيارية)',
    'Leave empty for no lock': 'اتركها فارغة لعدم القفل',
    'Hide it and show me': 'أخفِه وأرني',
    'Cover sentence (what everyone sees)': 'جملة الغطاء (ما يراه الجميع)',
    'English sentence': 'جملة إنجليزية',
    'Arabic sentence': 'جملة عربية',
    'No spaces': 'بلا مسافات',
    'Type a secret message first.': 'اكتب رسالة سرية أولًا.',
    'Pick a picture first.': 'اختر صورة أولًا.',
    'For the walkthrough, keep the message under 2,000 bytes.': 'في الشرح خطوة بخطوة، اجعل الرسالة أقل من 2,000 بايت.',
    'Could not load the gallery. You can still upload a picture.': 'تعذّر تحميل المعرض. ما زال بإمكانك رفع صورة.',

    // ---- walkthrough player
    '❚❚ Pause': '❚❚ إيقاف مؤقت',
    '↺ Play from the start': '↺ تشغيل من البداية',
    '▶ Play': '▶ تشغيل',
    'Speed': 'السرعة',
    'Slow': 'بطيئة', 'Normal': 'عادية', 'Fast': 'سريعة',
    '← Back': '→ رجوع',
    'Next →': 'التالي ←',
    'Predict first': 'توقّع أولًا',
    'Skip, just show me': 'تخطَّ، أرني فقط',
    'Answer:': 'الإجابة:',
    'Correct.': 'صحيح.',
    'Not quite.': 'ليس تمامًا.',

    // ---- picture walkthrough
    'Character': 'الحرف',
    'Byte value(s)': 'قيمة البايت (البايتات)',
    'Your message is': 'رسالتك هي',
    'The app hides more than your message. First comes a': 'يُخفي التطبيق أكثر من رسالتك. أولًا تأتي',
    ', read out of this exact picture:': '، مقروءة من هذه الصورة نفسها:',
    'Field': 'الحقل', 'Size': 'الحجم', 'Value in your picture': 'القيمة في صورتك', 'Why': 'السبب',
    'Tag': 'الوسم', 'Version': 'الإصدار', 'Method': 'الطريقة', 'Locked': 'مقفلة', 'Length': 'الطول',
    'Salt': 'الملح (salt)', 'Check (CRC)': 'فحص (CRC)',
    'Marks the picture as one of ours': 'يدل على أن الصورة من صورنا',
    'Format version': 'إصدار التنسيق',
    'Which hiding method was used': 'طريقة الإخفاء المستخدمة',
    'Is there a password?': 'هل توجد كلمة مرور؟',
    'Where the message ends': 'أين تنتهي الرسالة',
    'Random; makes every picture use different pixels': 'عشوائي؛ يجعل كل صورة تستخدم بكسلات مختلفة',
    'Needed by the encryption': 'يحتاجه التشفير',
    'Detects a damaged header': 'يكشف الترويسة التالفة',
    '1 = spatial (PNG/BMP)': '1 = مكاني (PNG/BMP)',
    'yes': 'نعم', 'no': 'لا', 'unused': 'غير مستخدم',
    'Locked.': 'مقفلة.',
    'The message was encrypted with your password, so what gets hidden looks like random noise:': 'شُفّرت الرسالة بكلمة مرورك، لذا يبدو ما يُخفى ضجيجًا عشوائيًا:',
    'header bits': 'بتات الترويسة',
    'encrypted message bits': 'بتات الرسالة المشفّرة',
    'message + CRC bits': 'بتات الرسالة + CRC',
    'tiles of 8×8 pixels. Each tile is scored by how much neighbouring pixels differ. Only the': 'مربعًا بحجم 8×8 بكسل. ويُعطى كل مربع درجة حسب مقدار اختلاف البكسلات المتجاورة. لا يحمل البيانات إلا',
    'may hold data; smooth areas are left completely alone.': '، أما المناطق الملساء فتُترك دون أي تغيير.',
    'Your picture': 'صورتك',
    'Their colour values are split into': 'تُقسَّم قيمها اللونية إلى',
    'groups of 7': 'مجموعات من 7',
    'of locked message. Your message needs only': 'من رسالة مقفلة. ولا تحتاج رسالتك إلا إلى',
    'of message. Your message needs only': 'من الرسالة. ولا تحتاج رسالتك إلا إلى',
    'of them.': 'منها.',
    'header': 'ترويسة', 'message': 'رسالة',
    'Colour (x,y)': 'اللون (x,y)', 'Before': 'قبل', 'After': 'بعد',
    'They give': 'تعطي',
    'but we need': 'لكننا نحتاج',
    ', so only value': '، لذا لا تتغير إلا القيمة',
    'changes by 1.': 'بمقدار 1.',
    'They already give': 'تعطي بالفعل',
    'nothing changes': 'لا يتغير شيء',
    'The header groups always come first, in a fixed public order. The message groups are picked in a random order from the salt, which is why the positions jump around.':
      'تأتي مجموعات الترويسة أولًا دائمًا، بترتيب ثابت وعلني. أما مجموعات الرسالة فتُختار بترتيب عشوائي من الملح، ولهذا تتنقل المواضع هنا وهناك.',
    'The header groups always come first, in a fixed public order. The message groups are picked in a random order from the salt and your password, which is why the positions jump around.':
      'تأتي مجموعات الترويسة أولًا دائمًا، بترتيب ثابت وعلني. أما مجموعات الرسالة فتُختار بترتيب عشوائي من الملح وكلمة مرورك، ولهذا تتنقل المواضع هنا وهناك.',
    'After (message inside)': 'بعد (الرسالة في داخلها)',
    'Changed pixels (dots made bigger so you can see them)': 'البكسلات المتغيّرة (النقاط مكبّرة لتتمكن من رؤيتها)',
    'colour values changed (each by exactly 1)': 'قيمة لونية تغيّرت (كلٌّ بمقدار 1 بالضبط)',
    'pixels touched': 'بكسلًا تأثّر',
    'PSNR (picture quality)': 'PSNR (جودة الصورة)',
    'bytes this picture could hold': 'بايت تتسع لها هذه الصورة',
    '∞ (identical)': '∞ (مطابقة)',
    'Fewer changes than plain LSB.': 'تغييرات أقل من LSB العادي.',
    'values (half of them, on average). Matrix embedding changed': 'قيمة (نصفها في المتوسط). أما التضمين المصفوفي فغيّر',
    "(Peak Signal-to-Noise Ratio) measures how close the new picture is to the original. Above 40 dB the human eye can't see any difference. Ours:":
      '(نسبة الإشارة القصوى إلى الضجيج) تقيس مدى قرب الصورة الجديدة من الأصلية. فوق 40 dB لا تستطيع العين البشرية رؤية أي فرق. نتيجتنا:',
    'A high PSNR means invisible to people, not invisible to detection software.': 'ارتفاع PSNR يعني أن التغيير غير مرئي للناس، لا أنه غير مرئي لبرامج الكشف.',
    'Reveal reverses everything, using only the picture:': 'يعكس الكشف كل شيء، مستخدمًا الصورة وحدها:',
    'Reveal reverses everything, using only the picture and the password:': 'يعكس الكشف كل شيء، مستخدمًا الصورة وكلمة المرور فقط:',
    "Rebuild the busy-area map (it ignores last bits, so it's identical).": 'يعيد بناء خريطة المناطق المفصّلة (فهي تتجاهل البتات الأخيرة، لذا تأتي مطابقة).',
    'and the CRC.': 'ومن CRC.',
    'Use the salt to find the message groups in the same random order and read them.': 'يستخدم الملح لإيجاد مجموعات الرسالة بالترتيب العشوائي نفسه ويقرؤها.',
    'Use the salt + password to find the message groups in the same random order and read them.': 'يستخدم الملح + كلمة المرور لإيجاد مجموعات الرسالة بالترتيب العشوائي نفسه ويقرؤها.',
    'Decrypt with AES-256-GCM. A wrong password breaks the seal and is refused.': 'يفك التشفير بـ AES-256-GCM. كلمة المرور الخاطئة تكسر الختم فتُرفض.',
    'Check the CRC to make sure nothing was damaged.': 'يفحص CRC للتأكد من أن شيئًا لم يتلف.',
    'Recovered exactly, by the same code the Reveal page uses.': 'استُعيدت تمامًا، بالشيفرة نفسها التي تستخدمها صفحة الكشف.',
    '✓ Recovered exactly, by the same code the Reveal page uses.': '✓ استُعيدت تمامًا، بالشيفرة نفسها التي تستخدمها صفحة الكشف.',
    'The recovered text does not match.': 'النص المستعاد غير مطابق.',
    'Download this picture': 'نزّل هذه الصورة',
    'Never resize, crop or convert it, or the message is lost.': 'لا تغيّر حجمها أو تقصّها أو تحوّلها أبدًا، وإلا ضاعت الرسالة.',

    // ---- picture walkthrough: "Predict first"
    'Which parts of the picture will hold the secret?': 'أي أجزاء الصورة ستحمل السر؟',
    'The busy, detailed parts': 'الأجزاء المزدحمة المليئة بالتفاصيل',
    'The smooth parts, like the sky': 'الأجزاء الملساء، مثل السماء',
    'The top rows, from left to right': 'الصفوف العلوية، من اليسار إلى اليمين',
    'Every pixel equally': 'كل البكسلات بالتساوي',
    'Tiny changes blend into texture, so only the busier half of the 8×8 tiles is used.': 'التغييرات الصغيرة تذوب في النقوش، لذا لا يُستخدم إلا النصف الأكثر تفصيلًا من مربعات 8×8.',
    'Three values, one per bit': 'ثلاث قيم، واحدة لكل بت',
    'Will you be able to see any difference between the two pictures?': 'هل ستتمكن من رؤية أي فرق بين الصورتين؟',
    'No, they look identical': 'لا، تبدوان متطابقتين',
    'Yes, the colours are a bit off': 'نعم، الألوان مختلفة قليلًا',
    'Yes, there is a faint pattern': 'نعم، هناك نمط باهت',
    'Each changed value moves by only 1 out of 255, which no eye can see.': 'كل قيمة متغيّرة تتحرك بمقدار 1 فقط من 255، وهذا لا تراه أي عين.',
    'Compared with plain LSB, does our method change more or fewer colour values for the same secret?': 'مقارنةً بـ LSB العادي، هل تغيّر طريقتنا قيمًا لونية أكثر أم أقل للسر نفسه؟',
    'Fewer': 'أقل', 'More': 'أكثر', 'The same number': 'العدد نفسه',
    'Matrix embedding changes at most 1 value in each group of 7, while plain LSB changes about half of the values it uses.': 'يغيّر التضمين المصفوفي قيمة واحدة على الأكثر في كل مجموعة من 7، بينما يغيّر LSB العادي نحو نصف القيم التي يستخدمها.',

    // ---- text walkthrough
    'Just like with pictures, the secret is first turned into bytes and bits.': 'كما في الصور، يتحول السر أولًا إلى بايتات وبتات.',
    'The app wraps your message in a small package of': 'يغلّف التطبيق رسالتك في حزمة صغيرة من',
    '. Each byte is cut into four 2-bit pairs:': '. يُقسَّم كل بايت إلى أربعة أزواج من بتّين:',
    '. Your cover has Arabic letters, so each byte is cut into its 8 single bits (safer between joined letters):': '. يحتوي غطاؤك على حروف عربية، لذا يُقسَّم كل بايت إلى بتاته الثمانية المفردة (أكثر أمانًا بين الحروف المتصلة):',
    'Part': 'الجزء', 'Byte': 'البايت', 'Pairs': 'الأزواج', 'Bits one by one': 'البتات واحدًا واحدًا',
    'Auth tag': 'وسم التحقق', 'Encrypted message': 'الرسالة المشفّرة', 'Message': 'الرسالة',
    'Each 2-bit pair becomes one invisible character:': 'كل زوج من بتّين يصبح حرفًا واحدًا غير مرئي:',
    'Each bit becomes one invisible character:': 'كل بت يصبح حرفًا واحدًا غير مرئي:',
    '(shown here as coloured boxes; on a real screen you see nothing):': '(معروضة هنا كمربعات ملوّنة؛ على شاشة حقيقية لا ترى شيئًا):',
    'After hiding, will the sentence look different on screen?': 'بعد الإخفاء، هل ستبدو الجملة مختلفة على الشاشة؟',
    'No, it looks exactly the same': 'لا، تبدو كما هي تمامًا',
    'Yes, there are extra spaces': 'نعم، هناك مسافات إضافية',
    'Yes, some letters change': 'نعم، تتغير بعض الحروف',
    'The characters are invisible and take no space. Only the length of the text changes.': 'الأحرف غير مرئية ولا تشغل أي مساحة. يتغير طول النص فقط.',
    'They are inserted right after the first word, in one run.': 'تُدرج مباشرة بعد الكلمة الأولى، دفعة واحدة.',
    'They are spread out, a few after each space of the sentence, in order.': 'تُوزَّع بالترتيب، بضعة أحرف بعد كل مسافة في الجملة.',
    'This sentence has no spaces, so they all go at the end.': 'هذه الجملة بلا مسافات، لذا توضع كلها في النهاية.',
    'What everyone sees': 'ما يراه الجميع',
    'What is really there': 'ما هو موجود فعلًا',
    'characters you typed': 'حرفًا كتبتها',
    'characters actually sent': 'حرفًا أُرسلت فعلًا',
    'visible difference': 'فرق ظاهر',
    'Identical on screen, but': 'مطابقة على الشاشة، لكنها',
    '. A character counter would notice.': '. وسيلاحظ ذلك عدّاد الأحرف.',
    'Copy the text with the hidden message': 'انسخ النص مع الرسالة المخفية',
    'Copied. The secret is inside.': 'تم النسخ. السر في داخله.',
    'Your browser blocked copying.': 'منع متصفحك النسخ.',
    'Extract the invisible characters in reading order and turn each back into bits.': 'يستخرج الأحرف غير المرئية بترتيب القراءة ويعيد كل حرف إلى بتات.',
    'Join the bits into bytes and check the tag (': 'يجمع البتات في بايتات ويتحقق من الوسم (',
    'Decrypt with the password (AES-256-GCM).': 'يفك التشفير بكلمة المرور (AES-256-GCM).',
    'Check the length and the CRC.': 'يفحص الطول وCRC.',
    'Try it yourself': 'جرّب بنفسك',
    'Copy the text from step 4, paste it into a chat or a note, then copy it back here.': 'انسخ النص من الخطوة 4، والصقه في محادثة أو ملاحظة، ثم انسخه وأعده إلى هنا.',
    'Paste text': 'الصق النص',
    'Paste here…': 'الصق هنا…',
    'Password (if it was locked)': 'كلمة المرور (إن كان مقفلًا)',
    'Look for a hidden message': 'ابحث عن رسالة مخفية',
    // text errors from Member 2's code that the check box can show
    'No complete hidden message found in this text.': 'لم يُعثر على رسالة مخفية كاملة في هذا النص.',
    'This text holds more than one hidden message. Paste only the message you received.': 'يحمل هذا النص أكثر من رسالة مخفية. الصق الرسالة التي وصلتك فقط.',
    'Paste or load a stego paragraph first.': 'الصق نص ستيغو أو حمّله أولًا.',
    'Hidden message length does not match; text may have changed.': 'طول الرسالة المخفية غير مطابق؛ ربما تغيّر النص.',
    'Hidden message is not valid UTF-8.': 'الرسالة المخفية ليست UTF-8 صالحًا.',
    'This text does not contain a valid TS stego message.': 'لا يحتوي هذا النص على رسالة ستيغو TS صالحة.',
    'This text has invisible characters where the message would go. Please use a different sentence.': 'في هذا النص أحرف غير مرئية حيث يجب أن توضع الرسالة. استخدم جملة أخرى.',
    'Enter a nonempty secret message.': 'أدخل رسالة سرية غير فارغة.',
    'Enter a nonempty carrier paragraph.': 'أدخل نص غطاء غير فارغ.',
    'Secret must be 65535 UTF-8 bytes or fewer.': 'يجب ألا يتجاوز السر 65535 بايت UTF-8.',
    'Enter a password, or switch Lock off.': 'أدخل كلمة مرور، أو أطفئ القفل.',
    'This picture is too small for the detection lab.': 'هذه الصورة أصغر من أن تصلح لمختبر الكشف.',

    // ---- part 7: labs
    'Labs: try to break it': 'المختبرات: حاول كسره',
    'Can it be detected?': 'هل يمكن كشفه؟',
    'What breaks the secret?': 'ما الذي يُتلف السر؟',
    'How much to hide': 'كم تريد أن تُخفي',
    'Small (2 KB)': 'صغير (2 KB)', 'Medium (12 KB)': 'متوسط (12 KB)', 'Large (40 KB)': 'كبير (40 KB)',
    'Hide and attack': 'أخفِ وهاجم',
    'Once it leaves your computer, a picture or text can be changed by apps, by editing or by people. This lab hides a secret with the real code, applies everyday changes one by one, and tries to reveal the secret after each.':
      'بعد أن تغادر الصورة أو النص جهازك، قد تغيّرهما التطبيقات أو التعديل أو الناس. يُخفي هذا المختبر سرًّا بالشيفرة الحقيقية، ويطبّق تغييرات يومية واحدًا تلو الآخر، ويحاول كشف السر بعد كل تغيير.',
    'Run the tests': 'شغّل الاختبارات',
    'Cover sentence': 'جملة الغطاء',
    // detection lab results
    'Hidden:': 'المخفي:',
    'of the picture.': 'من الصورة.',
    'Clean picture (nothing hidden)': 'صورة نظيفة (لا شيء مخفي)',
    'Plain LSB': 'LSB العادي',
    'Our app': 'تطبيقنا',
    'Not detected': 'لم يُكشف', 'Weak signal': 'إشارة ضعيفة', 'Detected': 'كُشف',
    'False alarm at the top': 'إنذار كاذب في الأعلى', 'Nothing found': 'لم يُعثر على شيء',
    'reference: nothing hidden': 'مرجع: لا شيء مخفي',
    'Chi-square attack': 'هجوم مربع كاي (chi-square)',
    'Chi-square attack results': 'نتائج هجوم مربع كاي',
    'how much of the picture the attack has read (top → bottom)': 'كم قرأ الهجوم من الصورة (من الأعلى ← إلى الأسفل)',
    'chance data is hidden': 'احتمال وجود بيانات مخفية',
    'clean picture (reference)': 'صورة نظيفة (مرجع)',
    'plain LSB': 'LSB العادي',
    'our app': 'تطبيقنا',
    'Where did each method change the picture?': 'أين غيّرت كل طريقة الصورة؟',
    "Plain LSB packs every change into one band at the top, which is exactly the pattern the attack looks for. Our app scatters fewer changes over the busy areas of the whole picture. (An attacker can't draw this map without the original picture; we can, because we made it.)":
      'تحشر طريقة LSB العادية كل التغييرات في شريط واحد في الأعلى، وهذا بالضبط النمط الذي يبحث عنه الهجوم. أما تطبيقنا فيبعثر تغييرات أقل على المناطق المفصّلة في الصورة كلها. (لا يستطيع المهاجم رسم هذه الخريطة من دون الصورة الأصلية؛ نحن نستطيع لأننا صنعناها.)',
    'Result:': 'النتيجة:',
    'our app changed': 'غيّر تطبيقنا قيمًا لونية',
    'colour values than plain LSB for the same message, and the attack could not tell it apart from the clean picture.': 'مما غيّرته طريقة LSB العادية للرسالة نفسها، ولم يستطع الهجوم تمييزه عن الصورة النظيفة.',
    // robustness lab results
    'What happened to it': 'ما الذي حدث له',
    'PNG (most space, send as a file)': 'PNG (أكبر مساحة، أرسلها كملف)',
    'JPEG (WhatsApp-safe photo)': 'JPEG (صورة آمنة لواتساب)',
    'Zero-width text': 'نص بأحرف صفرية العرض',
    '✓ survives': '✓ يصمد', '✗ lost': '✗ ضاع',
    'Message recovered': 'استُعيدت الرسالة',
    'Wrong message': 'رسالة خاطئة',
    'Message lost: the password check failed': 'ضاعت الرسالة: فشل فحص كلمة المرور',
    'Message lost: the hidden bits were changed': 'ضاعت الرسالة: تغيّرت البتات المخفية',
    'Message lost: the invisible characters were changed or removed': 'ضاعت الرسالة: تغيّرت الأحرف غير المرئية أو أُزيلت',
    'Sent exactly as it is': 'أُرسلت كما هي تمامًا',
    'Opened and saved again as PNG': 'فُتحت وحُفظت مجددًا بصيغة PNG',
    'Rotated 90° (e.g. turned on a phone)': 'تدوير 90° (مثلًا عند قلبها على الهاتف)',
    'Brightness +1%': 'السطوع +1%',
    '1 pixel cropped from the left': 'قصّ بكسل واحد من اليسار',
    'Resized to 99%': 'تغيير الحجم إلى 99%',
    'Resized to 50% (like many chat apps)': 'تغيير الحجم إلى 50% (كما تفعل تطبيقات دردشة كثيرة)',
    'Converted to JPEG, quality 95': 'تحويل إلى JPEG، جودة 95',
    'Converted to JPEG, quality 75 (like WhatsApp)': 'تحويل إلى JPEG، جودة 75 (مثل واتساب)',
    'Copied and pasted as it is': 'نُسخ ولُصق كما هو',
    'Text added at the end': 'أُضيف نص في النهاية',
    'Last word edited': 'عُدّلت الكلمة الأخيرة',
    'Unicode normalised (NFC, done by many apps)': 'توحيد Unicode (NFC، تفعله تطبيقات كثيرة)',
    'Unicode normalised (NFKC, stricter)': 'توحيد Unicode (NFKC، أكثر صرامة)',
    'Extra spaces cleaned up': 'تنظيف المسافات الزائدة',
    'A reply with a family emoji 👨‍👩‍👧 added': 'أُضيف رد فيه رمز تعبيري لعائلة 👨‍👩‍👧',
    'Invisible characters removed (some apps do this)': 'إزالة الأحرف غير المرئية (تفعل ذلك بعض التطبيقات)',
    'Retyped by hand (only visible letters)': 'أُعيدت كتابته يدويًا (الحروف الظاهرة فقط)',
    'PNG mode survived': 'صمد وضع PNG أمام',
    'changes. It hides in the exact last bit of each value, so anything that recalculates the pixels (brightness, resizing, JPEG) erases the message. Cropping or rotating also breaks it, because every pixel moves to a new position.':
      'تغييرات. فهو يُخفي في البت الأخير بالضبط من كل قيمة، لذا فأي شيء يعيد حساب البكسلات (السطوع، تغيير الحجم، JPEG) يمحو الرسالة. والقص أو التدوير يُتلفها أيضًا، لأن كل بكسل ينتقل إلى موضع جديد.',
    "JPEG mode is built differently: it hides in the picture's JPEG frequency values with error correction, so it survives being re-saved as JPEG, at the cost of much less space. It still does not survive resizing or cropping.":
      'وضع JPEG مبني بطريقة مختلفة: يُخفي في قيم التردد JPEG للصورة مع تصحيح الأخطاء، لذا يصمد عند إعادة الحفظ بصيغة JPEG، على حساب مساحة أقل بكثير. لكنه لا يصمد أمام تغيير الحجم أو القص.',
    'The text survived': 'صمد النص أمام',
    'changes. Visible edits are usually fine, as long as every invisible character is kept. But anything that deletes invisible characters erases the message.':
      'تغييرات. التعديلات الظاهرة لا تضر عادةً، ما دام كل حرف غير مرئي محفوظًا. لكن أي شيء يحذف الأحرف غير المرئية يمحو الرسالة.',
    'changes. Visible edits are usually fine, as long as every invisible character is kept. But anything that deletes invisible characters erases the message, and so does adding a joined emoji, because emoji use one of the same invisible characters.':
      'تغييرات. التعديلات الظاهرة لا تضر عادةً، ما دام كل حرف غير مرئي محفوظًا. لكن أي شيء يحذف الأحرف غير المرئية يمحو الرسالة، وكذلك إضافة رمز تعبيري مركّب، لأن الرموز التعبيرية تستخدم أحد هذه الأحرف غير المرئية نفسها.',

    // ---- part 8: compare & limits
    'Which format should I use?': 'أي تنسيق أستخدم؟',
    'Answer two questions to get a recommendation.': 'أجب عن سؤالين لتحصل على توصية.',
    'How will you send the picture?': 'كيف سترسل الصورة؟',
    'As a photo in a chat app': 'كصورة في تطبيق دردشة',
    'As a file or e-mail attachment': 'كملف أو مرفق بريد إلكتروني',
    'What matters most?': 'ما الأهم بالنسبة إليك؟',
    'Not being detected': 'ألّا يُكشف',
    'Hiding a long secret': 'إخفاء سرّ طويل',
    'Just a short note': 'مجرد ملاحظة قصيرة',
    'JPEG · WhatsApp-safe, but think twice': 'JPEG · آمن لواتساب، لكن فكّر مرتين',
    'JPEG · WhatsApp-safe, with more pictures': 'JPEG · آمن لواتساب، مع صور أكثر',
    'JPEG · WhatsApp-safe': 'JPEG · آمن لواتساب',
    'It is the only format that survives a chat app sending it as a photo, but it is easy to detect. If not being detected matters most, send a PNG as a file (in WhatsApp: as a Document) instead.':
      'إنه التنسيق الوحيد الذي يصمد عندما يرسله تطبيق دردشة كصورة، لكن كشفه سهل. إن كان عدم الكشف هو الأهم، فأرسل بدلًا منه PNG كملف (في واتساب: كمستند).',
    'It survives chat apps but holds only about 1.3 KB per picture. For a longer secret, use "Add another picture" (up to 10), or send a PNG as a file.':
      'يصمد أمام تطبيقات الدردشة لكنه لا يتسع إلا لنحو 1.3 KB لكل صورة. لسرّ أطول، استخدم "أضف صورة أخرى" (حتى 10)، أو أرسل PNG كملف.',
    'It survives chat apps re-compressing the photo and easily holds a short note (about 1.3 KB). Keep the password on.':
      'يصمد عندما تعيد تطبيقات الدردشة ضغط الصورة، ويتسع بسهولة لملاحظة قصيرة (نحو 1.3 KB). أبقِ كلمة المرور مفعّلة.',
    'It changes the picture the least and is the hardest to detect. Use your own detailed photo, not a gallery picture, and keep the password on.':
      'يغيّر الصورة أقل ما يمكن وهو الأصعب كشفًا. استخدم صورتك الخاصة الغنية بالتفاصيل، لا صورة من المعرض، وأبقِ كلمة المرور مفعّلة.',
    'It holds the most: about 55 KB in a 960 × 720 picture, almost 1 MB in a phone photo. Send it as a file, never as a photo.':
      'يتسع لأكثر قدر: نحو 55 KB في صورة 960 × 720، وقرابة 1 MB في صورة هاتف. أرسله كملف، لا كصورة أبدًا.',
    'It holds far more than you need and is the hardest to detect. Send it as a file, never as a photo.':
      'يتسع لأكثر بكثير مما تحتاج وهو الأصعب كشفًا. أرسله كملف، لا كصورة أبدًا.',
    'Other ways to hide in pictures': 'طرق أخرى للإخفاء في الصور',
    'Holds': 'يتسع لـ', 'Hard to detect?': 'صعب الكشف؟', 'Survives JPEG re-save?': 'يصمد عند إعادة حفظ JPEG؟',
    'Plain LSB (top to bottom)': 'LSB العادي (من الأعلى إلى الأسفل)',
    'Most': 'الأكثر', 'No': 'لا', 'Yes': 'نعم',
    'No: changes are packed together and easy to spot': 'لا: التغييرات متراصّة وسهلة الرصد',
    'Ours, PNG mode: busy areas + matrix embedding + random order': 'طريقتنا، وضع PNG: مناطق مفصّلة + تضمين مصفوفي + ترتيب عشوائي',
    'About 1/5 of plain LSB': 'نحو 1/5 من LSB العادي',
    'Harder: fewer changes, spread out, in textured areas': 'أصعب: تغييرات أقل، موزّعة، في مناطق ذات نقوش',
    'No (send PNG as a file)': 'لا (أرسل PNG كملف)',
    'Ours, JPEG · WhatsApp-safe: QIM + error correction': 'طريقتنا، JPEG · آمن لواتساب: QIM + تصحيح الأخطاء',
    'Little (about 1.3 KB)': 'قليل (نحو 1.3 KB)',
    'No: it changes the picture far more than PNG mode, even for a tiny secret': 'لا: يغيّر الصورة أكثر بكثير من وضع PNG، حتى لسرّ صغير جدًا',
    'Yes, in our tests': 'نعم، في اختباراتنا',
    'Research methods (F5, J-UNIWARD)': 'طرق بحثية (F5، J-UNIWARD)',
    'Medium': 'متوسط', 'Hardest': 'الأصعب', 'Partly': 'جزئيًا',
    'Other ways to hide in text': 'طرق أخرى للإخفاء في النص',
    'How': 'الكيفية', 'Weakness': 'نقطة الضعف',
    'Ours: invisible characters (2 bits each)': 'طريقتنا: أحرف غير مرئية (بتّان لكل حرف)',
    'Invisible Unicode characters': 'أحرف Unicode غير مرئية',
    'Some apps remove them; a scanner finds them': 'بعض التطبيقات تزيلها؛ والماسح يجدها',
    'Trailing spaces (e.g. SNOW)': 'مسافات في نهاية الأسطر (مثل SNOW)',
    'Spaces and tabs at line ends': 'مسافات وعلامات جدولة في نهايات الأسطر',
    'Editors and e-mail often delete them': 'كثيرًا ما تحذفها المحررات والبريد الإلكتروني',
    'Synonyms ("big" = 0, "large" = 1)': 'المترادفات ("big" = 0، "large" = 1)',
    'Word choice': 'اختيار الكلمات',
    'Very little space; text can sound odd': 'مساحة قليلة جدًا؛ وقد يبدو النص غريبًا',
    'BERT word replacement (researched)': 'استبدال الكلمات بـ BERT (مدروس)',
    'A language model picks natural-sounding words': 'نموذج لغوي يختار كلمات تبدو طبيعية',
    'About 0.15 bits per word; meaning can change': 'نحو 0.15 بت لكل كلمة؛ وقد يتغير المعنى',
    'Compared to existing apps': 'مقارنةً بالتطبيقات الموجودة',
    'Popular tools such as OpenStego, Steghide, StegOnline, StegCloak and SNOW hide messages well, but most are "black boxes": you press a button and get a file back, without seeing what changed or why. Stego Studio adds a built-in gallery, a history of what you did, and this Learn tab, which shows every step using the real code and lets you test yourself with a quiz.':
      'أدوات شائعة مثل OpenStego وSteghide وStegOnline وStegCloak وSNOW تُخفي الرسائل جيدًا، لكن معظمها "صناديق سوداء": تضغط زرًا فتحصل على ملف، من دون أن ترى ما الذي تغيّر أو لماذا. يضيف ستيغو ستوديو معرضًا مدمجًا، وسجلًا لما فعلته، وتبويب التعلّم هذا الذي يعرض كل خطوة بالشيفرة الحقيقية ويتيح لك اختبار نفسك.',
    'Honest limits': 'حدود بصراحة',
    'Remember': 'تذكّر',
    'Tiny changes (±1) in busy areas are invisible to the eye.': 'التغييرات الصغيرة جدًا (±1) في المناطق المفصّلة لا تراها العين.',
    'Fewer, scattered changes are harder to detect than packed ones.': 'التغييرات الأقل والمبعثرة أصعب كشفًا من المتراصّة.',
    'The more you hide, the easier it is to detect.': 'كلما أخفيت أكثر، صار الكشف أسهل.',
    'Never edit or resize a stego picture. Send PNGs as files; use JPEG · WhatsApp-safe only when the picture must survive a chat app, because it is easy to detect.':
      'لا تعدّل صورة ستيغو ولا تغيّر حجمها أبدًا. أرسل صور PNG كملفات؛ واستخدم JPEG · آمن لواتساب فقط عندما يجب أن تصمد الصورة أمام تطبيق دردشة، لأن كشفه سهل.',

    // ---- part 9: quiz
    'Quiz: check yourself': 'اختبار: تحقّق من نفسك',
    'Loading questions…': 'جارٍ تحميل الأسئلة…',
    'New questions': 'أسئلة جديدة',
    'Read more': 'اقرأ المزيد',
    'Perfect score! Press "New questions" for another round.': 'علامة كاملة! اضغط "أسئلة جديدة" لجولة أخرى.',
    'Well done. Press "New questions" for another round.': 'أحسنت. اضغط "أسئلة جديدة" لجولة أخرى.',
    'Check the "Read more" links and try again. Press "New questions" for another round.': 'راجع روابط "اقرأ المزيد" وحاول مجددًا. اضغط "أسئلة جديدة" لجولة أخرى.',
    'What does steganography hide?': 'ماذا تُخفي الستيغانوغرافيا؟',
    'What a message says': 'ما تقوله الرسالة',
    'That a message exists at all': 'أن هناك رسالة أصلًا',
    'Who sent the message': 'من أرسل الرسالة',
    'Encryption hides what a message says; steganography hides that there is a message at all.': 'التشفير يُخفي ما تقوله الرسالة؛ أما الستيغانوغرافيا فتُخفي وجود الرسالة أصلًا.',
    'Changing the last bit of a colour value changes it by…': 'تغيير آخر بت في قيمة لونية يغيّرها بمقدار…',
    'At most 1 (out of 255)': '1 على الأكثر (من 255)',
    'About 10': 'نحو 10',
    'Half its value': 'نصف قيمتها',
    'The last bit is worth 1, so the value moves by at most 1 out of 255, which no eye can see.': 'قيمة البت الأخير هي 1، لذا تتحرك القيمة بمقدار 1 على الأكثر من 255، وهذا لا تراه أي عين.',
    'Why does PNG mode hide only in the busy parts of a picture?': 'لماذا يُخفي وضع PNG في الأجزاء المفصّلة من الصورة فقط؟',
    'They hold more bits': 'تتسع لبتات أكثر',
    'Tiny changes blend into texture there': 'التغييرات الصغيرة تذوب في النقوش هناك',
    'Busy parts make smaller files': 'الأجزاء المفصّلة تنتج ملفات أصغر',
    'In texture like leaves or waves, a change of 1 disappears; in a smooth sky it could stand out to detectors.': 'في نقوش مثل أوراق الشجر أو الأمواج يختفي تغيير بمقدار 1؛ أما في سماء ملساء فقد يلفت انتباه أدوات الكشف.',
    'With matrix embedding, how many of the 7 values change to hide 3 bits?': 'في التضمين المصفوفي، كم قيمة من القيم السبع تتغير لإخفاء 3 بتات؟',
    'At most 1': 'واحدة على الأكثر',
    'Exactly 3': '3 بالضبط',
    'All 7': 'السبع كلها',
    'The XOR trick means at most one value changes by 1, about 41% fewer changes than plain LSB.': 'بفضل حيلة XOR تتغير قيمة واحدة على الأكثر بمقدار 1، أي تغييرات أقل بنحو 41% من LSB العادي.',
    'You want to send a stego picture as a normal WhatsApp photo. Which format do you pick?': 'تريد إرسال صورة ستيغو كصورة عادية في واتساب. أي تنسيق تختار؟',
    'Chat apps re-compress photos as JPEG, which erases a PNG secret. JPEG · WhatsApp-safe is built to survive that. PNG and BMP must be sent as files.': 'تعيد تطبيقات الدردشة ضغط الصور بصيغة JPEG، وهذا يمحو سرّ PNG. أما JPEG · آمن لواتساب فمصمَّم ليصمد أمام ذلك. ويجب إرسال PNG وBMP كملفات.',
    'Why should you use your own photo instead of a gallery picture for a real secret?': 'لماذا يجب أن تستخدم صورتك الخاصة بدل صورة من المعرض لسرّ حقيقي؟',
    'Gallery pictures hold less': 'صور المعرض تتسع لأقل',
    'Gallery pictures are public, so comparing shows every change': 'صور المعرض عامة، فالمقارنة تكشف كل تغيير',
    'Gallery pictures cannot be locked': 'لا يمكن قفل صور المعرض',
    'Anyone can download the original gallery picture and compare it with yours to see exactly what changed.': 'يستطيع أي شخص تنزيل صورة المعرض الأصلية ومقارنتها بصورتك ليرى بالضبط ما الذي تغيّر.',
    'In English text, how many bits does one invisible character carry?': 'في النص الإنجليزي، كم بتًا يحمل الحرف غير المرئي الواحد؟',
    'Four different invisible characters means each one stands for 2 bits (00, 01, 10 or 11).': 'وجود أربعة أحرف غير مرئية مختلفة يعني أن كل حرف يمثّل بتّين (00 أو 01 أو 10 أو 11).',
    'If the sentence has Arabic letters, how many bits does one invisible character carry?': 'إذا كانت الجملة تحتوي على حروف عربية، كم بتًا يحمل الحرف غير المرئي الواحد؟',
    'Only two characters are used with Arabic text, so each carries 1 bit and they never break how letters join.': 'مع النص العربي يُستخدم حرفان فقط، فيحمل كل منهما بتًا واحدًا، ولا يكسران أبدًا اتصال الحروف.',
    'Where do the invisible characters go in your sentence?': 'أين توضع الأحرف غير المرئية في جملتك؟',
    'Spread out after the spaces': 'موزّعة بعد المسافات',
    'They replace some letters': 'تحلّ محل بعض الحروف',
    'In a separate hidden file': 'في ملف مخفي منفصل',
    'They are shared out, in order, a few after each space, so the visible words do not change.': 'تُوزَّع بالترتيب، بضعة أحرف بعد كل مسافة، فلا تتغير الكلمات الظاهرة.',
    'After hiding a secret in a sentence, the text…': 'بعد إخفاء سرّ في جملة، فإن النص…',
    'Gets shorter': 'يصبح أقصر',
    'Stays exactly the same length': 'يبقى بالطول نفسه تمامًا',
    'Gets longer, though it looks the same': 'يصبح أطول، مع أنه يبدو كما هو',
    'Each secret byte adds 4 invisible characters. They take no space on screen, but a character counter would notice.': 'كل بايت من السر يضيف 4 أحرف غير مرئية. لا تشغل أي مساحة على الشاشة، لكن عدّاد الأحرف سيلاحظها.',
    'What happens if someone types the wrong password?': 'ماذا يحدث إذا كتب شخص كلمة مرور خاطئة؟',
    'They see scrambled text': 'يرى نصًا مشوّشًا',
    'Reveal refuses to show anything': 'يرفض الكشف إظهار أي شيء',
    'They see half the secret': 'يرى نصف السر',
    'AES-GCM checks a 16-byte seal; with a wrong password the seal fails and Reveal refuses.': 'يفحص AES-GCM ختمًا من 16 بايت؛ ومع كلمة مرور خاطئة يفشل الختم فيرفض الكشف.',
    'What does scrypt do?': 'ماذا تفعل دالة scrypt؟',
    'Turns the password into a key, slowly on purpose': 'تحوّل كلمة المرور إلى مفتاح، ببطء مقصود',
    'Compresses the picture': 'تضغط الصورة',
    'Chooses the busy areas': 'تختار المناطق المفصّلة',
    'scrypt is deliberately slow, so guessing millions of passwords becomes very expensive.': 'دالة scrypt بطيئة عمدًا، لذا يصبح تخمين ملايين كلمات المرور مكلفًا جدًا.',
    'Without the lock, what checks that a hidden secret was not changed?': 'من دون القفل، ما الذي يتحقق من أن السر المخفي لم يتغير؟',
    'Only a CRC, which an attacker can fool': 'فحص CRC فقط، ويستطيع المهاجم خداعه',
    'Nothing at all': 'لا شيء إطلاقًا',
    'A CRC catches accidents, but the birthday attack finds a fake secret with the same CRC in about 80,000 tries.': 'يكشف CRC الأخطاء العرضية، لكن هجوم عيد الميلاد يجد سرًّا مزيفًا له CRC نفسه في نحو 80,000 محاولة.',
    'In automatic mode, who can reveal the secret?': 'في الوضع التلقائي، من يستطيع كشف السر؟',
    'Anyone who gets the picture': 'أي شخص تصله الصورة',
    'Any signed-in user': 'أي مستخدم مسجّل الدخول',
    'Only the chosen receiver, signed in': 'المستلم المختار فقط، بعد تسجيل دخوله',
    "The server keeps the key for that receiver's account only. Anyone else gets nothing.": 'يحتفظ الخادم بالمفتاح لحساب ذلك المستلم فقط. وأي شخص آخر لا يحصل على شيء.',
    'Is automatic mode end-to-end encryption?': 'هل الوضع التلقائي تشفير من طرف إلى طرف؟',
    'No: the server holds the keys': 'لا: الخادم يحتفظ بالمفاتيح',
    'Only for pictures': 'للصور فقط',
    'It is a trusted-server design: the server could unlock the secret. For full privacy, share a password another way.': 'إنه تصميم قائم على الثقة بالخادم: يستطيع الخادم فتح السر. للخصوصية الكاملة، شارك كلمة مرور بطريقة أخرى.',
    'You intercept only one of the two "split" pictures. What can you learn?': 'اعترضت صورة واحدة فقط من الصورتين "المقسّمتين". ماذا يمكنك أن تعرف؟',
    'Half the secret': 'نصف السر',
    'The first letters': 'الحروف الأولى',
    'Nothing: it is random noise': 'لا شيء: إنها ضجيج عشوائي',
    'Each half alone is like a one-time pad: random noise. Only both together give the secret.': 'كل نصف وحده يشبه لوحة المرة الواحدة (one-time pad): ضجيج عشوائي. ولا يعطي السرَّ إلا النصفان معًا.',
    'Your secret is too long for one picture. What can you do?': 'سرّك أطول من أن تتسع له صورة واحدة. ماذا يمكنك أن تفعل؟',
    'Add more pictures (up to 10)': 'أضف صورًا أخرى (حتى 10)',
    'Nothing, it must be shortened': 'لا شيء، يجب تقصيره',
    'Use a longer password': 'استخدم كلمة مرور أطول',
    'The secret is cut into numbered pieces, one per picture, and Reveal puts them back in order.': 'يُقسَّم السر إلى قطع مرقّمة، قطعة لكل صورة، ويعيد الكشف ترتيبها.',
    'You send a stego PNG through a chat app that resizes photos. What happens?': 'ترسل صورة ستيغو PNG عبر تطبيق دردشة يغيّر حجم الصور. ماذا يحدث؟',
    'The secret survives': 'يصمد السر',
    'The secret is lost': 'يضيع السر',
    'The secret gets shorter': 'يصبح السر أقصر',
    'Resizing and JPEG conversion recalculate the pixels, which erases the tiny changes. Send a PNG as a file, or hide it as JPEG · WhatsApp-safe.': 'تغيير الحجم والتحويل إلى JPEG يعيدان حساب البكسلات، فتُمحى التغييرات الصغيرة. أرسل PNG كملف، أو أخفِ السر بصيغة JPEG · آمن لواتساب.',
    'Which picture format is harder for detection software to find?': 'أي تنسيق صورة أصعب على برامج الكشف؟',
    'They are the same': 'كلاهما سواء',
    'To survive chat apps, JPEG mode changes the picture far more (about 34–40 dB against 60–90 dB in PNG), which makes it much easier to detect.': 'لكي يصمد وضع JPEG أمام تطبيقات الدردشة، يغيّر الصورة أكثر بكثير (نحو 34–40 dB مقابل 60–90 dB في PNG)، وهذا يجعل كشفه أسهل بكثير.',
    'A censor randomises the last bit of every value in your PNG stego picture. What happens?': 'رقيبٌ يجعل البت الأخير في كل قيمة من صورة الستيغو PNG عشوائيًا. ماذا يحدث؟',
    'The secret is destroyed, without the censor ever finding it': 'يُدمَّر السر، من دون أن يعثر عليه الرقيب أبدًا',
    'The censor can now read the secret': 'يستطيع الرقيب الآن قراءة السر',
    'Wiping last bits destroys any last-bit secret, found or not. Only the JPEG mode survives it.': 'مسح البتات الأخيرة يدمّر أي سرّ مخبأ فيها، سواء عُثر عليه أم لا. وضع JPEG وحده يصمد أمام ذلك.',
    'Even with a password, what can someone with our code still tell about a stego picture?': 'حتى مع كلمة مرور، ما الذي يستطيع من يملك شيفرتنا معرفته عن صورة ستيغو؟',
    'The secret message': 'الرسالة السرية',
    'The password': 'كلمة المرور',
    'That it holds a secret, and how long it is': 'أنها تحمل سرًّا، وما طوله',
    'The header is public by design, so the fact and size of the secret show. The password protects only its content.': 'الترويسة علنية عن قصد، فيظهر وجود السر وحجمه. وكلمة المرور تحمي محتواه فقط.',

    // ---- part 10: ask (the surrounding UI; the answers are in member4-ask-ar.js)
    'Type a question, e.g. How does the password lock work?': 'اكتب سؤالًا، مثلًا: كيف يعمل القفل بكلمة مرور؟',
    'Your question': 'سؤالك',
    'Ask': 'اسأل',
    'The question assistant could not load. Refresh the page and try again.': 'تعذّر تحميل مساعد الأسئلة. حدّث الصفحة وحاول مجددًا.',

    // ---- history
    'Action': 'الإجراء', 'Carrier': 'الحامل', 'Result': 'النتيجة',
    'All': 'الكل', 'Success': 'نجاح', 'Failed': 'فشل',
    'Export CSV': 'تصدير CSV', 'Clear history': 'مسح السجل',
    'When': 'الوقت', 'Carrier & method': 'الحامل والطريقة', 'File(s)': 'الملف (الملفات)', 'Lock': 'القفل',
    'Nothing yet. Hide or reveal a message and it will show up here.': 'لا شيء بعد. أخفِ رسالة أو اكشفها وستظهر هنا.',
    'total': 'المجموع', 'hidden': 'إخفاء', 'revealed': 'كشف', 'failed': 'فشل', 'showing': 'المعروض',
    'Spatial matrix embedding (PNG)': 'تضمين مصفوفي مكاني (PNG)',
    'Spatial matrix embedding (BMP)': 'تضمين مصفوفي مكاني (BMP)',
    'Spatial matrix embedding': 'تضمين مصفوفي مكاني',
    'JPEG DCT embedding (QIM)': 'تضمين JPEG في DCT (QIM)',
    'Zero-width characters': 'أحرف صفرية العرض',
    'Delete entry': 'حذف السطر',
    'History cleared.': 'تم مسح السجل.',
    'Delete your whole history? This cannot be undone.': 'هل تريد حذف سجلك كله؟ لا يمكن التراجع عن ذلك.',
  }, {
    // ---- welcome
    'New to steganography? Start here: 10 short parts with demos, a puzzle and a quiz, about 10 minutes in all. You can skip and come back any time from Learn in the menu.':
      'جديد على الستيغانوغرافيا (إخفاء المعلومات)؟ ابدأ من هنا: 10 أجزاء قصيرة فيها عروض تفاعلية ولغز واختبار، نحو 10 دقائق في المجموع. يمكنك التخطي والعودة في أي وقت من <b>تعلّم</b> في القائمة.',

    // ---- tutorial page (Member 3's step 3, not yet in i18n.js)
    'Upload the original picture or paste the text in Reveal. Leave the password blank for automatic recipient protection or enter the manual password.':
      'ارفع الصورة الأصلية أو الصق النص في <em>كشف</em>. اترك كلمة المرور فارغة للحماية التلقائية للمستلم، أو أدخل كلمة المرور اليدوية.',

    // ---- part 1: the basics
    'In short: steganography hides the fact that a message exists. Stego Studio hides your secret inside a normal picture or sentence, and can also lock it with a password.':
      '<b>باختصار:</b> الستيغانوغرافيا تُخفي حقيقة وجود رسالة. يُخفي ستيغو ستوديو سرّك داخل صورة أو جملة عادية، ويستطيع أيضًا قفله بكلمة مرور.',
    'Watch the numbers: every second, one red value changes by 1. The colours look exactly the same.':
      'راقب <b>الأرقام</b>: كل ثانية تتغير قيمة حمراء واحدة بمقدار 1. والألوان تبدو كما هي تمامًا.',
    'Think of invisible ink: the letter looks like an ordinary letter, and only someone who knows to look finds the secret. Steganography (Greek for "covered writing") does the same with computer files. The secret goes inside something ordinary, called the carrier, so nobody suspects that a secret is there at all.':
      'فكّر في الحبر السري: تبدو الرسالة الورقية عادية، ولا يجد السرَّ إلا من يعرف أين يبحث. و<strong>الستيغانوغرافيا</strong> (كلمة يونانية تعني "الكتابة المغطّاة") تفعل الشيء نفسه مع ملفات الحاسوب. يوضع السر داخل شيء عادي يُسمّى <strong>الحامل</strong>، فلا يشك أحد في وجود سرّ أصلًا.',
    'Scrambles the message into gibberish like x7#kQ9…. Anyone can see that something secret is being sent.':
      'يحوّل الرسالة إلى رموز غير مفهومة مثل <code>x7#kQ9…</code>. ويستطيع أي شخص أن يرى أن <em>شيئًا سريًا</em> يُرسَل.',
    'Key idea: encryption hides what the message says; steganography hides that there is a message. Stego Studio does both when the password lock is on.':
      '<b>الفكرة الأساسية:</b> التشفير يُخفي <em>ما</em> تقوله الرسالة؛ والستيغانوغرافيا تُخفي <em>أن</em> هناك رسالة. ويفعل ستيغو ستوديو الأمرين معًا عندما يكون القفل بكلمة مرور مفعّلًا.',
    'Reveal does the same steps backwards: it reads the hidden bits, unlocks them with the password, and turns them back into your secret.':
      'أما <b>الكشف</b> فيطبّق الخطوات نفسها بالعكس: يقرأ البتات المخفية، ويفتحها بكلمة المرور، ويعيدها إلى سرّك.',
    'With a normal password, the server keeps nothing you hide: the finished picture or text goes straight back to you, and Reveal forgets the upload once it has read it. (The optional automatic mode in Part 4 works differently: the server keeps a key for the receiver.)':
      'مع كلمة مرور عادية، لا يحتفظ الخادم بأي شيء تُخفيه: تعود الصورة أو النص النهائي إليك مباشرة، وينسى الكشف الملف المرفوع بمجرد قراءته. (أما الوضع <b>التلقائي</b> الاختياري في الجزء 4 فيعمل بطريقة مختلفة: يحتفظ الخادم بمفتاح للمستلم.)',

    // ---- part 2: pictures
    'In short: every colour in a picture is a number from 0 to 255. Changing it by 1 is invisible to the eye, so the secret is stored in tiny changes like that. Pick JPEG · WhatsApp-safe to send the picture as a normal photo, or PNG to send it as a file and hide much more.':
      '<b>باختصار:</b> كل لون في الصورة رقم من 0 إلى 255. تغييره بمقدار 1 لا تراه العين، لذا يُخزَّن السر في تغييرات صغيرة كهذه. اختر <b>JPEG · آمن لواتساب</b> لإرسال الصورة كصورة عادية، أو <b>PNG</b> لإرسالها كملف وإخفاء قدر أكبر بكثير.',
    'A picture is a grid of pixels. Every pixel has three colour values, Red, Green and Blue, each a number from 0 to 255 stored as 8 bits. The last bit matters least: changing it moves the value by only 1, which no eye can see.':
      'الصورة شبكة من <strong>البكسلات</strong>. لكل بكسل ثلاث قيم لونية: <span class="m4-r">الأحمر</span> و<span class="m4-g">الأخضر</span> و<span class="m4-b">الأزرق</span>، وكل منها رقم من 0 إلى 255 يُخزَّن في 8 بتات. <strong>البت الأخير</strong> هو الأقل أهمية: تغييره يحرّك القيمة بمقدار 1 فقط، وهذا لا تراه أي عين.',
    'Red = 204 = 11001100 → 11001101 = 205':
      'الأحمر = 204 = <code>1100110<u>0</u></code> &nbsp;→&nbsp; <code>1100110<u>1</u></code> = 205',
    'The simplest method, LSB (least significant bit), writes one secret bit into the last bit of every colour value, starting at the top-left. It works, but all the changes are packed at the top of the picture, and detection tools spot that pattern easily.':
      'أبسط طريقة، <strong>LSB</strong> (البت الأقل أهمية)، تكتب بتًا سريًا واحدًا في البت الأخير من كل قيمة لونية، بدءًا من الزاوية العلوية اليسرى. إنها تعمل، لكن كل التغييرات تتراصّ في أعلى الصورة، وأدوات الكشف ترصد هذا النمط بسهولة.',
    'The picture is cut into 8×8 tiles. Each tile gets a "busyness" score: how much neighbouring pixels differ. Leaves, waves and hair score high; a clear sky scores low. Only the busier half of the tiles is used, because tiny changes blend into texture. The score ignores the last bit, so the receiver rebuilds the exact same map from the received picture.':
      'تُقسَّم الصورة إلى مربعات 8×8. يحصل كل مربع على درجة "تفصيل": مقدار اختلاف البكسلات المتجاورة. أوراق الشجر والأمواج والشعر تنال درجة عالية؛ والسماء الصافية درجة منخفضة. لا يُستخدم إلا <strong>النصف الأكثر تفصيلًا</strong> من المربعات، لأن التغييرات الصغيرة تذوب في النقوش. وتتجاهل الدرجة البت الأخير، لذا يعيد المستلم بناء الخريطة نفسها تمامًا من الصورة التي وصلته.',
    'The usable colour values are put into groups of 7, numbered 1 to 7. Take the numbers of the values whose last bit is 1 and combine them with XOR: the 3-bit result is the hidden data. To make it say the 3 bits we want, we change at most one value by 1.':
      'توضع القيم اللونية القابلة للاستخدام في <strong>مجموعات من 7</strong>، مرقّمة من 1 إلى 7. خذ أرقام القيم التي آخر بت فيها 1 واجمعها بعملية XOR: الناتج ذو البتات الثلاثة <em>هو</em> البيانات المخفية. ولجعله يقول البتات الثلاثة التي نريدها، نغيّر <strong>قيمة واحدة على الأكثر</strong> بمقدار 1.',
    'The groups are not used top to bottom. A random-looking order comes from a salt (16 random bytes chosen for every message) and, when locked, from the password too. Every picture uses different pixels, spread over the whole image.':
      'لا تُستخدم المجموعات من الأعلى إلى الأسفل. بل يأتي ترتيب يبدو عشوائيًا من <strong>الملح</strong> (16 بايتًا عشوائيًا تُختار لكل رسالة)، ومن كلمة المرور أيضًا عند القفل. فتستخدم كل صورة بكسلات مختلفة، موزّعة على الصورة كلها.',
    "Before the secret comes a 43-byte header: the tag ILAB (so the app recognises its own pictures), version, method, whether it is locked, the secret's length, the salt, the encryption nonce and a CRC check value. It sits in a fixed public order, so the receiver can find it first.":
      'قبل السر تأتي <strong>ترويسة من 43 بايت</strong>: الوسم <code>ILAB</code> (ليتعرّف التطبيق على صوره)، والإصدار، والطريقة، وهل هو مقفل، وطول السر، والملح، وnonce التشفير، وقيمة فحص CRC. وهي في ترتيب ثابت وعلني، ليجدها المستلم أولًا.',
    'Before handing you the picture, the app checks its own work: it reads the secret back out and makes sure it matches exactly.':
      'قبل أن يسلّمك الصورة، <strong>يتحقق التطبيق من عمله</strong>: يقرأ السر منها مجددًا ويتأكد من أنه مطابق تمامًا.',
    'On the Hide page, choose the format by how you will send the picture. The meter shows exactly how much fits in your picture before you type. The trade-off: JPEG survives chat apps but is easy to detect; PNG is hard to detect but must be sent as a file.':
      'في صفحة الإخفاء، اختر التنسيق حسب <b>طريقة إرسالك للصورة</b>. يُظهر المقياس بالضبط كم يتسع في صورتك قبل أن تكتب. والمفاضلة: JPEG يصمد أمام تطبيقات الدردشة لكن كشفه سهل؛ وPNG صعب الكشف لكن يجب إرساله كملف.',
    'JPEG · WhatsApp-safe (the default)':
      '<b>JPEG · آمن لواتساب</b> (الافتراضي)',
    "A different method: it nudges the picture's JPEG frequency values (QIM on DCT coefficients) and repeats every bit with error correction. Big pictures are shrunk to at most 1024 px, a size chat apps do not resize.":
      'طريقة مختلفة: تحرّك قليلًا قيم التردد JPEG في الصورة (<em>QIM</em> على معاملات DCT) وتكرر كل بت مع تصحيح الأخطاء. وتُصغَّر الصور الكبيرة إلى 1024 px على الأكثر، وهو حجم لا تغيّره تطبيقات الدردشة.',
    'As a normal photo. It survives chat apps re-compressing it, but not resizing or cropping. Changes can be faintly visible, and it is easy to detect (see Part 8).':
      'كصورة عادية. يصمد عندما تعيد تطبيقات الدردشة ضغطه، لكن لا يصمد أمام تغيير الحجم أو القص. قد تكون التغييرات ظاهرة قليلًا، و<b>كشفه سهل</b> (انظر الجزء 8).',
    'As a file (in WhatsApp: as a Document). Converting it to JPEG, resizing, cropping or a screenshot erases the secret. Much harder to detect.':
      'كـ<b>ملف</b> (في واتساب: كمستند). التحويل إلى JPEG أو تغيير الحجم أو القص أو لقطة الشاشة يمحو السر. وكشفه أصعب بكثير.',
    'Odd sizes are fine. Any width and height works; tiny pictures (under about 25 × 25) are refused with a clear message.':
      '<b>الأحجام غير المعتادة لا مشكلة فيها.</b> أي عرض وارتفاع يصلح؛ أما الصور الصغيرة جدًا (أقل من نحو 25 × 25) فتُرفض برسالة واضحة.',
    'Black-and-white pictures stay black-and-white, so no colour gives the secret away. They hold about a third as much.':
      '<b>الصور بالأبيض والأسود تبقى بالأبيض والأسود</b>، فلا يفضح أي لون السر. وتتسع لنحو الثلث فقط.',
    'Use your own detailed photos. The 10 gallery pictures are public, so anyone can compare yours with the original and see every changed value.':
      '<b>استخدم صورك الخاصة الغنية بالتفاصيل.</b> صور المعرض العشر عامة، فيستطيع أي شخص مقارنة صورتك بالأصل ورؤية كل قيمة تغيّرت.',
    'iPhone HEIC photos (and phone JPEGs) can be used as the starting picture; the result is saved as JPEG, PNG or BMP.':
      'يمكن استخدام صور آيفون <b>HEIC</b> (وصور JPEG من الهاتف) كصورة بداية؛ وتُحفظ النتيجة بصيغة JPEG أو PNG أو BMP.',
    'Reveal reads either method, whatever the file type, and says in plain words when a picture holds no message.':
      '<b>يقرأ الكشف كلتا الطريقتين</b>، أيًّا كان نوع الملف، ويخبرك بكلمات واضحة عندما لا تحمل الصورة أي رسالة.',

    // ---- part 3: text
    'In short: some characters are completely invisible. The secret is turned into these characters and spread between the words of your sentence. The sentence looks exactly the same, but it gets longer.':
      '<b>باختصار:</b> بعض الأحرف غير مرئية تمامًا. يتحول السر إلى هذه الأحرف ويُوزَّع بين كلمات جملتك. تبدو الجملة كما هي تمامًا، لكنها تصبح أطول.',
    "Unicode, the system computers use for all the world's letters, includes characters that are completely invisible and take no space. They exist for languages such as Arabic and Persian, to control how letters join. Stego Studio uses four of them, so each invisible character carries 2 bits:":
      'يتضمن Unicode، النظام الذي تستخدمه الحواسيب لكل حروف العالم، أحرفًا <strong>غير مرئية تمامًا</strong> ولا تشغل أي مساحة. وُجدت للغات مثل العربية والفارسية، للتحكم في اتصال الحروف. يستخدم ستيغو ستوديو <strong>أربعة</strong> منها، لذا يحمل كل حرف غير مرئي <strong>بتّين</strong>:',
    'Arabic text: if the sentence has Arabic letters, only U+200B and U+2060 are used, 1 bit each, so they never break how Arabic letters join.':
      '<b>النص العربي:</b> إذا كانت الجملة تحتوي على حروف عربية، يُستخدم U+200B وU+2060 فقط، بت واحد لكل منهما، فلا يكسران أبدًا اتصال الحروف العربية.',
    'The secret becomes bytes. Each byte (8 bits) becomes 4 invisible characters (8 in Arabic text).':
      'يتحول السر إلى بايتات. ويصبح كل بايت (8 بتات) <strong>4 أحرف غير مرئية</strong> (8 في النص العربي).',
    'A tiny header goes in front: the tag DS and the length, with a CRC check at the end. A locked secret uses the tag DL and carries the salt, nonce and an authentication tag instead.':
      'توضع في البداية ترويسة صغيرة: الوسم <code>DS</code> والطول، مع فحص CRC في النهاية. أما السر المقفل فيستخدم الوسم <code>DL</code> ويحمل بدلًا من ذلك الملح وnonce ووسم تحقق.',
    'The invisible characters are spread out after the spaces of your sentence, a few after each space, in order. Reveal collects them all, in reading order, and puts the secret back together.':
      'تُوزَّع الأحرف غير المرئية <strong>بعد مسافات</strong> جملتك، بضعة أحرف بعد كل مسافة، بالترتيب. ويجمعها الكشف كلها بترتيب القراءة، ويعيد تركيب السر.',
    'The sentence looks exactly the same and survives copy and paste in many apps. It can hold up to 65,535 bytes, whatever the sentence. A longer sentence spreads the characters thinner; a sentence with no spaces gets them all at the end.':
      'تبدو الجملة كما هي <strong>تمامًا</strong> وتصمد أمام النسخ واللصق في تطبيقات كثيرة. وتتسع لما يصل إلى 65,535 بايت، أيًّا كانت الجملة. الجملة الأطول توزّع الأحرف على نطاق أوسع؛ والجملة التي بلا مسافات توضع كل الأحرف في نهايتها.',

    // ---- part 4: password lock
    'In short: the lock (on by default) encrypts the secret, so only someone with the password can read it. Automatic mode does the same for another Stego Studio account, with no password to share. Without a lock, the secret is hidden but not protected.':
      '<b>باختصار:</b> القفل (مفعّل افتراضيًا) يشفّر السر، فلا يقرؤه إلا من يملك كلمة المرور. والوضع التلقائي يفعل الشيء نفسه لحساب آخر في ستيغو ستوديو، دون كلمة مرور تحتاج إلى مشاركتها. ومن دون قفل، يكون السر مخفيًا لكنه غير محمي.',
    'Your password and the random salt go through scrypt, a deliberately slow function that turns the password into a 256-bit key. Slow means guessing passwords is expensive.':
      'تمرّ كلمة مرورك والملح العشوائي عبر <strong>scrypt</strong>، وهي دالة بطيئة عمدًا تحوّل كلمة المرور إلى مفتاح من 256 بت. والبطء يعني أن تخمين كلمات المرور مكلف.',
    'The secret is encrypted with AES-256-GCM. GCM adds a 16-byte "seal" (authentication tag): if the password is wrong or one bit of the file was changed, the app refuses instead of showing garbage.':
      'يُشفَّر السر بـ <strong>AES-256-GCM</strong>. يضيف GCM "ختمًا" من 16 بايت (وسم تحقق): إذا كانت كلمة المرور خاطئة <em>أو</em> تغيّر بت واحد من الملف، يرفض التطبيق بدل أن يُظهر كلامًا بلا معنى.',
    'For pictures, the password also decides which pixels hold the secret.':
      'في الصور، تحدد كلمة المرور أيضًا <strong>أي البكسلات</strong> تحمل السر.',
    'The receiver needs the same password. Share it another way than the picture, for example by phone or in person. If the password is forgotten, the secret cannot be recovered by anyone, because the app never stores the password or the secret.':
      'يحتاج المستلم إلى كلمة المرور نفسها. شاركها <strong>بطريقة أخرى</strong> غير الصورة، مثلًا بالهاتف أو وجهًا لوجه. وإذا نُسيت كلمة المرور فلن يستطيع أحد استعادة السر، لأن التطبيق لا يخزّن كلمة المرور ولا السر أبدًا.',
    'If the receiver also has a Stego Studio account, you can switch on Automatic recipient protection and type their registered e-mail instead of a password:':
      'إذا كان لدى المستلم أيضًا حساب في ستيغو ستوديو، يمكنك تفعيل <b>الحماية التلقائية للمستلم</b> وكتابة بريده المسجّل بدل كلمة مرور:',
    "You send the picture or text normally. When the receiver uploads it to Reveal, the server recognises it (by a fingerprint of its hidden header, never the secret) and unlocks it, but only for that receiver's account: anyone else gets nothing.":
      'ترسل الصورة أو النص كالمعتاد. وعندما يرفعها المستلم إلى الكشف، يتعرّف عليها الخادم (ببصمة من ترويستها المخفية، لا من السر أبدًا) ويفتحها، لكن <strong>لحساب ذلك المستلم فقط</strong>: أي شخص آخر لا يحصل على شيء.',
    'The server is trusted. It holds the keys, so it could unlock the secret. This is not end-to-end encryption.':
      '<b>الخادم موثوق به.</b> يحتفظ بالمفاتيح، لذا يستطيع فتح السر. وهذا ليس تشفيرًا من طرف إلى طرف.',
    'Several pictures work too. Split and spread secrets can use automatic protection; send the receiver every picture.':
      '<b>تعمل مع عدة صور أيضًا.</b> يمكن للأسرار المقسّمة أو الموزّعة استخدام الحماية التلقائية؛ أرسل إلى المستلم كل الصور.',
    'The secret can still be detected. Like the password lock, it protects what the secret says, not the fact that it exists.':
      '<b>ما زال من الممكن كشف السر.</b> مثل القفل بكلمة مرور، يحمي ما يقوله السر، لا حقيقة وجوده.',
    'You can switch off Manual password protection (with automatic mode off). The page then warns you: anyone with the app can read the secret. An unlocked secret is protected only by a 32-bit CRC check value, which catches accidents but not attackers.':
      'يمكنك إطفاء <b>الحماية اليدوية بكلمة مرور</b> (مع إطفاء الوضع التلقائي). عندها تحذّرك الصفحة: أي شخص لديه التطبيق يستطيع قراءة السر. فالسر غير المقفل لا يحميه إلا قيمة فحص <strong>CRC</strong> من 32 بت، تكشف الأخطاء العرضية لا المهاجمين.',
    'The birthday attack (the same maths as the "birthday paradox") shows why: two different messages with the same CRC turn up after only about 80,000 tries on average, out of 4.3 billion possible values. So a hidden secret could be swapped for a fake one that still passes the check. With the lock on, AES-GCM catches any change.':
      '<strong>هجوم عيد الميلاد</strong> (الرياضيات نفسها التي وراء "مفارقة عيد الميلاد") يبيّن السبب: تظهر رسالتان مختلفتان لهما CRC نفسه بعد نحو 80,000 محاولة فقط في المتوسط، من أصل 4.3 مليار قيمة ممكنة. لذا يمكن استبدال السر المخفي بآخر مزيف يجتاز الفحص. ومع تفعيل القفل، يكشف AES-GCM أي تغيير.',

    // ---- part 5: extra options
    'In short: a secret can be split into two pictures, be spread over several pictures, or be shared as a QR code. These options change only what is hidden; the hiding itself is the same.':
      '<b>باختصار:</b> يمكن تقسيم السر على صورتين، أو توزيعه على عدة صور، أو مشاركته كرمز QR. هذه الخيارات تغيّر <em>ما</em> يُخفى فقط؛ أما الإخفاء نفسه فهو ذاته.',
    'The secret becomes two halves, each hidden in its own picture. Each half alone is pure random noise; only both together give the secret. It works like a one-time pad:':
      'يصبح السر نصفين، كلٌّ منهما مخفي في صورته الخاصة. <strong>كل نصف وحده ضجيج عشوائي خالص</strong>؛ ولا يعطي السرَّ إلا النصفان معًا. ويعمل ذلك مثل لوحة المرة الواحدة (one-time pad):',
    'Make a random "pad" R exactly as long as the secret M.':
      'اصنع "لوحة" عشوائية <b>R</b> بطول السر <b>M</b> نفسه تمامًا.',
    'Picture 1 hides R. Picture 2 hides M XOR R.':
      'الصورة 1 تُخفي <b>R</b>. والصورة 2 تُخفي <b>M XOR R</b>.',
    'Reveal XORs the two halves: R XOR (M XOR R) = M.':
      'يطبّق الكشف XOR على النصفين: <b>R XOR (M XOR R) = M</b>.',
    'Each half also carries a small label (tag SPLIT1, a random message id and "half 1" or "half 2"), so Reveal accepts them in any order and refuses halves of two different secrets.':
      'يحمل كل نصف أيضًا ملصقًا صغيرًا (الوسم <code>SPLIT1</code>، ومعرّف رسالة عشوائي، و"النصف 1" أو "النصف 2")، لذا يقبلهما الكشف بأي ترتيب ويرفض نصفين من سرّين مختلفين.',
    'When a secret is too long for one picture, up to 10 pictures can be used. The secret is cut into numbered pieces that fit each picture. Each piece carries a small label (tag CHAIN1, the message id, its number and the total), so Reveal puts them back in order, whatever order you upload them in, and says exactly which one is missing ("Add picture 2 of 3"). If the secret already fits in the first picture, you get one normal picture.':
      'عندما يكون السر أطول من أن تتسع له صورة واحدة، يمكن استخدام ما يصل إلى 10 صور. يُقسَّم السر إلى <strong>قطع مرقّمة</strong> تناسب كل صورة. تحمل كل قطعة ملصقًا صغيرًا (الوسم <code>CHAIN1</code>، ومعرّف الرسالة، ورقمها، والعدد الكلي)، لذا يعيد الكشف ترتيبها أيًّا كان ترتيب رفعك لها، ويخبرك بالضبط بأيها الناقصة ("أضف الصورة 2 من 3"). وإذا كان السر يتسع أصلًا في الصورة الأولى، تحصل على صورة عادية واحدة.',
    "A stego sentence can be shown as a QR code, to scan with a phone and paste into Reveal. The invisible characters survive because a QR code stores the text's exact bytes. But they take a lot of room: each invisible character takes 3 bytes in the code and each hidden byte needs 4 of them, so only short secrets fit. A secret that is too long gets a clear error instead of a broken code.":
      'يمكن عرض جملة الستيغو كـ<strong>رمز QR</strong>، لمسحه بالهاتف ولصقه في الكشف. تصمد الأحرف غير المرئية لأن رمز QR يخزّن بايتات النص كما هي بالضبط. لكنها تشغل مساحة كبيرة: كل حرف غير مرئي يأخذ 3 بايتات في الرمز، وكل بايت مخفي يحتاج إلى 4 منها، لذا لا تتسع إلا الأسرار القصيرة. والسر الأطول من اللازم يحصل على رسالة خطأ واضحة بدل رمز معطوب.',

    // ---- part 6: step by step
    'In short: type a secret (or pick an example) and watch every step happen on a real picture (in PNG mode) or sentence. It runs the exact same code as the Hide button. Press Play to watch it on its own, and answer the "Predict first" questions as you go.':
      '<b>باختصار:</b> اكتب سرًّا (أو اختر مثالًا) وشاهد كل خطوة تحدث على صورة حقيقية (في وضع PNG) أو جملة. يشغّل الشيفرة نفسها تمامًا التي يشغّلها زر الإخفاء. اضغط <b>تشغيل</b> لتشاهده يعمل وحده، وأجب عن أسئلة "توقّع أولًا" أثناء التقدم.',
    'Computers store text as numbers. Each character becomes one or more bytes (UTF-8), and each byte is 8 bits.':
      'تخزّن الحواسيب النصوص كأرقام. يصبح كل حرف <b>بايتًا</b> واحدًا أو أكثر (UTF-8)، وكل بايت هو <b>8 بتات</b>.',
    'Not locked: your message bytes are hidden as they are, followed by a 4-byte CRC check that detects damage. Anyone with our app could reveal it.':
      'غير مقفلة: تُخفى بايتات رسالتك كما هي، يليها فحص CRC من 4 بايتات يكشف التلف. <b>يستطيع أي شخص لديه تطبيقنا كشفها.</b>',
    'Blue = busy areas that can hold data':
      '<b style="color:#4682ff">الأزرق</b> = مناطق مفصّلة يمكنها حمل البيانات',
    'Here are the real groups from your picture. Number the 7 values 1–7, take the numbers of the values whose last bit is 1, and XOR them together. The 3-bit result is what the group "says". To make it say our bits, change at most one value by 1.':
      'هذه هي <b>المجموعات الحقيقية</b> من صورتك. رقّم القيم السبع من 1 إلى 7، وخذ أرقام القيم التي آخر بت فيها <b>1</b>، واجمعها بعملية XOR. الناتج ذو البتات الثلاثة هو ما "تقوله" المجموعة. ولجعلها تقول بتاتنا، غيّر <b>قيمة واحدة على الأكثر</b> بمقدار 1.',
    'Can you see a difference? The map on the right marks every pixel that changed in magenta.':
      'هل ترى فرقًا؟ الخريطة على اليمين تعلّم كل بكسل تغيّر باللون <b style="color:#ff00c8">الأرجواني</b>.',
    'The changes are scattered over the busy areas and not packed at the top, as they would be with plain LSB. That makes them much harder for detection tools to find.':
      'التغييرات <b>مبعثرة</b> على المناطق المفصّلة وليست متراصّة في الأعلى كما في LSB العادي. وهذا يجعل عثور أدوات الكشف عليها أصعب بكثير.',
    'Locked: the salt, nonce and encrypted bytes look random, and the 16-byte tag at the end detects a wrong password or any edit.':
      '<b>مقفلة:</b> الملح وnonce والبايتات المشفّرة تبدو عشوائية، والوسم ذو الـ 16 بايت في النهاية يكشف كلمة المرور الخاطئة أو أي تعديل.',

    // ---- part 5 split demo
    'Press Split it again: both halves change completely every time, yet together they always give back the same message.':
      'اضغط <b>قسّمها</b> مجددًا: يتغير النصفان كليًا في كل مرة، ومع ذلك يعيدان معًا الرسالة نفسها دائمًا.',

    // ---- part 7: labs
    'In short: two experiments. The first attacks a hidden secret with a real detection method; the second checks which everyday changes destroy a secret. (The Testing tab goes further, with every detector the team built and a "wipe it like a censor" button.)':
      '<b>باختصار:</b> تجربتان. الأولى تهاجم سرًّا مخفيًا بطريقة كشف حقيقية؛ والثانية تفحص أي التغييرات اليومية تدمّر السر. (ويذهب تبويب الاختبار أبعد من ذلك، بكل أدوات الكشف التي بناها الفريق وزر "امسحه كما يفعل الرقيب".)',
    "Steganalysis is the science of finding hidden messages. This lab hides the same random secret in the same picture two ways, with plain LSB (the textbook method) and with Stego Studio's PNG mode, then attacks both:":
      '<strong>تحليل الإخفاء</strong> هو علم <em>العثور</em> على الرسائل المخفية. يُخفي هذا المختبر <strong>السر العشوائي نفسه</strong> في الصورة نفسها بطريقتين، بـ <b>LSB العادي</b> (الطريقة المدرسية) وبـ <b>وضع PNG في ستيغو ستوديو</b>، ثم يهاجم الاثنتين:',
    'The chi-square attack (Westfeld & Pfitzmann). LSB hiding makes each pair of colour values (like 100 and 101) appear almost equally often. The attack reads the picture from top to bottom and measures how "suspiciously equal" those pairs are, giving a 0–100% chance that data is hidden.':
      '<b>هجوم مربع كاي (chi-square)</b> (Westfeld &amp; Pfitzmann). إخفاء LSB يجعل كل زوج من القيم اللونية (مثل 100 و101) يظهر بالتكرار نفسه تقريبًا. يقرأ الهجوم الصورة من الأعلى إلى الأسفل ويقيس مدى "التساوي المريب" لهذه الأزواج، فيعطي احتمالًا من 0 إلى 100% لوجود بيانات مخفية.',
    'The red line jumps to 100% exactly where plain LSB wrote its data: the attack finds it. The blue line follows the grey reference, so our app looks like a picture with nothing hidden.':
      'يقفز <b style="color:#dc2626">الخط الأحمر</b> إلى 100% في الموضع الذي كتب فيه LSB العادي بياناته بالضبط: الهجوم يجدها. أما <b style="color:#2563eb">الخط الأزرق</b> فيتبع المرجع الرمادي، فيبدو تطبيقنا كصورة لا شيء مخفي فيها.',
    'The red line jumps to 100% exactly where plain LSB wrote its data: the attack finds it. The blue line follows the grey reference, so our app looks like a picture with nothing hidden. (The grey line also rises at the very top: smooth areas like a sky can cause false alarms, which is why we compare against the clean picture.)':
      'يقفز <b style="color:#dc2626">الخط الأحمر</b> إلى 100% في الموضع الذي كتب فيه LSB العادي بياناته بالضبط: الهجوم يجدها. أما <b style="color:#2563eb">الخط الأزرق</b> فيتبع المرجع الرمادي، فيبدو تطبيقنا كصورة لا شيء مخفي فيها. (يرتفع الخط الرمادي أيضًا في أعلى الصورة: المناطق الملساء كالسماء قد تسبب إنذارات كاذبة، ولهذا نقارن بالصورة النظيفة.)',
    "Try Large: the more you hide, the easier any method is to detect. Stronger detectors (RS analysis, machine learning) exist; no method is undetectable, but ours makes the attacker's job much harder.":
      'جرّب <b>كبير</b>: كلما أخفيت أكثر، صار كشف أي طريقة أسهل. توجد أدوات كشف أقوى (تحليل RS، التعلّم الآلي)؛ لا توجد طريقة يستحيل كشفها، لكن طريقتنا تجعل مهمة المهاجم أصعب بكثير.',
    'The app also has a JPEG (WhatsApp-safe) mode designed to survive JPEG re-saving. When it is available on the server, a second column appears here.':
      'لدى التطبيق أيضًا وضع <b>JPEG (آمن لواتساب)</b> مصمَّم ليصمد عند إعادة الحفظ بصيغة JPEG. عندما يكون متاحًا على الخادم، يظهر هنا عمود ثانٍ.',
    'Lesson: to send a picture as a normal photo in a chat app, hide it as JPEG · WhatsApp-safe. A PNG or BMP must be sent as a file (in WhatsApp: as a Document), because chat apps convert photos to JPEG, which erases a PNG message.':
      '<b>الدرس:</b> لإرسال صورة كصورة عادية في تطبيق دردشة، أخفِ السر بصيغة <b>JPEG · آمن لواتساب</b>. أما PNG أو BMP فيجب إرسالها كـ<b>ملف</b> (في واتساب: كمستند)، لأن تطبيقات الدردشة تحوّل الصور إلى JPEG، وهذا يمحو رسالة PNG.',

    // ---- part 8: compare & limits
    'In short: Stego Studio is harder to detect than textbook methods and explains itself, unlike most existing tools. But no method is undetectable, and edited files lose the secret.':
      '<b>باختصار:</b> ستيغو ستوديو أصعب كشفًا من الطرق المدرسية ويشرح نفسه، على عكس معظم الأدوات الموجودة. لكن لا توجد طريقة يستحيل كشفها، والملفات المعدّلة تفقد السر.',
    'No method is undetectable. Our PNG mode resists the classic detectors much better than plain LSB (caught in 16–37% of photos instead of 82–100% at the largest size), but the team tested only classic detectors; machine-learning detectors are stronger.':
      '<b>لا توجد طريقة يستحيل كشفها.</b> يقاوم وضع PNG لدينا أدوات الكشف الكلاسيكية أفضل بكثير من LSB العادي (كُشف في 16–37% من الصور بدل 82–100% عند أكبر حجم)، لكن الفريق اختبر أدوات الكشف الكلاسيكية فقط؛ وأدوات الكشف بالتعلّم الآلي أقوى.',
    "The header gives it away to someone with our code. The 43-byte header (and the text tags DS/DL) is public by design, so anyone with the team's code can tell that a file holds a secret and how long it is, even when locked. The password protects the content, not the fact that there is a secret.":
      '<b>الترويسة تفضحه لمن يملك شيفرتنا.</b> الترويسة ذات الـ 43 بايت (ووسوم النص <code>DS</code>/<code>DL</code>) علنية عن قصد، لذا يستطيع أي شخص لديه شيفرة الفريق معرفة أن الملف يحمل سرًّا وما طوله، حتى عندما يكون مقفلًا. كلمة المرور تحمي <em>المحتوى</em>، لا حقيقة وجود سرّ.',
    'Edited files lose the secret. Resizing, cropping, screenshots or filters destroy any picture secret, and JPEG conversion (which chat apps do to photos) destroys a PNG secret. Send PNGs as files, or use JPEG · WhatsApp-safe.':
      '<b>الملفات المعدّلة تفقد السر.</b> تغيير الحجم أو القص أو لقطات الشاشة أو المرشّحات تدمّر أي سرّ في صورة، والتحويل إلى JPEG (الذي تفعله تطبيقات الدردشة بالصور) يدمّر سرّ PNG. أرسل صور PNG كملفات، أو استخدم JPEG · آمن لواتساب.',
    'JPEG · WhatsApp-safe is much easier to detect than PNG. To survive re-compression it changes the picture far more: picture quality is about 34–40 dB, against 60–90 dB in PNG mode, even for a 2-letter secret.':
      '<b>JPEG · آمن لواتساب أسهل كشفًا بكثير من PNG.</b> لكي يصمد أمام إعادة الضغط يغيّر الصورة أكثر بكثير: جودة الصورة نحو 34–40 dB، مقابل 60–90 dB في وضع PNG، حتى لسرّ من حرفين.',
    'A censor can wipe secrets without finding them, by randomising every last bit: PNG secrets are destroyed (only the JPEG mode survives).':
      '<b>يستطيع الرقيب مسح الأسرار دون العثور عليها،</b> بجعل كل بت أخير عشوائيًا: تُدمَّر أسرار PNG (وضع JPEG وحده يصمد).',
    'Automatic mode trusts the server, which holds the keys. It is not end-to-end encryption.':
      '<b>الوضع التلقائي يثق بالخادم،</b> الذي يحتفظ بالمفاتيح. وهو ليس تشفيرًا من طرف إلى طرف.',
    'Invisible characters can be found or removed by a scanner, a character counter or some apps.':
      '<b>يمكن العثور على الأحرف غير المرئية أو إزالتها</b> بماسح، أو بعدّاد أحرف، أو ببعض التطبيقات.',
    'Gallery pictures are public: compared with the original, every change shows. Use your own photos.':
      '<b>صور المعرض عامة:</b> عند مقارنتها بالأصل يظهر كل تغيير. استخدم صورك الخاصة.',
    'Split and spread secrets need every picture. Losing or editing one loses the whole secret.':
      '<b>الأسرار المقسّمة والموزّعة تحتاج إلى كل صورها.</b> فقدان إحداها أو تعديلها يُضيع السر كله.',
    'Steganography hides that there is a secret; encryption hides what it says. Use both.':
      'الستيغانوغرافيا تُخفي <em>أن</em> هناك سرًّا؛ والتشفير يُخفي <em>ما</em> يقوله. استخدم الاثنين.',

    // ---- part 9 and 10
    'In short: 5 quick questions, picked at random, so every try is different. Pick an answer to see right away whether it is correct and why.':
      '<b>باختصار:</b> 5 أسئلة سريعة، مختارة عشوائيًا، فتختلف كل محاولة. اختر إجابة لترى فورًا هل هي صحيحة ولماذا.',
    'In short: ask anything about Stego Studio in your own words and get a short answer, with a link to the part that explains more. Not sure what to ask? Pick a suggestion.':
      '<b>باختصار:</b> اسأل أي شيء عن ستيغو ستوديو بكلماتك الخاصة واحصل على إجابة قصيرة، مع رابط إلى الجزء الذي يشرح أكثر. لست متأكدًا مما تسأل؟ اختر اقتراحًا.',

    // ---- history
    'Every message you hide or reveal is listed here. For privacy, the secret itself is never stored, only its length.':
      'كل رسالة تُخفيها أو تكشفها تظهر هنا. وحفاظًا على الخصوصية، <b>لا يُخزَّن</b> السر نفسه أبدًا، بل طوله فقط.',
  }, [
    // ---- progress, part headings, Back/Next
    [/^Part (\d+) of (\d+)$/, (m) => `الجزء ${m[1]} من ${m[2]}`],
    [/^(\d+) of (\d+) parts visited$/, (m) => `زرت ${m[1]} من ${m[2]} أجزاء`],
    [/^All (\d+) parts visited$/, (m) => `زرت كل الأجزاء الـ ${m[1]}`],
    [/^← (\d+)\. (.+)$/, (m) => `→ ${m[1]}. ${T(m[2])}`],
    [/^(\d+)\. (.+) →$/, (m) => `${m[1]}. ${T(m[2])} ←`],

    // ---- walkthrough player
    [new RegExp(`^(\\d+)\\. (${stepRe})$`), (m) => `${m[1]}. ${STEPS[m[2]]}`],
    [new RegExp(`^Step (\\d+) of (\\d+): (${stepRe})$`), (m) => `الخطوة ${m[1]} من ${m[2]}: ${STEPS[m[3]]}`],

    // ---- part 1 / 3 demos
    [/^On screen: (\d+) characters\. Really there: (\d+)\. It hides the word "Hi" \(the real app also adds a small header\)\.$/,
      (m) => `على الشاشة: ${m[1]} حرفًا. الموجود فعلًا: ${m[2]}. إنها تُخفي كلمة "Hi" (التطبيق الحقيقي يضيف أيضًا ترويسة صغيرة).`],
    [/^The real app adds (\d+) more for the header and the CRC check \(more with a password\), then spreads them after the spaces\.$/,
      (m) => `يضيف التطبيق الحقيقي ${m[1]} حرفًا آخر للترويسة وفحص CRC (وأكثر مع كلمة مرور)، ثم يوزّعها بعد المسافات.`],

    // ---- part 2 puzzle and picture-walkthrough groups
    [/^Value (\d+): (\d+), last bit ([01])$/, (m) => `القيمة ${m[1]}: ${m[2]}، البت الأخير ${m[3]}`],
    [/^Values whose last bit is 1: (.+) → XOR =$/, (m) => `القيم التي آخر بت فيها 1: ${m[1] === 'none' ? 'لا شيء' : m[1]} ← XOR =`],
    [/^Done with (\d+) changes?\.$/, (m) => `تم بتغيير ${m[1] === '1' ? 'واحد' : m[1]}.`],
    [/^It works, but you used (\d+) changes\.$/, (m) => `نجح ذلك، لكنك استخدمت ${m[1]} تغييرات.`],
    [/^One is always enough: XOR what the group says \(([01]+)\) with what you need \(([01]+)\) = ([01]+) = (\d+), so change only #(\d+)\.$/,
      (m) => `يكفي تغيير واحد دائمًا: طبّق XOR بين ما تقوله المجموعة (${m[1]}) وما تحتاجه (${m[2]}) = ${m[3]} = ${m[4]}، لذا غيّر #${m[5]} فقط.`],
    [/^(\d+) changes? so far\.$/, (m) => (m[1] === '1' ? 'تغيير واحد حتى الآن.' : `${m[1]} تغييرات حتى الآن.`)],
    [/^\. XOR it with what you need: ([01]+) XOR ([01]+) =$/, (m) => `. طبّق XOR بينها وبين ما تحتاجه: ${m[1]} XOR ${m[2]} =`],
    [/^Group (\d+) hides the bits$/, (m) => `المجموعة ${m[1]} تُخفي البتات`],

    // ---- picture walkthrough
    [/^Your message has (\d+) characters?\. How many bits will it become\?$/, (m) => `رسالتك فيها ${m[1]} ${m[1] === '1' ? 'حرف' : 'حرفًا'}. كم بتًا ستصبح؟`],
    [/^Every byte is 8 bits\. (Each of these characters is 1 byte|Some characters \(like Arabic letters or emoji\) take 2 to 4 bytes), so ([\d,]+) bytes × 8 = ([\d,]+) bits\.$/,
      (m) => `كل بايت 8 بتات. ${m[1].startsWith('Each') ? 'كل حرف من هذه الأحرف بايت واحد' : 'بعض الأحرف (مثل الحروف العربية أو الرموز التعبيرية) تأخذ من 2 إلى 4 بايتات'}، لذا ${m[2]} بايت × 8 = ${m[3]} بت.`],
    [/^Group (\d+) below "says" (\d+), but it must hide (\d+)\. Which value has to change\?$/,
      (m) => `المجموعة ${m[1]} أدناه "تقول" ${m[2]}، لكن يجب أن تُخفي ${m[3]}. أي قيمة يجب أن تتغير؟`],
    [/^Value #(\d+)$/, (m) => `القيمة #${m[1]}`],
    [/^(\d+) XOR (\d+) = ([01]+) = (\d+), so only value #(\d+) changes, by 1\.$/,
      (m) => `${m[1]} XOR ${m[2]} = ${m[3]} = ${m[4]}، لذا لا تتغير إلا القيمة #${m[5]}، بمقدار 1.`],
    [/^([\d,]+) bytes = ([\d,]+) bits$/, (m) => `${m[1]} بايت = ${m[2]} بت`],
    [/^(\d+)-byte header$/, (m) => `ترويسة من ${m[1]} بايت`],
    [/^(\d+) B$/, (m) => `${m[1]} بايت`],
    [/^([\d,]+) bytes$/, (m) => `${m[1]} بايت`],
    [/^Then the message itself \(([\d,]+) bytes\):$/, (m) => `ثم الرسالة نفسها (${m[1]} بايت):`],
    [/^That is ([\d,]+) bytes of message \+ 16 bytes of authentication tag\.$/, (m) => `أي ${m[1]} بايت من الرسالة + 16 بايتًا لوسم التحقق.`],
    [/^Total: ([\d,]+) bits to hide( \(only part shown\))?\.$/, (m) => `المجموع: ${m[1]} بت للإخفاء${m[2] ? ' (يظهر جزء منها فقط)' : ''}.`],
    [/^The picture \((\d+)×(\d+)\) is cut into$/, (m) => `تُقسَّم الصورة (${m[1]}×${m[2]}) إلى`],
    [/^busier half \(([\d,]+) tiles\)$/, (m) => `النصف الأكثر تفصيلًا (${m[1]} مربعًا)`],
    [/^\. This picture has ([\d,]+) groups, enough for$/, (m) => `. في هذه الصورة ${m[1]} مجموعة، تكفي لـ`],
    [/^Hiding the same ([\d,]+) bits with plain LSB would change about$/, (m) => `إخفاء البتات نفسها (${m[1]} بتًا) بطريقة LSB العادية كان سيغيّر نحو`],
    [/^Plain LSB ≈ ([\d,]+)$/, (m) => `LSB العادي ≈ ${m[1]}`],
    [/^Our app = ([\d,]+)$/, (m) => `تطبيقنا = ${m[1]}`],
    [/^Read the header groups in the public order, XOR each group → (\d+) bytes\. Check the tag$/,
      (m) => `يقرأ مجموعات الترويسة بالترتيب العلني، ويطبّق XOR على كل مجموعة ← ${m[1]} بايت. ويتحقق من الوسم`],

    // ---- text walkthrough
    [/^Showing the first (\d+) of (\d+) bytes\.$/, (m) => `يظهر أول ${m[1]} من ${m[2]} بايت.`],
    [/^Tag '(\w+)'$/, (m) => `الوسم '${m[1]}'`],
    [/^The package is ([\d,]+) bytes\. How many invisible characters will it become\?$/, (m) => `الحزمة ${m[1]} بايت. كم حرفًا غير مرئي ستصبح؟`],
    [/^Each character holds 2 bits, so each byte needs 4: ([\d,]+) × 4 = ([\d,]+)\.$/, (m) => `كل حرف يحمل بتّين، لذا يحتاج كل بايت إلى 4: ${m[1]} × 4 = ${m[2]}.`],
    [/^With Arabic text each character holds 1 bit, so each byte needs 8: ([\d,]+) × 8 = ([\d,]+)\.$/, (m) => `مع النص العربي يحمل كل حرف بتًا واحدًا، لذا يحتاج كل بايت إلى 8: ${m[1]} × 8 = ${m[2]}.`],
    [/^Your ([\d,]+) bytes become$/, (m) => `تصبح بايتاتك الـ ${m[1]}`],
    [/^… ([\d,]+) more invisible characters …$/, (m) => `… ${m[1]} حرفًا غير مرئي آخر …`],
    [/^([\d,]+) characters longer$/, (m) => `أطول بـ ${m[1]} حرفًا`],
    [/^Found (\d+) invisible characters\. Hidden message:$/, (m) => `عُثر على ${m[1]} حرفًا غير مرئي. الرسالة المخفية:`],
    [/^(.+) \((\d+) invisible characters found\)$/, (m) => `${T(m[1])} (عُثر على ${m[2]} حرفًا غير مرئي)`],

    // ---- part 4 lock demo log
    [/^Password "(.*)"$/, (m) => `كلمة المرور "${m[1]}"`],
    [/^One hidden character changed, right password "(.*)"$/, (m) => `تغيّر حرف مخفي واحد، وكلمة المرور الصحيحة "${m[1]}"`],
    [/^→ refused: (.*)$/, (m) => `← رُفض: ${T(m[1])}`],

    // ---- part 8 format picker
    [/^Use: (.+)\.$/, (m) => `استخدم: ${T(m[1])}.`],

    // ---- part 9 quiz score
    [/^(\d+) of (\d+) answered$/, (m) => `أُجيب عن ${m[1]} من ${m[2]}`],
    [/^(\d+) of (\d+) answered · (\d+) correct$/, (m) => `أُجيب عن ${m[1]} من ${m[2]} · ${m[3]} صحيحة`],
    [/^Done: (\d+) of (\d+) correct\.$/, (m) => `انتهيت: ${m[1]} من ${m[2]} صحيحة.`],

    // ---- part 7 labs
    [/^of random data \(looks like an encrypted message\) in a (\d+)×(\d+) picture\. Plain LSB packs it into the first$/,
      (m) => `من بيانات عشوائية (تشبه رسالة مشفّرة) في صورة بحجم ${m[1]}×${m[2]}. تضعها طريقة LSB العادية في أول`],
    [/^([\d,]+) colour values changed \(([\d.]+)%\)$/, (m) => `تغيّرت ${m[1]} قيمة لونية (${m[2]}%)`],
    [/^(Plain LSB|Our app): changed pixels in magenta$/, (m) => `${m[1] === 'Our app' ? 'تطبيقنا' : 'LSB العادي'}: البكسلات المتغيّرة بالأرجواني`],
    [/^(-?\d+)% fewer$/, (m) => `أقل بنسبة ${m[1]}%`],
    [/^colour values than plain LSB for the same message, and the attack gave only a (weak|clear) signal \(plain LSB: (\d+) alarm points, ours: (\d+)\)\.$/,
      (m) => `مما غيّرته طريقة LSB العادية للرسالة نفسها، ولم يعطِ الهجوم إلا إشارة ${m[1] === 'weak' ? 'ضعيفة' : 'واضحة'} (LSB العادي: ${m[2]} نقاط إنذار، تطبيقنا: ${m[3]}).`],
    [/^(\d+) of (\d+)$/, (m) => `${m[1]} من ${m[2]}`],

    // ---- history rows
    [/^(\d+) chars$/, (m) => `${m[1]} حرفًا`],
    [/^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{1,2}), (\d{4})$/, (m) => `${m[2]} ${MONTHS[m[1]]} ${m[3]}`],
    [/^(\d{1,2}):(\d{2})\s?(AM|PM)$/, (m) => `${m[1]}:${m[2]} ${m[3] === 'AM' ? 'ص' : 'م'}`],
    [new RegExp(`^${DPIECE}(?: · ${DPIECE})*$`), (m) => m[0].split(' · ').map(DETAIL).join(' · ')],
  ]);


  // "Clear history" asks with confirm(), a browser dialog the page walk cannot reach: translate its text here.
  const nativeConfirm = window.confirm;
  window.confirm = (msg) => nativeConfirm.call(window, msg == null ? msg : window.i18n.t(String(msg)));
})();
