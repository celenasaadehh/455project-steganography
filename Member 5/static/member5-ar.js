/* Member 5: Arabic for the Testing tab. Loaded right after Member 3's static/i18n.js; see i18n.add() there.
   words:    exact text of one text node, button, label, placeholder, title or alt -> Arabic
   blocks:   the whole text of an element that has <b>, <a>, ... inside (spaces do not matter) -> Arabic HTML
             for its inside; keep every tag and attribute (data-m4-go, href, class) exactly as in English
   patterns: [regex, (m) => Arabic] for text that contains numbers or names */
(function () {
  'use strict';
  if (!window.i18n) return;

  /* ---------- names of the test files (the server's FILE_SHORT, FILE_TITLES, FILE_SUMMARY) ---------- */
  const SHORT = {
    'Pictures': 'الصور', 'Text': 'النص', 'English & Arabic': 'الإنجليزية والعربية', 'Website': 'الموقع',
    'Extras': 'الإضافات', 'Detectors': 'الكواشف', 'Detection experiment': 'تجربة الكشف', 'Hardening': 'التقوية',
    'Machine learning': 'تعلّم الآلة', 'Many pictures': 'صور كثيرة', 'JPEG attack': 'هجوم JPEG', 'Fusion': 'الدمج',
    'Birthday attack': 'هجوم عيد الميلاد', 'This tab': 'هذا التبويب',
  };
  const FILES = {
    'Picture hiding (Member 1)': 'الإخفاء في الصور (العضو 1)',
    "Text hiding, through the website's names (Member 2)": 'الإخفاء في النص، عبر أسماء الموقع (العضو 2)',
    'Text hiding, English and Arabic (Member 2)': 'الإخفاء في النص، بالإنجليزية والعربية (العضو 2)',
    'Everything together, through the real website (Members 1 to 4)': 'كل شيء معًا، عبر الموقع الحقيقي (الأعضاء 1 إلى 4)',
    'Website extras: split, spread, QR, old-label stripping (Member 3)': 'إضافات الموقع: التقسيم، والتوزيع، وQR، وإزالة الوسوم القديمة (العضو 3)',
    'Can it be detected? The detectors on one picture or text': 'هل يمكن كشفها؟ الكواشف على صورة واحدة أو نص واحد',
    'Detection experiment: the detectors on many photos': 'تجربة الكشف: الكواشف على صور كثيرة',
    'Hardening: ±1 changes instead of flips': 'التقوية: تغييرات ±1 بدل قلب البت',
    'Machine-learning steganalysis (SPAM features and an FLD ensemble)': 'تحليل الإخفاء بتعلّم الآلة (سمات SPAM ومجموعة FLD)',
    'Many pictures from one sender, and the message size': 'صور كثيرة من مُرسِل واحد، وحجم الرسالة',
    "Attacking the team's JPEG mode (calibration)": 'مهاجمة وضع JPEG لدى الفريق (المعايرة)',
    'All classic detectors combined by a learned classifier (fusion)': 'كل الكواشف الكلاسيكية مجتمعة في مصنِّف متعلِّم (الدمج)',
    'Birthday attack: the maths and the collision search': 'هجوم عيد الميلاد: الرياضيات والبحث عن تصادم',
    'This Testing tab': 'تبويب الاختبار هذا',
    // the summaries
    'Every message comes back exactly, passwords work, the picture barely changes, and damage never gives a wrong message.':
      'كل رسالة تعود كما هي تمامًا، وكلمات المرور تعمل، والصورة بالكاد تتغيّر، والتلف لا يعطي رسالة خاطئة أبدًا.',
    'Messages hidden in sentences come back exactly, the visible text never changes, and any damage is caught.':
      'الرسائل المخفية في الجمل تعود كما هي تمامًا، والنص الظاهر لا يتغيّر أبدًا، وأي تلف يُكتشف.',
    "The same text hiding in English and Arabic sentences, through the text module's own functions.":
      'الإخفاء نفسه في جمل إنجليزية وعربية، عبر دوال وحدة النص نفسها.',
    'The real website: hide, download, reveal, passwords and wrong-password limits, split and spread pictures, QR, History and Learn.':
      'الموقع الحقيقي: الإخفاء والتنزيل والكشف، وكلمات المرور وحدود المحاولات الخاطئة، والصور المقسَّمة والموزَّعة، وQR، والسجل، وتعلّم.',
    'The extras on their own: split halves are random noise alone, spread pieces join in any order, old self-destruct labels are stripped.':
      'الإضافات وحدها: كل نصف من التقسيم وحده ضجيج عشوائي، والأجزاء الموزَّعة تجتمع بأي ترتيب، ووسوم التدمير الذاتي القديمة تُزال.',
    'The checks behind "Can it be detected?" find hidden data and leave clean pictures and texts alone.':
      'الفحوص التي وراء «هل يمكن كشفها؟» تجد البيانات المخفية ولا تمسّ الصور والنصوص النظيفة.',
    'The detectors of the detection experiment give the right answers on photos with a known answer.':
      'كواشف تجربة الكشف تعطي الإجابات الصحيحة على صور معروفة الإجابة.',
    "With ±1 changes the team's pictures still read back with the unchanged reader, and RS, SPA and WS lose them.":
      'مع تغييرات ±1 تظل صور الفريق مقروءة بالقارئ نفسه دون تعديل، وتفقدها RS وSPA وWS.',
    "The machine-learning detector's features and classifier are correct, and it learns to catch hidden data.":
      'سمات كاشف تعلّم الآلة ومصنِّفه صحيحة، وهو يتعلّم التقاط البيانات المخفية.',
    'Averaging a detector over many pictures and estimating the message size work on known answers.':
      'حساب متوسط الكاشف على صور كثيرة وتقدير حجم الرسالة يعملان على إجابات معروفة.',
    "The calibration attack on the team's JPEG mode measures what it should, without unfair covers.":
      'هجوم المعايرة على وضع JPEG لدى الفريق يقيس ما يجب قياسه، دون صور غطاء غير منصفة.',
    'The learned combination of the 7 classic detectors learns the right weights and never mixes photos between learning and testing.':
      'المزيج المتعلَّم من الكواشف الكلاسيكية السبعة يتعلّم الأوزان الصحيحة ولا يخلط أبدًا صور التعلّم بصور الاختبار.',
    'The birthday-attack formulas and the collision search are correct.': 'صيغ هجوم عيد الميلاد والبحث عن التصادم صحيحة.',
    'This tab itself: live runs, the demos, the numbers and sign-in.': 'هذا التبويب نفسه: التشغيل المباشر، والعروض، والأرقام، وتسجيل الدخول.',
  };

  /* ---------- test names (made by human() in member5.js) and class headings ---------- */
  const TESTS = {
    // class headings
    'Theory': 'النظرية', 'Collision search': 'البحث عن تصادم', 'Detector': 'الكاشف', 'Picture check': 'فحص الصورة',
    'Attacker tool': 'أداة المهاجم', 'Text check': 'فحص النص', 'Panel route': 'مسارات اللوحة', 'Split secret': 'السر المقسَّم',
    'Spread': 'التوزيع', 'Legacy expiry label': 'وسم الانتهاء القديم', 'Qr code': 'رمز QR', 'Fisher discriminant': 'مميِّز فيشر',
    'Plus minus one': 'زائد أو ناقص واحد', 'Detection': 'الكشف', 'Round trip': 'ذهاب وإياب', 'Capacity': 'السعة',
    'Distortion': 'التشويه', 'Invalid input': 'مدخلات غير صالحة', 'Tampering': 'العبث', 'Jpeg': 'JPEG',
    'Algorithms together': 'الخوارزميتان معًا', 'Metric': 'المقياس', 'Hiding method': 'طريقة الإخفاء',
    'Greyscale cover': 'غطاء رمادي', 'Known cover': 'غطاء معروف', 'Text detection': 'كشف النص', 'list': 'القائمة',
    'live run': 'التشغيل المباشر', 'demos': 'العروض', 'results': 'النتائج', 'Invisibility': 'عدم الظهور', 'Limit': 'الحد',
    'Cover joiner': 'محارف الوصل في الغطاء', 'Fixed issues': 'مشكلات أُصلحت',
    // birthday attack
    'Classic birthday paradox': 'مفارقة عيد الميلاد الكلاسيكية',
    'Probability goes from zero to one': 'الاحتمال يرتفع من صفر إلى واحد',
    'Known values for 32 bits': 'قيم معروفة لـ 32 بت',
    'Work grows with the square root': 'الجهد ينمو مع الجذر التربيعي',
    'Result is a real collision': 'النتيجة تصادم حقيقي',
    'Truncated digest has the requested size': 'الملخّص المقتطَع بالحجم المطلوب',
    'Measured tries match the theory': 'المحاولات المقيسة تطابق النظرية',
    'Same seed gives the same result': 'البذرة نفسها تعطي النتيجة نفسها',
    // detect
    'Ws estimates the hidden share': 'WS يقدّر الحصة المخفية',
    'Ws ignores values at the ends of the range': 'WS يتجاهل القيم عند طرفي المجال',
    'Ale sees the smoothing of plus minus one': 'ALE يرى التنعيم الناتج عن ±1',
    'Own chi square formula matches scipy': 'صيغة chi-square الخاصة بنا تطابق scipy',
    'Chi square probability on known histograms': 'احتمال chi-square على مدرّجات تكرارية معروفة',
    'Visual attack is a picture of the last bits': 'الهجوم البصري صورة للبتات الأخيرة',
    'Experiment and panel use the same detectors': 'التجربة واللوحة تستخدمان الكواشف نفسها',
    'Our own header is found with or without a password': 'ترويستنا تُكتشف بكلمة مرور أو بدونها',
    'Split halves and spread pieces are named': 'أنصاف التقسيم والأجزاء الموزَّعة تُسمّى',
    'Black and white files are checked': 'الملفات بالأبيض والأسود تُفحص',
    'A locked jpeg gives its real length': 'ملف JPEG المقفل يعطي طوله الحقيقي',
    'Too large and 16 bit pictures are refused clearly': 'الصور الكبيرة جدًا وصور 16 بت تُرفض بوضوح',
    'A clean photo is not flagged': 'الصورة النظيفة لا تُعلَّم',
    'Plain lsb is caught by the statistical detectors': 'LSB البسيط تلتقطه الكواشف الإحصائية',
    'A gallery picture is compared with its public original': 'صورة المعرض تُقارن بأصلها العلني',
    'Grey picture with colour noise is found': 'الصورة الرمادية ذات الضجيج اللوني تُكتشف',
    'Jpeg files get a warning': 'ملفات JPEG تحصل على تحذير',
    'Files that cannot be checked': 'ملفات لا يمكن فحصها',
    'Size estimate matches a spread plain lsb message': 'تقدير الحجم يطابق رسالة LSB بسيطة موزَّعة',
    'Comparison with the original': 'المقارنة مع الأصل',
    'A phone photo original is turned upright first': 'أصل صورة الهاتف يُعدَّل اتجاهه أولًا',
    'Grey values are counted once': 'القيم الرمادية تُحسب مرة واحدة',
    'Change map marks exactly the changed pixels': 'خريطة التغييرات تعلّم البكسلات المتغيّرة بالضبط',
    'Gallery change comes with a map': 'تغيير صورة المعرض يأتي مع خريطة',
    'Wipe destroys a locked message invisibly': 'المسح يدمّر رسالة مقفلة دون أن يُرى',
    'Wipe keeps grey and transparency': 'المسح يحافظ على الرمادي والشفافية',
    'A wiped picture reads as full of hidden data': 'الصورة الممسوحة تبدو مليئة ببيانات مخفية',
    'A grey picture stored as colour stays grey after the wipe': 'الصورة الرمادية المحفوظة ملوّنة تبقى رمادية بعد المسح',
    'Tiny pictures are not judged by statistics': 'الصور الصغيرة جدًا لا يُحكم عليها بالإحصاء',
    'Wipe keeps palette transparency': 'المسح يحافظ على شفافية لوحة الألوان',
    'The jpeg mode survives the wipe': 'وضع JPEG ينجو من المسح',
    'A damaged message still shows its header': 'الرسالة التالفة تظل تُظهر ترويستها',
    'Flipping every last bit does not wipe matrix embedding': 'قلب كل بت أخير لا يمسح التضمين المصفوفي',
    'Normal writing is kept and hidden channels are removed': 'الكتابة العادية تبقى والقنوات المخفية تُزال',
    'Wipe text removes the message and keeps the words': 'مسح النص يزيل الرسالة ويُبقي الكلمات',
    'Our own text format is found': 'صيغة النص الخاصة بنا تُكتشف',
    'Clean texts are not flagged': 'النصوص النظيفة لا تُعلَّم',
    'Other text tricks are found': 'حيل النص الأخرى تُكتشف',
    'One sign below each threshold is only weak': 'إشارة واحدة تحت كل عتبة ضعيفة فقط',
    'Empty text is refused': 'النص الفارغ يُرفض',
    'Routes check a picture and a text': 'المسارات تفحص صورة ونصًا',
    'Wipe and original routes': 'مسارا المسح والأصل',
    'Routes refuse bad input and visitors': 'المسارات ترفض المدخلات السيئة والزوار',
    // extras
    'The two halves rebuild the message in either order': 'النصفان يعيدان بناء الرسالة بأي ترتيب',
    'Halves are labelled with one id and their part number': 'النصفان يحملان معرّفًا واحدًا ورقم الجزء',
    'Each half alone gives no information': 'كل نصف وحده لا يعطي أي معلومة',
    'Wrong combinations are refused with a clear reason': 'التركيبات الخاطئة تُرفض بسبب واضح',
    'A normal message is not mistaken for a half': 'الرسالة العادية لا يُظن أنها نصف',
    'Chain pieces and combine rebuild the message in any order': 'تسلسل الأجزاء ودمجها يعيدان بناء الرسالة بأي ترتيب',
    'Every piece is numbered and fits its picture': 'كل جزء مرقَّم ويتّسع في صورته',
    'Only the pictures that are needed are used': 'تُستخدم الصور اللازمة فقط',
    'Pictures too small to help are skipped': 'الصور الأصغر من أن تساعد تُتخطّى',
    'Not enough room gives none': 'عدم كفاية المساحة لا يعطي شيئًا',
    'Missing pieces are named': 'الأجزاء الناقصة تُسمّى',
    'Pieces of two different messages are refused': 'أجزاء رسالتين مختلفتين تُرفض',
    'The option itself is gone': 'الخيار نفسه أُزيل',
    'The label is stripped from old text and old pictures': 'الوسم يُزال من النصوص والصور القديمة',
    'Messages without a proper label pass through unchanged': 'الرسائل بلا وسم صحيح تمرّ دون تغيير',
    'Split halves of an old message still combine and strip': 'أنصاف رسالة قديمة تظل تجتمع ويُزال وسمها',
    'A stego text becomes a png qr code': 'النص المخفي فيه يصبح رمز QR بصيغة PNG',
    'Text too long for a qr code gives a clear error': 'النص الأطول من رمز QR يعطي خطأً واضحًا',
    // fusion
    'It learns the direction that separates two classes': 'يتعلّم الاتجاه الذي يفصل بين فئتين',
    'Photos never end up on both sides': 'الصور لا تقع أبدًا في الجانبين معًا',
    'Evaluation rewards a signal and ignores noise': 'التقييم يكافئ الإشارة ويتجاهل الضجيج',
    'Seven finite scores for every picture': 'سبع درجات محدودة لكل صورة',
    // hardening
    'Message is capped at what the team can hide': 'الرسالة محدودة بما يستطيع الفريق إخفاءه',
    'Member 1s code is put back': 'شيفرة العضو 1 تُعاد كما كانت',
    'Flips change only the last bit': 'القلب يغيّر البت الأخير فقط',
    'Same values change by one with the same last bit': 'القيم نفسها تتغيّر بواحد مع البت الأخير نفسه',
    'The unchanged reader gets the message back': 'القارئ دون تعديل يستعيد الرسالة',
    'Simple plus minus one breaks the readers tile choice': '±1 البسيط يُفسد اختيار القارئ للمربعات',
    'Safe plus minus one is never refused': '±1 الآمن لا يُرفض أبدًا',
    'Classic detectors lose the plus minus one version': 'الكواشف الكلاسيكية تفقد نسخة ±1',
    'Hcf com sees heavy plus minus one noise': 'HCF-COM يرى ضجيج ±1 الكثيف',
    'Hcf com on a black and white picture uses one channel': 'HCF-COM على صورة بالأبيض والأسود يستخدم قناة واحدة',
    // image algorithm
    'Text message': 'رسالة نصية',
    'Unicode message': 'رسالة Unicode',
    'Binary message with every byte value': 'رسالة ثنائية بكل قيم البايت',
    'Empty message': 'رسالة فارغة',
    'One byte messages': 'رسائل من بايت واحد',
    'Bmp output': 'إخراج BMP',
    'Output format name is not case sensitive': 'اسم صيغة الإخراج لا يتأثر بحالة الأحرف',
    'Different kinds of cover image': 'أنواع مختلفة من صورة الغطاء',
    'Greyscale cover stays greyscale': 'الغطاء الرمادي يبقى رماديًا',
    'Gallery pictures of the website': 'صور معرض الموقع',
    'Random messages of random length': 'رسائل عشوائية بأطوال عشوائية',
    'Embedding again replaces the previous message': 'التضمين مرة أخرى يستبدل الرسالة السابقة',
    'Correct password opens the message': 'كلمة المرور الصحيحة تفتح الرسالة',
    'Wrong password is refused': 'كلمة المرور الخاطئة تُرفض',
    'Missing password is refused': 'غياب كلمة المرور يُرفض',
    'Password is ignored for an unlocked message': 'كلمة المرور تُتجاهل لرسالة غير مقفلة',
    'Unicode password': 'كلمة مرور Unicode',
    'Invalid passwords are rejected when hiding': 'كلمات المرور غير الصالحة تُرفض عند الإخفاء',
    'Longest allowed password': 'أطول كلمة مرور مسموح بها',
    'Same message and password never give the same file': 'الرسالة وكلمة المرور نفسهما لا تعطيان الملف نفسه أبدًا',
    'Reported capacity is exact': 'السعة المعلنة دقيقة',
    'Password costs twelve bytes of capacity': 'كلمة المرور تكلّف اثني عشر بايتًا من السعة',
    'Capacity grows with the image': 'السعة تكبر مع الصورة',
    'Capacity report describes the image': 'تقرير السعة يصف الصورة',
    'Embed reports the same capacity': 'التضمين يعلن السعة نفسها',
    'Images too small for any message': 'صور أصغر من أي رسالة',
    'Small images hold exactly what they report': 'الصور الصغيرة تتّسع بالضبط لما تعلنه',
    'Message over the two megabyte limit': 'رسالة تتجاوز حد الميغابايتين',
    'Pixels change by at most one level': 'البكسلات تتغيّر بمستوى واحد على الأكثر',
    'Size and colour mode are kept': 'الحجم ونمط الألوان يبقيان',
    'Number of changed values stays under the design bound': 'عدد القيم المتغيّرة يبقى تحت الحد المصمَّم',
    'Quality stays high even when the image is full': 'الجودة تبقى عالية حتى عندما تمتلئ الصورة',
    'Longer messages distort more': 'الرسائل الأطول تشوّه أكثر',
    'Measure agrees with a direct calculation': 'القياس يتفق مع الحساب المباشر',
    'Measure of identical images': 'قياس صور متطابقة',
    'Measure refuses images of different size': 'القياس يرفض صورًا بأحجام مختلفة',
    'Transparency is preserved': 'الشفافية محفوظة',
    'Transparent cover needs png output': 'الغطاء الشفاف يحتاج إخراج PNG',
    'Files that are not supported images': 'ملفات ليست صورًا مدعومة',
    'Cover must be bytes': 'الغطاء يجب أن يكون بايتات',
    'Message must be text or bytes': 'الرسالة يجب أن تكون نصًا أو بايتات',
    'Unknown output formats': 'صيغ إخراج غير معروفة',
    'Every error is a stego error': 'كل خطأ هو خطأ إخفاء',
    'Jpeg needs no native helper': 'JPEG لا يحتاج مساعدًا أصليًا',
    'Clean image has no message': 'الصورة النظيفة لا تحمل رسالة',
    'Lossless copies keep the message': 'النسخ دون فقد تحافظ على الرسالة',
    'Edited images are rejected': 'الصور المعدّلة تُرفض',
    'Lossy jpeg copy is rejected': 'نسخة JPEG ذات الفقد تُرفض',
    'Undoing any single embedding change is detected': 'التراجع عن أي تغيير تضمين واحد يُكتشف',
    'Random bit flips never produce a wrong message': 'قلب بتات عشوائية لا ينتج رسالة خاطئة أبدًا',
    'Damaged locked message is rejected': 'الرسالة المقفلة التالفة تُرفض',
    'Round trip with password': 'ذهاب وإياب مع كلمة مرور',
    'Png cover can produce a jpeg': 'غطاء PNG يمكن أن ينتج JPEG',
    'Message survives saving the jpeg again': 'الرسالة تنجو من حفظ JPEG مرة أخرى',
    'Jpeg holds less than png': 'JPEG يتّسع لأقل من PNG',
    'Clean jpeg has no message': 'ملف JPEG النظيف لا يحمل رسالة',
    // integration
    'Stego text can be hidden inside an image': 'النص المخفي فيه يمكن إخفاؤه داخل صورة',
    'Same secret survives both carriers': 'السر نفسه ينجو في الحاملين',
    'A message from one carrier is not accepted by the other': 'رسالة من حامل لا يقبلها الحامل الآخر',
    'Both modules report errors the same way': 'الوحدتان تبلّغان عن الأخطاء بالطريقة نفسها',
    'Text hidden by alice is revealed by bob': 'نص أخفته أليس يكشفه بوب',
    'Locked text needs the password': 'النص المقفل يحتاج كلمة المرور',
    'Lock switched off needs no password': 'القفل المطفأ لا يحتاج كلمة مرور',
    'Missing password on a locked message is not a wrong guess': 'غياب كلمة المرور لرسالة مقفلة ليس تخمينًا خاطئًا',
    'Picture from the gallery downloads and reveals': 'صورة من المعرض تُنزَّل وتُكشف',
    'Uploaded picture with password': 'صورة مرفوعة مع كلمة مرور',
    'Capacity shown by the website matches the algorithm': 'السعة التي يعرضها الموقع تطابق الخوارزمية',
    'Message too long for the picture': 'رسالة أطول من أن تتّسع لها الصورة',
    'File that is not a picture': 'ملف ليس صورة',
    'Missing parts of the form': 'أجزاء ناقصة من النموذج',
    'Ordinary picture has no message': 'الصورة العادية لا تحمل رسالة',
    'Wrong passwords are limited': 'كلمات المرور الخاطئة محدودة',
    'Unexpected server error is a clear message': 'خطأ الخادم غير المتوقع رسالة واضحة',
    'Visitors who are not signed in are refused': 'الزوار غير المسجّلين يُرفضون',
    'Nothing hidden is stored by the website': 'الموقع لا يحفظ أي شيء مخفي',
    'Self destruct is gone and old labelled pictures still read': 'التدمير الذاتي أُزيل والصور القديمة الموسومة تظل تُقرأ',
    'Split gives two different pictures that reveal in either order': 'التقسيم يعطي صورتين مختلفتين تُكشفان بأي ترتيب',
    'Message spread over three pictures reveals in every order': 'رسالة موزَّعة على ثلاث صور تُكشف بكل ترتيب',
    'Short message with extra pictures is one normal picture': 'رسالة قصيرة مع صور إضافية هي صورة عادية واحدة',
    'Message too long even for all the pictures': 'رسالة أطول حتى من كل الصور',
    'An ordinary picture among the added ones is named': 'صورة عادية بين الصور المضافة تُسمّى',
    'Two separate messages given together are refused': 'رسالتان منفصلتان معًا تُرفضان',
    'Qr code of a stego text': 'رمز QR لنص مخفي فيه',
    'History records hide and reveal without the secret': 'السجل يحفظ الإخفاء والكشف دون السر',
    'History is private to each user': 'السجل خاص بكل مستخدم',
    'Learn walkthrough uses the real algorithms': 'جولة تعلّم تستخدم الخوارزميات الحقيقية',
    // steganalysis
    'Auc': 'AUC',
    'Caught at 5 percent': 'الالتقاط عند 5 بالمئة',
    'Spa and rs read close to zero on clean photos': 'SPA وRS تقرآن قرب الصفر على الصور النظيفة',
    'Spa and rs estimate the hidden share': 'SPA وRS تقدّران الحصة المخفية',
    'Chi square flags a fully used picture': 'chi-square يعلّم صورة مستخدمة بالكامل',
    'Chi square scan finds sequential lsb but not scattered changes': 'مسح chi-square يجد LSB المتتابع لا التغييرات المتناثرة',
    'All methods hide the same message size': 'كل الطرق تخفي حجم الرسالة نفسه',
    'Team method changes fewer values than lsb': 'طريقة الفريق تغيّر قيمًا أقل من LSB',
    'Black and white upload stays black and white': 'الصورة المرفوعة بالأبيض والأسود تبقى كذلك',
    'Comparing with the public gallery picture finds every message': 'المقارنة مع صورة المعرض العلنية تجد كل رسالة',
    'Scanner flags every stego text and no clean text': 'الماسح يعلّم كل نص مخفي فيه ولا يعلّم أي نص نظيف',
    // testing tab
    'Tab lists every test that unittest runs': 'التبويب يسرد كل اختبار يشغّله unittest',
    'Source shows the real code of a test': 'المصدر يعرض الشيفرة الحقيقية للاختبار',
    'Source refuses anything that is not a test': 'المصدر يرفض كل ما ليس اختبارًا',
    'A failing set up marks every test it holds': 'فشل الإعداد يعلّم كل اختبار يحتويه',
    'A file that cannot be loaded is named after the file': 'الملف الذي لا يمكن تحميله يُسمّى باسم الملف',
    'Live run reports every test of a file': 'التشغيل المباشر يبلّغ عن كل اختبار في الملف',
    'Run refuses an unknown file': 'التشغيل يرفض ملفًا غير معروف',
    'Unknown run is reported clearly': 'التشغيل غير المعروف يُبلَّغ عنه بوضوح',
    'Damage demo never returns a wrong message': 'عرض التلف لا يُرجع رسالة خاطئة أبدًا',
    'Damage demo refuses an empty or long message': 'عرض التلف يرفض رسالة فارغة أو طويلة',
    'Birthday demo swaps without a password and fails with one': 'عرض عيد الميلاد يبدّل دون كلمة مرور ويفشل معها',
    'Headline numbers come from the result tables': 'الأرقام الرئيسية تأتي من جداول النتائج',
    'Chart route serves only the listed charts': 'مسار الرسوم يقدّم الرسوم المدرجة فقط',
    'Everything needs sign in except the tab files': 'كل شيء يحتاج تسجيل الدخول ما عدا ملفات التبويب',
    // text algorithm
    'Simple message': 'رسالة بسيطة',
    'Unicode messages': 'رسائل Unicode',
    'Unicode cover texts': 'نصوص غطاء Unicode',
    'Cover with several lines': 'غطاء من عدة أسطر',
    'Random messages': 'رسائل عشوائية',
    'Hiding again is refused': 'الإخفاء مرة أخرى يُرفض',
    'Visible text is unchanged': 'النص الظاهر لا يتغيّر',
    'Only invisible characters are added': 'تُضاف أحرف غير مرئية فقط',
    'Hidden characters are spread after spaces': 'الأحرف المخفية موزَّعة بعد المسافات',
    'One word cover': 'غطاء من كلمة واحدة',
    'Size of the hidden part': 'حجم الجزء المخفي',
    'Without password the result is always the same': 'دون كلمة مرور تكون النتيجة نفسها دائمًا',
    'With password the result is never the same': 'مع كلمة مرور لا تتكرر النتيجة أبدًا',
    'Capacity is the message limit': 'السعة هي حد الرسالة',
    'Longest message': 'أطول رسالة',
    'Limit counts bytes not characters': 'الحد يعدّ البايتات لا الأحرف',
    'Capacity does not depend on the cover': 'السعة لا تعتمد على الغطاء',
    'Long cover': 'غطاء طويل',
    'Missing cover or message': 'غطاء أو رسالة ناقصة',
    'Empty password is refused like the image module': 'كلمة المرور الفارغة تُرفض كما في وحدة الصور',
    'Password error is a text stego error': 'خطأ كلمة المرور هو خطأ إخفاء نصي',
    'Text without a hidden message': 'نص بلا رسالة مخفية',
    'Every single character substitution is detected': 'كل استبدال لحرف واحد يُكتشف',
    'Every single character deletion is detected': 'كل حذف لحرف واحد يُكتشف',
    'Deleting a whole hidden byte is detected': 'حذف بايت مخفي كامل يُكتشف',
    'Cut off text is rejected': 'النص المقطوع يُرفض',
    'Two stego texts pasted together are rejected': 'نصّان مخفي فيهما ملصوقان معًا يُرفضان',
    'Edits to the visible text keep the message': 'تعديل النص الظاهر يحافظ على الرسالة',
    'Channels that drop invisible characters destroy the message': 'القنوات التي تحذف الأحرف غير المرئية تدمّر الرسالة',
    'Emoji made of joined characters survives in the cover': 'الإيموجي المكوّن من أحرف موصولة ينجو في الغطاء',
    'Persian cover keeps its zero width non joiner': 'الغطاء الفارسي يحافظ على فاصل عدم الوصل الصفري العرض',
    'Reply containing a joined emoji keeps the message readable': 'رد يحتوي إيموجي موصولًا يُبقي الرسالة مقروءة',
    'Message of the wrong type raises a text stego error': 'رسالة من نوع خاطئ تثير خطأ إخفاء نصي',
    'Cover with an invisible character next to the hiding spot': 'غطاء فيه حرف غير مرئي بجانب موضع الإخفاء',
    // text steganography folder
    'Decoding does not need the original paragraph': 'فك الترميز لا يحتاج الفقرة الأصلية',
    'Same input always gives the same text': 'المدخل نفسه يعطي النص نفسه دائمًا',
    'Only invisible format characters are used': 'تُستخدم أحرف تنسيق غير مرئية فقط',
    'Hidden characters are spread across spaces': 'الأحرف المخفية موزَّعة على المسافات',
    'Emoji made of joined characters is kept': 'الإيموجي المكوّن من أحرف موصولة يبقى',
    'Capacity does not depend on the carrier length': 'السعة لا تعتمد على طول الحامل',
    'Capacity counts bytes not characters': 'السعة تعدّ البايتات لا الأحرف',
    'Short sentences hold a message': 'الجمل القصيرة تتّسع لرسالة',
    'Arabic carrier uses one bit per character': 'الحامل العربي يستخدم بتًا واحدًا لكل حرف',
    'Missing carrier or secret': 'حامل أو سر ناقص',
    'Carrier that already contains a hidden message is refused': 'الحامل الذي يحتوي رسالة مخفية مسبقًا يُرفض',
    'Single invisible characters in the carrier are kept': 'الأحرف غير المرئية المفردة في الحامل تبقى',
    'Persian text works': 'النص الفارسي يعمل',
    'Decoding text without a message': 'فك ترميز نص بلا رسالة',
    'Cut inside the hidden block is rejected': 'القطع داخل الكتلة المخفية يُرفض',
    'Cut after the hidden block keeps the message': 'القطع بعد الكتلة المخفية يحافظ على الرسالة',
  };

  /* ---------- charts (the server's CHARTS: caption and short name) ---------- */
  const CHARTS = {
    "Picture quality (PSNR) as the message grows: the team's method beats plain LSB": 'جودة الصورة (PSNR) مع كِبَر الرسالة: طريقة الفريق تتفوّق على LSB البسيط',
    'How much a picture can hold': 'كم تتّسع الصورة',
    'Can the classic detectors find the message? (51 real photos)': 'هل تجد الكواشف الكلاسيكية الرسالة؟ (51 صورة حقيقية)',
    'The chi-square scan sees exactly where plain LSB stops': 'مسح chi-square يرى بالضبط أين يتوقف LSB البسيط',
    "Hardening: ±1 changes instead of flips hide the team's pictures from RS, SPA and WS": 'التقوية: تغييرات ±1 بدل القلب تُخفي صور الفريق عن RS وSPA وWS',
    'Machine-learning steganalysis against the classic WS detector': 'تحليل الإخفاء بتعلّم الآلة مقابل كاشف WS الكلاسيكي',
    'Many pictures from one sender: detection grows with the number of pictures': 'صور كثيرة من مُرسِل واحد: الكشف يزداد مع عدد الصور',
    'How big is the message? What RS, SPA and WS estimate against the true size': 'ما حجم الرسالة؟ تقديرات RS وSPA وWS مقابل الحجم الحقيقي',
    "Attacking the team's JPEG mode with calibration": 'مهاجمة وضع JPEG لدى الفريق بالمعايرة',
    'All 7 classic detectors combined by a learned classifier, against the best single one': 'الكواشف الكلاسيكية السبعة مجتمعة في مصنِّف متعلِّم، مقابل أفضلها منفردًا',
    'Invisible characters added to a sentence': 'الأحرف غير المرئية المضافة إلى جملة',
    'Birthday attack: tries needed against check-value size': 'هجوم عيد الميلاد: المحاولات اللازمة مقابل حجم قيمة التحقق',
    'Chance of a CRC-32 collision against the number of messages': 'احتمال تصادم CRC-32 مقابل عدد الرسائل',
    'Picture quality': 'جودة الصورة', 'Capacity': 'السعة', 'Chi-square scan': 'مسح chi-square', 'Message size': 'حجم الرسالة',
    'Text size': 'حجم النص', 'CRC-32 collisions': 'تصادمات CRC-32',
  };

  /* ---------- the page, the buttons and what member5.js writes ---------- */
  const PAGE = {
    'Testing': 'الاختبار',
    'Does it work, how well, and can it be detected?': 'هل يعمل، وما مدى جودته، وهل يمكن كشفه؟',
    "Member 5's part: automated tests on the team's real code, live demos, an attack on our own app with the detectors from the research, and the measured results.":
      'جزء العضو 5: اختبارات آلية على شيفرة الفريق الحقيقية، وعروض مباشرة، وهجوم على تطبيقنا نفسه بالكواشف المأخوذة من الأبحاث، والنتائج المقيسة.',
    'What to show': 'ما الذي يُعرض', 'Does it work?': 'هل يعمل؟', 'Damage test': 'اختبار التلف', 'Birthday attack': 'هجوم عيد الميلاد',
    'Can it be detected?': 'هل يمكن كشفها؟', 'Results': 'النتائج', 'Which tests': 'أي الاختبارات', 'Which result': 'أي نتيجة',
    'Run the tests': 'شغّل الاختبارات', 'Running…': 'جارٍ التشغيل…',
    'Damage test: never a wrong message': 'اختبار التلف: لا رسالة خاطئة أبدًا',
    'Picture': 'صورة', 'Sentence': 'جملة', 'Password (optional)': 'كلمة المرور (اختيارية)', 'no password': 'بلا كلمة مرور',
    'Run the damage test': 'شغّل اختبار التلف',
    'Birthday attack on our own checksum': 'هجوم عيد الميلاد على مجموع التحقق الخاص بنا',
    'Without a password, a hidden message is protected only by a CRC-32 checksum (32 bits, no key). Two messages with the same CRC-32 turn up after tens of thousands of tries, not 4.3 billion. Watch the attack swap a hidden message without any error, then fail once a password is used.':
      'دون كلمة مرور، لا يحمي الرسالةَ المخفية إلا مجموعُ تحقق CRC-32 (32 بت، بلا مفتاح). تظهر رسالتان لهما CRC-32 نفسه بعد عشرات الآلاف من المحاولات، لا 4.3 مليار. شاهد الهجوم يبدّل رسالة مخفية دون أي خطأ، ثم يفشل حين تُستخدم كلمة مرور.',
    'Run the birthday attack': 'شغّل هجوم عيد الميلاد', 'Run the birthday attack again': 'شغّل هجوم عيد الميلاد مرة أخرى',
    'Searching for a collision…': 'جارٍ البحث عن تصادم…',
    'Attack it: can someone tell a message is hidden?': 'هاجِمها: هل يستطيع أحد أن يعرف أن هناك رسالة مخفية؟',
    'Give a picture (for example one you just made with Hide) or a text. The classic detectors from the research run on it, like an attacker without the password. Click a check for its explanation. Nothing is stored.':
      'أعطِ صورة (مثلًا صورة صنعتها للتو بصفحة إخفاء) أو نصًا. تعمل عليها الكواشف الكلاسيكية المأخوذة من الأبحاث، كمهاجم لا يعرف كلمة المرور. انقر على أي فحص لترى شرحه. لا يُحفظ أي شيء.',
    'Original (optional: an attacker who has it)': 'الأصل (اختياري: مهاجم يملكه)',
    'Check the picture': 'افحص الصورة', 'Check the text': 'افحص النص',
    'Wipe it, like a censor': 'امسحها، كما يفعل الرقيب',
    'A censor who cannot tell can still destroy every last-bit message, invisibly.': 'الرقيب الذي لا يستطيع التمييز يظل قادرًا على تدمير كل رسالة في البت الأخير، دون أن يُرى ذلك.',
    // tiles
    'automated tests': 'اختبارًا آليًا', "on the team's real code, the real website and the experiments": 'على شيفرة الفريق الحقيقية والموقع الحقيقي والتجارب',
    'fit in a 960 x 720 gallery picture': 'تتّسع لها صورة معرض بحجم 960 x 720',
    'PSNR of a completely full picture': 'PSNR لصورة ممتلئة تمامًا',
    'of photos caught by RS / SPA / WS (nearly full)': 'من الصور التقطتها RS / SPA / WS (شبه ممتلئة)',
    'Hide pictures given away by the public header, even with a password': 'صور إخفاء تفضحها الترويسة العلنية، حتى مع كلمة مرور',
    'best detection AUC with ±1 changes (nearly full)': 'أفضل AUC للكشف مع تغييرات ±1 (شبه ممتلئة)',
    "0.5 = guessing; Member 1's reader stays the same": '0.5 = تخمين؛ قارئ العضو 1 يبقى كما هو',
    'tries for a 32-bit collision (measured)': 'محاولة لتصادم 32 بت (مقيسة)',
    'Accepted': 'مقبولة', 'Rejected': 'مرفوضة', 'swapped message without a password': 'رسالة مُبدَّلة دون كلمة مرور',
    'rejected with a password': 'مرفوضة مع كلمة مرور',
    // test list
    'The test list could not be loaded.': 'تعذّر تحميل قائمة الاختبارات.',
    'waiting': 'بالانتظار', 'not run': 'لم يُشغَّل', 'passed': 'نجح', 'failed': 'فشل', 'crashed': 'تعطّل', 'skipped': 'تُخطّي',
    'known issue': 'مشكلة معروفة', 'known issue now fixed': 'مشكلة معروفة أُصلحت الآن', 'known issues': 'مشكلات معروفة',
    'fixed known issues': 'مشكلات معروفة أُصلحت',
    'Known issue (expected failure):': 'مشكلة معروفة (فشل متوقَّع):', 'Details:': 'التفاصيل:',
    "The test's code,": 'شيفرة الاختبار،', 'No details for this item.': 'لا تفاصيل لهذا العنصر.',
    'The tests could not be started.': 'تعذّر بدء الاختبارات.', 'The test run stopped unexpectedly.': 'توقّف تشغيل الاختبارات على نحو غير متوقَّع.',
    'The tests took too long and were stopped.': 'استغرقت الاختبارات وقتًا طويلًا فأُوقفت.',
    'No such test file.': 'لا يوجد ملف اختبار بهذا الاسم.', 'No such test.': 'لا يوجد اختبار بهذا الاسم.',
    'This run is no longer available. Start a new one.': 'هذا التشغيل لم يعد متاحًا. ابدأ تشغيلًا جديدًا.',
    'The red group shows which.': 'المجموعة الحمراء تبيّن أيّها.',
    // damage test and birthday attack
    'Same message ✓': 'الرسالة نفسها ✓', 'Rejected with an error ✓': 'رُفضت بخطأ ✓', 'WRONG message ✗': 'رسالة خاطئة ✗',
    'Accepted: the attack worked': 'قُبلت: الهجوم نجح', 'Not tested on this computer': 'لم يُختبر على هذا الحاسوب',
    'Rejected: the attack failed ✓': 'رُفضت: الهجوم فشل ✓', 'Failed ✗': 'فشل ✗', 'Passed ✓': 'نجح ✓',
    'Write a message first.': 'اكتب رسالة أولًا.', 'For the demo, keep the message under 500 bytes.': 'في هذا العرض، اجعل الرسالة أقل من 500 بايت.',
    'Hide the message in a sentence': 'أخفِ الرسالة في جملة', 'Hide the message in the Ocean picture': 'أخفِ الرسالة في صورة المحيط',
    'Copied exactly as it is': 'نُسخت كما هي تمامًا', 'Nothing changed.': 'لم يتغيّر شيء.',
    'A reply added at the end': 'رد أُضيف في النهاية', 'A visible word changed': 'كلمة ظاهرة تغيّرت',
    '"Thanks, see you then!" typed after it.': '"Thanks, see you then!" كُتبت بعدها.',
    '"lunch" replaced by "dinner".': 'استُبدلت "lunch" بـ"dinner".',
    'Spaces cleaned up': 'المسافات نُظّفت', 'Extra spaces collapsed, like many apps do.': 'دُمجت المسافات الزائدة، كما تفعل تطبيقات كثيرة.',
    'One invisible character deleted': 'حُذف حرف غير مرئي واحد', 'One hidden character of the message removed.': 'أُزيل حرف مخفي واحد من الرسالة.',
    'One invisible character swapped': 'بُدّل حرف غير مرئي واحد', 'One hidden character of the message replaced by another.': 'استُبدل حرف مخفي واحد من الرسالة بآخر.',
    'Cut in the middle of the hidden part': 'قُطع في منتصف الجزء المخفي', 'Only the first half of the hidden block copied.': 'نُسخ النصف الأول فقط من الكتلة المخفية.',
    'Sent through an app that removes invisible characters': 'أُرسل عبر تطبيق يزيل الأحرف غير المرئية', 'All invisible characters stripped.': 'أُزيلت كل الأحرف غير المرئية.',
    'Sent exactly as it is': 'أُرسلت كما هي تمامًا', 'The downloaded PNG file, untouched.': 'ملف PNG المنزَّل، دون أي تعديل.',
    'Saved again as PNG': 'حُفظت مرة أخرى بصيغة PNG', 'Opened and saved again (no quality lost).': 'فُتحت وحُفظت مرة أخرى (دون فقد في الجودة).',
    'One hidden change undone': 'تراجعٌ عن تغيير مخفي واحد', 'One of the changed colour values put back to its original value.': 'أُعيدت إحدى قيم الألوان المتغيّرة إلى قيمتها الأصلية.',
    'Every colour one level brighter': 'كل لون أفتح بمستوى واحد', 'All 2 million values + 1.': 'كل القيم البالغة 2 مليون + 1.',
    'One column cropped': 'قُصّ عمود واحد', 'The leftmost column of pixels cut off.': 'قُصّ عمود البكسلات الأيسر.',
    'Rotated 90 degrees': 'دُوّرت 90 درجة', 'Turned sideways, like on a phone.': 'أُديرت جانبيًا، كما على الهاتف.',
    'Resized to 50%': 'صُغّرت إلى 50%', 'Made smaller, like many chat apps do.': 'صُغّرت، كما تفعل تطبيقات دردشة كثيرة.',
    'Saved as JPEG (quality 95)': 'حُفظت بصيغة JPEG (الجودة 95)', 'Converted to a JPEG photo file.': 'حُوّلت إلى ملف صورة JPEG.',
    'The original message came back.': 'عادت الرسالة الأصلية.',
    'Never a wrong message': 'لا رسالة خاطئة أبدًا', 'A WRONG message came back': 'عادت رسالة خاطئة',
    'Every damaged copy gave either the original message or a clear error.': 'كل نسخة تالفة أعطت إما الرسالة الأصلية أو خطأً واضحًا.',
    'Two different messages of the same length': 'رسالتان مختلفتان بالطول نفسه',
    'Then try versions of the harmful message until one lands on a stored CRC-32.': 'ثم جرّب نسخًا من الرسالة الضارة حتى تقع إحداها على CRC-32 مخزَّن.',
    '(For two random messages out of one list, the 50% point is about 77,000.)': '(لرسالتين عشوائيتين من قائمة واحدة، تكون نقطة الـ50% عند نحو 77,000.)',
    'Either way, nothing like the 4.3 billion possible values.': 'في الحالتين، لا شيء يقارب القيم الممكنة البالغة 4.3 مليار.',
    'Text, no password: hide the harmless one, swap in the harmful one': 'نص دون كلمة مرور: أخفِ الرسالة البريئة، وبدّلها بالضارة',
    'The hidden bytes are replaced and the old CRC-32 is kept. The visible sentence does not change.': 'تُستبدل البايتات المخفية ويُبقى CRC-32 القديم. الجملة الظاهرة لا تتغيّر.',
    'Picture, no password: the same swap in the Ocean picture': 'صورة دون كلمة مرور: التبديل نفسه في صورة المحيط',
    'Without a password the hidden positions are public, so they can be rewritten.': 'دون كلمة مرور تكون المواضع المخفية علنية، فيمكن إعادة كتابتها.',
    'extract() returns the harmful message, with no error.': 'تُرجع extract() الرسالة الضارة، دون أي خطأ.',
    'With a password: change one encrypted character': 'مع كلمة مرور: غيّر حرفًا مشفّرًا واحدًا',
    'AES-256-GCM adds a seal that only the key can make.': 'يضيف AES-256-GCM ختمًا لا يصنعه إلا المفتاح.',
    'Without a password, a hidden message can be swapped with no error': 'دون كلمة مرور، يمكن تبديل الرسالة المخفية دون أي خطأ',
    'CRC-32 catches accidents, not attackers.': 'يلتقط CRC-32 الحوادث، لا المهاجمين.',
    'Always lock messages with a password.': 'اقفل رسائلك دائمًا بكلمة مرور.',
    // can it be detected?
    'Strong sign': 'إشارة قوية', 'Weak sign': 'إشارة ضعيفة', 'No sign': 'لا إشارة',
    'Found': 'وُجدت', 'Not found': 'لم تُوجد', 'Message gone': 'الرسالة زالت', 'Cannot tell': 'لا يمكن الجزم',
    'Not checked here': 'لم يُفحص هنا', 'No estimate': 'لا تقدير',
    'The last bit of every value': 'البت الأخير من كل قيمة', 'Map of the changed values, in red': 'خريطة القيم المتغيّرة، بالأحمر',
    'Chi-square probability along the picture': 'احتمال chi-square على امتداد الصورة', 'whole picture': 'الصورة كلها',
    'The wiped picture': 'الصورة الممسوحة', 'Download the wiped picture': 'نزّل الصورة الممسوحة', 'The wiped text': 'النص الممسوح',
    'Copy it': 'انسخه', 'The check failed.': 'فشل الفحص.', 'Choose a picture first.': 'اختر صورة أولًا.', 'Paste a text first.': 'الصق نصًا أولًا.',
    'Our own format: does it carry the Stego Studio header?': 'صيغتنا نحن: هل تحمل ترويسة ستيغو ستوديو؟',
    'Known cover: is it a changed copy of a public gallery picture?': 'غطاء معروف: هل هي نسخة معدّلة من صورة معرض علنية؟',
    'Compared with the original you gave (an attacker who has it)': 'المقارنة مع الأصل الذي أعطيته (مهاجم يملكه)',
    'Black-and-white picture with colour noise?': 'صورة بالأبيض والأسود فيها ضجيج لوني؟',
    'Visual attack: the last bit of every value as a picture': 'الهجوم البصري: البت الأخير من كل قيمة على شكل صورة',
    'Chi-square attack, read from the top-left': 'هجوم chi-square، قراءةً من أعلى اليسار',
    'RS analysis': 'تحليل RS', 'Sample pair analysis (SPA)': 'تحليل أزواج العيّنات (SPA)', 'Weighted stego analysis (WS)': 'تحليل الإخفاء الموزون (WS)',
    'How big is the message? (quantitative steganalysis)': 'ما حجم الرسالة؟ (تحليل إخفاء كمّي)',
    'Hidden data found': 'وُجدت بيانات مخفية', 'Hidden data is likely': 'وجود بيانات مخفية مرجَّح', 'Possible hidden data': 'بيانات مخفية محتملة',
    'Nothing found': 'لم يُعثر على شيء', 'Unclear: these detectors are not reliable on this picture': 'غير واضح: هذه الكواشف غير موثوقة على هذه الصورة',
    'Invisible characters': 'الأحرف غير المرئية', 'Our own format: a Stego Studio text packet?': 'صيغتنا نحن: حزمة نص من ستيغو ستوديو؟',
    'Spaces and tabs at the ends of lines (SNOW method)': 'مسافات وعلامات جدولة في نهايات الأسطر (طريقة SNOW)',
    'Look-alike letters from other alphabets': 'أحرف متشابهة من أبجديات أخرى', 'Unusual space characters': 'محارف مسافة غير عادية',
    'Unicode tag characters and stray variation selectors': 'محارف الوسوم في Unicode ومحدِّدات التنويع الشاردة',
    'Every last bit replaced by a random bit': 'كل بت أخير استُبدل ببت عشوائي', "The team's reader, before and after": 'قارئ الفريق، قبل وبعد',
    'The price': 'الثمن', 'Everything invisible removed': 'أُزيل كل ما هو غير مرئي',
    'That file is not a picture these detectors can read.': 'هذا الملف ليس صورة تستطيع هذه الكواشف قراءتها.',
    'The picture is too small to analyse (at least 16 x 16 pixels).': 'الصورة أصغر من أن تُحلَّل (16 x 16 بكسل على الأقل).',
    '16-bit and floating-point pictures are not supported: these detectors read 8-bit values.': 'صور 16 بت والفاصلة العائمة غير مدعومة: هذه الكواشف تقرأ قيم 8 بت.',
    'The picture is too large to analyse (at most 25 megapixels and 12,000 pixels on a side, like the Hide page).': 'الصورة أكبر من أن تُحلَّل (25 ميغابكسل على الأكثر و12,000 بكسل في كل ضلع، كصفحة إخفاء).',
    "Member 2's code is not available here.": 'شيفرة العضو 2 غير متاحة هنا.',
    'Too large.': 'كبير جدًا.',
  };

  /* ---------- sentences of the server's longer explanations (joined into one paragraph there) ---------- */
  const SENT = {
    'It looks exactly the same.': 'وتبدو تمامًا كما كانت.',
    "The header that says so is public by design, so anyone with the team's code can tell a message is there and how long it is, but not read it.":
      'الترويسة التي تقول ذلك علنية عن قصد، لذا يستطيع أي أحد لديه شيفرة الفريق أن يعرف أن هناك رسالة وكم طولها، لكن لا يستطيع قراءتها.',
    'The header alone gives the hiding away.': 'الترويسة وحدها تفضح الإخفاء.',
    'No Stego Studio header: this file was not made by the Hide page (or it was edited afterwards, which also destroys the message).':
      'لا توجد ترويسة ستيغو ستوديو: هذا الملف لم تصنعه صفحة إخفاء (أو عُدّل بعد ذلك، وهذا يدمّر الرسالة أيضًا).',
    "Anyone with the team's code can read it.": 'يستطيع أي أحد لديه شيفرة الفريق قراءتها.',
    'It is half 1 of a split message: on its own it is random noise.': 'إنها النصف 1 من رسالة مقسَّمة: وحدها هي ضجيج عشوائي.',
    'It is half 2 of a split message: on its own it is random noise.': 'إنها النصف 2 من رسالة مقسَّمة: وحدها هي ضجيج عشوائي.',
    "Not one of the website's gallery pictures, so there is no public original to compare with.": 'ليست من صور معرض الموقع، فلا يوجد أصل علني للمقارنة معه.',
    'Anyone can download the original and compare, so a message hidden in a gallery picture is always detectable this way.':
      'يستطيع أي أحد تنزيل الأصل والمقارنة، لذا فالرسالة المخفية في صورة معرض يمكن كشفها دائمًا بهذه الطريقة.',
    'The colour values are identical to the original: nothing was hidden in them.': 'قيم الألوان مطابقة للأصل: لم يُخفَ فيها شيء.',
    'A JPEG differs from its original anyway, because compression changes values, so this comparison cannot tell.':
      'ملف JPEG يختلف عن أصله في كل الأحوال، لأن الضغط يغيّر القيم، فلا تستطيع هذه المقارنة الجزم.',
    "(The team's JPEG mode changes values by more than 1.)": '(وضع JPEG لدى الفريق يغيّر القيم بأكثر من 1.)',
    'The picture was edited or re-compressed, so this comparison alone cannot tell.': 'الصورة عُدّلت أو أُعيد ضغطها، فلا تستطيع هذه المقارنة وحدها الجزم.',
    'With the original, last-bit hiding is always visible, with flips or ±1: keep originals private.':
      'مع وجود الأصل، يظهر الإخفاء في البت الأخير دائمًا، بالقلب أو بـ±1: احتفظ بالأصول لنفسك.',
    'No: the colours look like a normal picture.': 'لا: الألوان تبدو كصورة عادية.',
    'Black = last bit 0, white = 1.': 'الأسود = البت الأخير 0، والأبيض = 1.',
    'In a clean photo you can often still see shapes; a band of even noise at the top is plain LSB written from the top-left.':
      'في الصورة النظيفة يمكنك غالبًا أن ترى أشكالًا؛ أما شريط من الضجيج المنتظم في الأعلى فهو LSB بسيط كُتب من أعلى اليسار.',
    'Plain LSB written from the top-left looks like this, but so do some clean photos with a smooth top, and the other detectors see nothing here.':
      'هكذا يبدو LSB البسيط المكتوب من أعلى اليسار، لكن كذلك تبدو بعض الصور النظيفة ذات الأعلى الناعم، والكواشف الأخرى لا ترى شيئًا هنا.',
    'High everywhere: plain LSB over the whole picture, or a smooth picture (a common false alarm).':
      'مرتفع في كل مكان: LSB بسيط على الصورة كلها، أو صورة ناعمة (إنذار كاذب شائع).',
    'Some rise, but not the plain-LSB pattern.': 'بعض الارتفاع، لكن ليس نمط LSB البسيط.',
    'No sign of plain LSB in reading order.': 'لا إشارة إلى LSB بسيط بترتيب القراءة.',
    "Changes scattered at random positions, like the team's method makes, are invisible to this attack.":
      'التغييرات المتناثرة في مواضع عشوائية، كما تفعل طريقة الفريق، لا يراها هذا الهجوم.',
    'JPEG files are not suited to these last-bit detectors: compression already scrambles the last bits.':
      'ملفات JPEG لا تناسب كواشف البت الأخير هذه: الضغط يبعثر البتات الأخيرة أصلًا.',
    "The website's gallery pictures are computer-made and read high even when clean.": 'صور معرض الموقع مصنوعة بالحاسوب وتعطي قراءات مرتفعة حتى وهي نظيفة.',
    'This picture is too small for these statistics (under 64 x 64 pixels).': 'هذه الصورة أصغر من أن تناسب هذه الإحصاءات (أقل من 64 x 64 بكسل).',
    'Clean photos read about 0.01 to 0.03 on average, but some textured ones (grass, gravel) up to about 0.3.':
      'الصور النظيفة تعطي في المتوسط نحو 0.01 إلى 0.03، لكن بعض الصور كثيرة التفاصيل (عشب، حصى) تصل إلى نحو 0.3.',
    'Plain LSB reads about the share of values it overwrote (0.5 for half of them).': 'LSB البسيط يعطي تقريبًا حصة القيم التي كتب فوقها (0.5 لنصفها).',
    'No estimate: these estimators are not reliable on this picture.': 'لا تقدير: هذه المقدِّرات غير موثوقة على هذه الصورة.',
    'The estimators assume the message is spread over the whole picture; one packed into a part of it can read too low.':
      'تفترض المقدِّرات أن الرسالة موزَّعة على الصورة كلها؛ والرسالة المحشورة في جزء منها قد تُقرأ أقل من حجمها.',
    "For the team's method the estimate is usually well below the true size for large messages (matrix embedding hides more bits per changed value), and for small messages the picture's own clean reading dominates, so it can even be too high.":
      'مع طريقة الفريق يكون التقدير عادةً أقل بكثير من الحجم الحقيقي للرسائل الكبيرة (التضمين المصفوفي يخفي بتات أكثر لكل قيمة متغيّرة)، ومع الرسائل الصغيرة تطغى قراءة الصورة النظيفة نفسها، فقد يكون التقدير مرتفعًا جدًا.',
    'At least one check is certain (see the checks marked in red).': 'فحص واحد على الأقل مؤكَّد (انظر الفحوص المعلَّمة بالأحمر).',
    'The statistical detectors give signs, but they also do on clean pictures of this kind.': 'الكواشف الإحصائية تعطي إشارات، لكنها تفعل ذلك أيضًا مع الصور النظيفة من هذا النوع.',
    'Some detectors give a sign, but clean pictures sometimes do too.': 'بعض الكواشف تعطي إشارة، لكن الصور النظيفة تفعل ذلك أحيانًا أيضًا.',
    'None of the checks found hidden data.': 'لم يجد أي فحص بيانات مخفية.',
    "That does not prove the picture is clean: a small message hidden with the team's method is built to pass these detectors.":
      'هذا لا يثبت أن الصورة نظيفة: فالرسالة الصغيرة المخفية بطريقة الفريق مصمَّمة لتجتاز هذه الكواشف.',
    "None. Zero-width steganography (like the team's) always adds dozens of them.": 'لا شيء. الإخفاء بالمحارف الصفرية العرض (كطريقة الفريق) يضيف منها العشرات دائمًا.',
    'A run of 8 or more, or many spread between the words, is what zero-width steganography leaves.':
      'سلسلة من 8 أو أكثر، أو كثير منها موزَّع بين الكلمات، هو ما يتركه الإخفاء بالمحارف الصفرية العرض.',
    'The packet format is public, so anyone with the team\'s code can tell a message is there.': 'صيغة الحزمة علنية، لذا يستطيع أي أحد لديه شيفرة الفريق أن يعرف أن هناك رسالة.',
    'SNOW hides bits in exactly these places.': 'تخفي SNOW البتات في هذه المواضع بالضبط.',
    'No line ends with spaces or tabs.': 'لا ينتهي أي سطر بمسافات أو علامات جدولة.',
    'Swapping letters for look-alikes can hide bits.': 'استبدال الأحرف بأحرف شبيهة يمكن أن يخفي بتات.',
    'None: no word mixes Latin letters with look-alikes from other alphabets.': 'لا شيء: لا توجد كلمة تخلط أحرفًا لاتينية بأحرف شبيهة من أبجديات أخرى.',
    'Choosing between space characters is another way to hide bits.': 'الاختيار بين محارف المسافة طريقة أخرى لإخفاء البتات.',
    'None: only normal spaces.': 'لا شيء: مسافات عادية فقط.',
    'Both are invisible and are used to smuggle text.': 'كلاهما غير مرئي ويُستخدم لتهريب النص.',
    'None.': 'لا شيء.',
    'Our own format was recognised.': 'تم التعرّف على صيغتنا نحن.',
    'A text-steganography trick was found (see the checks marked in red).': 'وُجدت حيلة إخفاء نصي (انظر الفحوص المعلَّمة بالأحمر).',
    'Something unusual was found, but ordinary texts sometimes contain it too.': 'وُجد شيء غير عادي، لكن النصوص العادية تحتويه أحيانًا أيضًا.',
    'Methods that change the words themselves (synonyms, text written by a language model) cannot be found by these checks.':
      'الطرق التي تغيّر الكلمات نفسها (المترادفات، أو نص كتبه نموذج لغوي) لا تستطيع هذه الفحوص إيجادها.',
    'Saved as PNG.': 'حُفظت بصيغة PNG.',
    "The message survived: the team's JPEG mode hides in the JPEG's DCT coefficients, not in last bits, and it is built to survive re-compression.":
      'نجت الرسالة: وضع JPEG لدى الفريق يُخفي في معاملات DCT لملف JPEG، لا في البتات الأخيرة، وهو مصمَّم لينجو من إعادة الضغط.',
    'This wipe removes last-bit messages only.': 'هذا المسح يزيل رسائل البت الأخير فقط.',
    'The message is gone: its header and every hidden bit are now random.': 'زالت الرسالة: ترويستها وكل بت مخفي فيها صارت عشوائية الآن.',
    'The message is gone.': 'زالت الرسالة.',
    'A wiped picture reads as full of hidden data to SPA and WS (every last bit is now random; RS becomes unstable), so a censor would rather wipe every picture than accuse anyone.':
      'الصورة الممسوحة تبدو لـSPA وWS مليئة ببيانات مخفية (كل بت أخير صار عشوائيًا؛ وRS يصبح غير مستقر)، لذا يفضّل الرقيب مسح كل الصور على اتهام أي أحد.',
    "Last-bit hiding (PNG and BMP) cannot survive this; methods built for robustness, like the team's JPEG mode, can, at the cost of capacity and detectability.":
      'الإخفاء في البت الأخير (PNG وBMP) لا ينجو من هذا؛ أما الطرق المصمَّمة للمتانة، كوضع JPEG لدى الفريق، فتنجو، على حساب السعة وسهولة الكشف.',
    'The text reads the same; normal emoji, flags, Persian, Arabic and Indic spelling are kept.': 'النص يُقرأ كما هو؛ والإيموجي العادية والأعلام والكتابة الفارسية والعربية والهندية تبقى.',
    'Not caught: words written entirely in look-alike letters.': 'لا يُلتقط: الكلمات المكتوبة بالكامل بأحرف شبيهة.',
    'Many chat apps and e-mail systems already do part of this.': 'تطبيقات دردشة وأنظمة بريد كثيرة تفعل جزءًا من هذا أصلًا.',
    'Text hiding that changes the words themselves (synonyms) would survive, but it holds far less.': 'الإخفاء النصي الذي يغيّر الكلمات نفسها (المترادفات) سينجو، لكنه يتّسع لأقل بكثير.',
  };

  const READS = { 'message': 'رسالة', 'locked message': 'رسالة مقفلة', 'nothing': 'لا شيء', 'unavailable': 'غير متاح' };
  const ODD = { 'no-break space': 'مسافة غير فاصلة', 'narrow no-break space': 'مسافة ضيقة غير فاصلة' };
  const t = (s) => window.i18n.t(s);                       // any translation of the site, or the English
  const gallery = (name) => t(name);

  // Sentence patterns: one sentence of a server explanation that holds numbers or names.
  const SP = [
    [/^"(.+)" now carries ([\d,]+) invisible characters \((locked with a password|no password)\)\.$/,
      (m) => `"${m[1]}" تحمل الآن ${m[2]} حرفًا غير مرئي (${m[3] === 'no password' ? 'بلا كلمة مرور' : 'مقفلة بكلمة مرور'}).`],
    [/^([\d,]+) bytes hidden \((locked|no password)\)\.$/, (m) => `أُخفي ${m[1]} بايت (${m[2] === 'locked' ? 'مقفلة' : 'بلا كلمة مرور'}).`],
    [/^([\d,]+) of ([\d,]+) colour values changed, each by 1\.$/, (m) => `تغيّرت ${m[1]} من ${m[2]} قيمة لونية، كلٌّ منها بمقدار 1.`],
    [/^PSNR ([\d.]+) dB \(above 40 dB nobody can see it\)\.$/, (m) => `PSNR ${m[1]} dB (فوق 40 dB لا يستطيع أحد رؤيته).`],
    [/^Got (['"].*['"])$/, (m) => `وصلت ${m[1]}`],
    [/^Not tested here: (.+)$/, (m) => `لم يُختبر هنا: ${t(m[1])}`],
    [/^(\d+) damaged copies returned a different message\.$/, (m) => `${m[1]} نسخ تالفة أرجعت رسالة مختلفة.`],
    [/^Harmless: "(.+)" Harmful: "(.+)" Each will get a random 8-character reference code, so there are billions of versions of each\.$/,
      (m) => `البريئة: "${m[1]}" الضارة: "${m[2]}" ستحصل كل واحدة على رمز مرجعي عشوائي من 8 أحرف، فيكون لكل منهما مليارات النسخ.`],
    [/^Store the CRC-32 of ([\d,]+) versions of the harmless message$/, (m) => `خزّن CRC-32 لـ${m[1]} نسخة من الرسالة البريئة`],
    [/^With ([\d,]+) values stored, each try matches with a chance of 1 in ([\d,]+), so on average about ([\d,]+) checksums are needed in all\.$/,
      (m) => `مع تخزين ${m[1]} قيمة، تتطابق كل محاولة باحتمال 1 من ${m[2]}، فيلزم في المتوسط نحو ${m[3]} مجموع تحقق إجمالًا.`],
    [/^Collision found after ([\d,]+) checksums in ([\d.]+) seconds$/, (m) => `وُجد تصادم بعد ${m[1]} مجموع تحقق في ${m[2]} ثانية`],
    [/^(".+") Both have CRC-32 ([0-9a-f]+)\.$/, (m) => `${m[1]} لكلتيهما CRC-32 ‏${m[2]}.`],
    [/^reveal\(\) returns: (.+)$/, (m) => `تُرجع reveal(): ${m[1]}`],
    [/^Yes: a password-locked Stego Studio message( of ([\d,]+) bytes)?\.$/,
      (m) => `نعم: رسالة ستيغو ستوديو مقفلة بكلمة مرور${m[1] ? ` حجمها ${m[2]} بايت` : ''}.`],
    [/^Not checked on this computer: (.+)$/, (m) => `لم يُفحص على هذا الحاسوب: ${t(m[1])}`],
    [/^Yes: a valid Stego Studio header \(a message of ([\d,]+) bytes\), but the message itself is damaged, so it cannot be read\.$/,
      (m) => `نعم: ترويسة ستيغو ستوديو صالحة (رسالة حجمها ${m[1]} بايت)، لكن الرسالة نفسها تالفة، فلا يمكن قراءتها.`],
    [/^Yes: a Stego Studio message with no password \(([\d,]+) bytes\)\.$/, (m) => `نعم: رسالة ستيغو ستوديو بلا كلمة مرور (${m[1]} بايت).`],
    [/^It is half (\d+) of a split message: on its own it is random noise\.$/, (m) => `إنها النصف ${m[1]} من رسالة مقسَّمة: وحدها هي ضجيج عشوائي.`],
    [/^It is piece (\d+) of (\d+) of a message spread over several pictures\.$/, (m) => `إنها الجزء ${m[1]} من ${m[2]} من رسالة موزَّعة على عدة صور.`],
    [/^An exact copy of the public gallery picture "(.+)": nothing was changed\.$/, (m) => `نسخة مطابقة تمامًا لصورة المعرض العلنية "${gallery(m[1])}": لم يتغيّر شيء.`],
    [/^This is the public gallery picture "(.+)" with ([\d,]+) of ([\d,]+) colour values changed by hiding \(red on the map\)\.$/,
      (m) => `هذه صورة المعرض العلنية "${gallery(m[1])}" وقد تغيّرت ${m[2]} من ${m[3]} قيمة لونية بسبب الإخفاء (بالأحمر على الخريطة).`],
    [/^The original is (\d+) x (\d+) pixels and this picture (\d+) x (\d+): they cannot be compared value by value\.$/,
      (m) => `الأصل ${m[1]} x ${m[2]} بكسل وهذه الصورة ${m[3]} x ${m[4]}: لا يمكن مقارنتهما قيمةً بقيمة.`],
    [/^The transparency also differs in ([\d,]+) pixels\.$/, (m) => `والشفافية أيضًا تختلف في ${m[1]} بكسل.`],
    [/^([\d,]+) of ([\d,]+) values differ, by up to (\d+)\.$/, (m) => `تختلف ${m[1]} من ${m[2]} قيمة، بما يصل إلى ${m[3]}.`],
    [/^([\d,]+) values differ, by up to (\d+): more than last-bit hiding changes \(exactly 1\)\.$/,
      (m) => `تختلف ${m[1]} قيمة، بما يصل إلى ${m[2]}: أكثر مما يغيّره الإخفاء في البت الأخير (1 بالضبط).`],
    [/^([\d,]+) of ([\d,]+) values differ from the original, each by exactly 1, scattered like hidden bits \(red on the map\)\.$/,
      (m) => `تختلف ${m[1]} من ${m[2]} قيمة عن الأصل، كلٌّ منها بمقدار 1 بالضبط، متناثرة كبتات مخفية (بالأحمر على الخريطة).`],
    [/^Grey everywhere except ([\d,]+) pixels whose colours differ by 1 or 2: the mark left by hiding in a black-and-white picture saved as colour\.$/,
      (m) => `رمادية في كل مكان عدا ${m[1]} بكسل تختلف ألوانها بمقدار 1 أو 2: وهي العلامة التي يتركها الإخفاء في صورة بالأبيض والأسود محفوظة ملوّنة.`],
    [/^Probability of hidden data is high at the start and drops after about (\d+)% of the picture: the signature of plain LSB written in reading order\.$/,
      (m) => `احتمال وجود بيانات مخفية مرتفع في البداية وينخفض بعد نحو ${m[1]}% من الصورة: وهذه بصمة LSB البسيط المكتوب بترتيب القراءة.`],
    [/^High at the start, dropping after about (\d+)% of the picture\.$/, (m) => `مرتفع في البداية، وينخفض بعد نحو ${m[1]}% من الصورة.`],
    [/^\(measured on the central (\d+) x (\d+) pixels\)$/, (m) => `(مَقيس على ${m[1]} x ${m[2]} بكسل في الوسط)`],
    [/^Estimated share of colour values carrying a hidden bit: ([\d.]+)\.$/, (m) => `الحصة المقدَّرة لقيم الألوان التي تحمل بتًا مخفيًا: ${m[1]}.`],
    [/^\(The raw reading, (-?[\d.]+), is outside 0 to 1: these estimators become unstable when nearly every value carries a hidden bit\.\)$/,
      (m) => `(القراءة الخام، ${m[1]}، خارج المجال من 0 إلى 1: هذه المقدِّرات تصبح غير مستقرة حين تحمل كل القيم تقريبًا بتًا مخفيًا.)`],
    [/^No estimate: the readings \((-?[\d.]+) to (-?[\d.]+)\) are within what clean photos give\.$/,
      (m) => `لا تقدير: القراءات (${m[1]} إلى ${m[2]}) ضمن ما تعطيه الصور النظيفة.`],
    [/^RS, SPA and WS estimate that about (\d+)% of the ([\d,]+) colour values carry a hidden bit: a message of about ([\d,]+) bytes if it was written as plain LSB \(from ([\d,]+) to ([\d,]+) bytes by the three estimators\)\.$/,
      (m) => `تقدّر RS وSPA وWS أن نحو ${m[1]}% من ${m[2]} قيمة لونية تحمل بتًا مخفيًا: أي رسالة بنحو ${m[3]} بايت لو كُتبت بـLSB البسيط (من ${m[4]} إلى ${m[5]} بايت حسب المقدِّرات الثلاثة).`],
    [/^(\w+) picture, (\d+) x (\d+) pixels$/, (m) => `صورة ${m[1]}، ${m[2]} x ${m[3]} بكسل`],
    [/^([\d,]+) colour values \((grey|red, green, blue)\)\.$/, (m) => `${m[1]} قيمة لونية (${m[2] === 'grey' ? 'رمادي' : 'أحمر، أخضر، أزرق'}).`],
    [/^(\d+) of the 4 statistical detectors give a strong sign of last-bit hiding\.$/, (m) => `${m[1]} من الكواشف الإحصائية الأربعة تعطي إشارة قوية على الإخفاء في البت الأخير.`],
    [/^([\d,]+) characters, ([\d,]+) bytes$/, (m) => `${m[1]} حرفًا، ${m[2]} بايت`],
    [/^(\d+) line\(s\)\.$/, (m) => `${m[1]} سطر.`],
    [/^([\d,]+) invisible characters, the longest run ([\d,]+) in a row: ([^.]+)\.$/, (m) => `${m[1]} حرفًا غير مرئي، أطول سلسلة منها ${m[2]} متتالية: ${m[3]}.`],
    [/^(\d+) of them are normal: they join emoji or Persian letters\.$/, (m) => `${m[1]} منها عادية: تصل الإيموجي أو الأحرف الفارسية.`],
    [/^Yes: ([\d,]+) hidden characters in (\w+) mode hold ([^.]+)\.$/, (m) => {
      const w = m[3];
      let what = w;
      let x;
      if (w === "the website's first text format (tag ZW)") what = 'صيغة النص الأولى للموقع (الوسم ZW)';
      else if ((x = w.match(/^a password-locked message \(tag (\w+)\)$/))) what = `رسالة مقفلة بكلمة مرور (الوسم ${x[1]})`;
      else if ((x = w.match(/^a message with no password \(tag (\w+)\), ([\d,]+) bytes$/))) what = `رسالة بلا كلمة مرور (الوسم ${x[1]})، ${x[2]} بايت`;
      return `نعم: ${m[1]} حرفًا مخفيًا بوضع ${m[2]} تحمل ${what}.`;
    }],
    [/^No Stego Studio packet \((.+)\)$/, (m) => `لا توجد حزمة ستيغو ستوديو (${t(m[1])})`],
    [/^(\d+) line\(s\) end with (\d+) invisible spaces or tabs \((\d+) tabs\)\.$/, (m) => `${m[1]} سطر تنتهي بـ${m[2]} مسافة أو علامة جدولة غير مرئية (${m[3]} علامة جدولة).`],
    [/^(\d+) word\(s\) mix Latin letters with Cyrillic or Greek look-alikes, for example ([^.]+)\.$/,
      (m) => `${m[1]} كلمة تخلط أحرفًا لاتينية بأحرف شبيهة من الكيريلية أو اليونانية، مثل ${m[2].replace(/", "/g, '"، "')}.`],
    [/^(\d+) unusual spaces: ([^.]+)\.$/, (m) => `${m[1]} مسافة غير عادية: ${m[2].split(', ').map(s => ODD[s] || s).join('، ')}.`],
    [/^(\d+) invisible tag characters(?: spelling "(.*)")? and (\d+) variation selectors not after an emoji\.$/,
      (m) => `${m[1]} من محارف الوسوم غير المرئية${m[2] !== undefined ? ` تكتب "${m[2]}"` : ''} و${m[3]} من محدِّدات التنويع ليست بعد إيموجي.`],
    [/^([\d,]+) of ([\d,]+) colour values changed, each by 1 \(PSNR ([\d.]+|inf) dB: nobody can see it\)\.$/,
      (m) => `تغيّرت ${m[1]} من ${m[2]} قيمة لونية، كلٌّ منها بمقدار 1 (PSNR ${m[3]} dB: لا يستطيع أحد رؤيته).`],
    [/^Before: (message|locked message|nothing|unavailable)\.$/, (m) => `قبل: ${READS[m[1]]}.`],
    [/^After: (message|locked message|nothing|unavailable)\.$/, (m) => `بعد: ${READS[m[1]]}.`],
    [/^Removed or replaced: (\d+) invisible characters, (\d+) tag characters, (\d+) stray variation selectors, (\d+) spaces or tabs at line ends, (\d+) unusual spaces made normal, (\d+) look-alike letters made Latin\.$/,
      (m) => `أُزيل أو استُبدل: ${m[1]} حرفًا غير مرئي، و${m[2]} من محارف الوسوم، و${m[3]} من محدِّدات التنويع الشاردة، و${m[4]} مسافة أو علامة جدولة في نهايات الأسطر، و${m[5]} مسافة غير عادية صارت عادية، و${m[6]} حرفًا شبيهًا صار لاتينيًا.`],
    [/^This file cannot be read: (.+)$/, (m) => `لا يمكن قراءة هذا الملف: ${m[1]}`],
    [/^The original: (.+)$/, (m) => `الأصل: ${t(m[1])}`],
    [/^For the check, keep the text under ([\d,]+) characters\.$/, (m) => `في هذا الفحص، اجعل النص أقل من ${m[1]} حرف.`],
    [/^(\w*Error): (.+)$/, (m) => `${m[1]}: ${t(m[2])}`],
  ];

  // One sentence: a fixed sentence, a sentence pattern, or a fixed title with a full stop after it ("<b>Nothing found.</b>").
  function one(s) {
    if (Object.prototype.hasOwnProperty.call(SENT, s)) return SENT[s];
    if (Object.prototype.hasOwnProperty.call(PAGE, s)) return PAGE[s];
    for (const [re, fn] of SP) { const m = s.match(re); if (m) return fn(m); }
    const bare = s.replace(/\.$/, '');
    if (bare !== s && Object.prototype.hasOwnProperty.call(PAGE, bare)) return PAGE[bare] + '.';
    return null;
  }
  // A whole explanation: split into sentences, translate each; only if every sentence is known.
  function many(k) {
    const parts = k.replace(/(\(measured on the central \d+ x \d+ pixels\)) ?/g, '$1\n')
      .split(/\n|(?<=[.!?]|[.!?]\))\s+(?=[A-Z0-9("])/).filter(Boolean);
    const out = [];
    for (const p of parts) { const a = one(p); if (a == null) return null; out.push(a); }
    return out.join(' ');
  }
  // A pattern that matches only when the function gives a translation (so other members' patterns still run).
  const when = (fn) => [{ [Symbol.match]: (k) => { const r = fn(k); return r == null ? null : [k, r]; } }, (m) => m[1]];

  const shortAr = (s) => SHORT[s] || null;
  const testsWord = (c) => (c === '1' ? 'اختبار واحد' : `${c} اختبارات`);
  const extraAr = (list) => list.split(', ').map((x) => {
    let m;
    if ((m = x.match(/^(\d+) known issues? now fixed \(remove their expected-failure mark\)$/))) return `${m[1]} مشكلات معروفة أُصلحت الآن (أزِل علامة الفشل المتوقَّع عنها)`;
    if ((m = x.match(/^(\d+) known issues?$/))) return `${m[1]} ${m[1] === '1' ? 'مشكلة معروفة' : 'مشكلات معروفة'}`;
    if ((m = x.match(/^(\d+) skipped$/))) return `${m[1]} تُخطّي`;
    if ((m = x.match(/^(\d+) not run$/))) return `${m[1]} لم يُشغَّل`;
    return x;
  }).join('، ');

  const words = Object.assign({}, SHORT, FILES, TESTS, CHARTS, PAGE);
  delete words.Text;                                       // keep the site's own "Text" (نص)

  const blocks = {
    'Hide a message, check an untouched copy, then damage the picture or the sentence in seven ways. The rule: the right message or a clear error, never a different message.':
      'أخفِ رسالة، وافحص نسخة لم تُمسّ، ثم أتلِف الصورة أو الجملة بسبع طرق. القاعدة: الرسالة الصحيحة أو خطأ واضح، <b>ولا رسالة مختلفة أبدًا</b>.',
    'Made by the five experiments. All numbers and tables are in Member 5/README.md and Member 5/results/.':
      'من إنتاج التجارب الخمس. كل الأرقام والجداول موجودة في <code>Member 5/README.md</code> و<code>Member 5/results/</code>.',
  };

  const patterns = [
    // choice bar, run button, group cards
    [/^All \((\d+)\)$/, (m) => `الكل (${m[1]})`],
    when((k) => { const m = k.match(/^(.+) \((\d+)\)$/); return m && shortAr(m[1]) ? `${shortAr(m[1])} (${m[2]})` : null; }),
    when((k) => { const m = k.match(/^\((.+)\)$/); return m && TESTS[m[1]] ? `(${TESTS[m[1]]})` : null; }),   // the class after an extra row
    [/^Run all (\d+ )?tests$/, (m) => (m[1] ? `شغّل كل الاختبارات الـ${m[1].trim()}` : 'شغّل كل الاختبارات')],
    when((k) => {
      const m = k.match(/^Run the (\d+) (.+) tests$/);
      if (!m) return null;
      const s = Object.keys(SHORT).find((x) => x.toLowerCase() === m[2]);
      return s ? `شغّل اختبارات ${SHORT[s]} الـ${m[1]}` : null;
    }),
    [/^(\d+) tests$/, (m) => testsWord(m[1])],
    [/^(Show|Hide) the (\d+) tests$/, (m) => `${m[1] === 'Show' ? 'اعرض' : 'أخفِ'} الاختبارات الـ${m[2]}`],
    // counts, pills and the final banner
    [/^\/ (\d+) run$/, (m) => `/ ${m[1]} شُغّل`],
    [/^✗ (\d+) failed$/, (m) => `✗ فشل ${m[1]}`],
    [/^✓ (\d+) of (\d+) passed$/, (m) => `✓ نجح ${m[1]} من ${m[2]}`],
    [/^✓ (\d+) passed, (.+)$/, (m) => `✓ نجح ${m[1]}، ${extraAr(m[2])}`],
    [/^(\d+) of (\d+) tests failed$/, (m) => `فشل ${m[1]} من ${m[2]} اختبار`],
    [/^All (\d+) tests passed$/, (m) => `نجحت كل الاختبارات الـ${m[1]}`],
    [/^(\d+) of (\d+) tests passed$/, (m) => `نجح ${m[1]} من ${m[2]} اختبار`],
    [/^(and none failed )?in ([\d.]+) s(?: \((.+)\))?\.( The red group shows which\.)?$/,
      (m) => `${m[1] ? 'ولم يفشل أي منها ' : ''}في ${m[2]} ث${m[3] ? ` (${extraAr(m[3])})` : ''}.${m[4] ? ' المجموعة الحمراء تبيّن أيّها.' : ''}`],
    [/^([\d.]+) s$/, (m) => `${m[1]} ث`],
    [/^A run of (.+) was already going \(started from another tab or by another user\)\. Showing it\.$/,
      (m) => `كان هناك تشغيل جارٍ لـ${m[1] === 'all test files' ? 'كل ملفات الاختبار' : (FILES[m[1]] || m[1])} (بدأ من تبويب آخر أو من مستخدم آخر). نعرضه الآن.`],
    [/^Lost contact with the test run \((.+)\)\. Click Run again to see it\.$/, (m) => `انقطع الاتصال بتشغيل الاختبارات (${t(m[1])}). انقر «شغّل» مرة أخرى لرؤيته.`],
    [/^(The tests took too long and were stopped\.|The test run stopped unexpectedly\.) (.+)$/, (m) => `${PAGE[m[1]]} ${m[2]}`],
    // tiles (headline numbers from the results tables)
    [/^([\d,]+) B$/, (m) => `${m[1]} بايت`],
    [/^([\d.]+)% of what plain LSB could hold$/, (m) => `${m[1]}% مما يتّسع له LSB البسيط`],
    [/^plain LSB: ([\d.]+) dB; above 40 dB nobody can see it$/, (m) => `LSB البسيط: ${m[1]} dB؛ فوق 40 dB لا يستطيع أحد رؤيته`],
    [/^plain LSB: (.+%)$/, (m) => `LSB البسيط: ${m[1]}`],
    [/^and (\d+) of (\d+) clean pictures flagged$/, (m) => `و${m[1]} من ${m[2]} صورة نظيفة عُلِّمت`],
    [/^theory ([\d,]+); not 4\.3 billion$/, (m) => `النظرية ${m[1]}؛ لا 4.3 مليار`],
    // detector badges
    [/^(Strong sign|Weak sign|No sign) · (-?[\d.]+)$/, (m) => `${PAGE[m[1]]} · ${m[2]}`],
    [/^≈ ([\d,]+) bytes$/, (m) => `≈ ${m[1]} بايت`],
    // the server's explanations, one sentence or several
    when(many),
    when(one),
  ];

  window.i18n.add(words, blocks, patterns);

  /* The group pills "✓ 58 of 58 passed": Member 3's general "✓ ..." pattern answers first and leaves them
     in English, so they are translated here, and put back when English is chosen again. */
  const PILL = [
    [/^✓ (\d+) of (\d+) passed$/, (m) => `✓ نجح ${m[1]} من ${m[2]}`],
    [/^✓ (\d+) passed, (.+)$/, (m) => `✓ نجح ${m[1]}، ${extraAr(m[2])}`],
  ];
  const pillText = new WeakMap();                          // pill -> { en, ar }
  function pills() {
    document.querySelectorAll('[data-m5] [data-pill]').forEach((el) => {
      const now = el.textContent, was = pillText.get(el);
      if (window.i18n.lang !== 'ar') {
        if (was && now === was.ar) el.textContent = was.en;
        pillText.delete(el);
        return;
      }
      if (was && now === was.ar) return;
      for (const [re, fn] of PILL) {
        const m = now.match(re);
        if (m) { const ar = fn(m); pillText.set(el, { en: now, ar }); el.textContent = ar; return; }
      }
    });
  }
  const box = document.querySelector('[data-m5]');
  if (box) new MutationObserver(pills).observe(box, { subtree: true, childList: true, characterData: true });
  document.addEventListener('langchange', pills);
})();
