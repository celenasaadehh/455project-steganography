/* Arabic interface.
   The page is written in English. When Arabic is on, every English text node and
   label (placeholder, title, aria-label, alt) that has a translation below is swapped,
   including text the app adds later (a MutationObserver watches the page). Switching
   back to English restores the originals. Anything the user typed or revealed
   (secret messages, stego text, names) is never touched. */
(function () {
  'use strict';

  const AR = {
    // ---- navigation and titles
    'Stego Studio': 'ستيغو ستوديو',
    'Hide': 'إخفاء', 'Reveal': 'كشف', 'Gallery': 'المعرض', 'Learn': 'تعلّم', 'History': 'السجل', 'Settings': 'الإعدادات',
    'Sign out': 'تسجيل الخروج', 'My account': 'حسابي', 'Menu': 'القائمة', 'Back': 'رجوع', 'Close': 'إغلاق',

    // ---- sign in / register / verify
    'Sign in': 'تسجيل الدخول', 'Sign-in': 'تسجيل الدخول', 'Email': 'البريد الإلكتروني', 'Password': 'كلمة المرور',
    'New here?': 'جديد هنا؟', 'Create an account': 'أنشئ حسابًا', 'Create account': 'إنشاء حساب',
    'Already have one?': 'لديك حساب؟', 'First name': 'الاسم الأول', 'Last name': 'اسم العائلة',
    'Check your email': 'تحقّق من بريدك', 'We sent a 6-digit code to': 'أرسلنا رمزًا من 6 أرقام إلى',
    'Code': 'الرمز', 'Verify': 'تأكيد', 'Resend code': 'إعادة إرسال الرمز', 'Email verified': 'تم تأكيد البريد',
    'Fill in every field.': 'املأ جميع الحقول.', 'Enter the 6-digit code.': 'أدخل الرمز المكوّن من 6 أرقام.',
    'Wrong e-mail or password.': 'البريد أو كلمة المرور غير صحيحة.', 'Wrong code.': 'الرمز غير صحيح.',
    'Enter the 6-digit code from the e-mail.': 'أدخل الرمز المكوّن من 6 أرقام من البريد.',
    'That code has expired. Request a new one.': 'انتهت صلاحية الرمز. اطلب رمزًا جديدًا.',
    'Too many wrong tries. Request a new code.': 'محاولات خاطئة كثيرة. اطلب رمزًا جديدًا.',
    'That e-mail is already registered. Sign in instead.': 'هذا البريد مسجّل مسبقًا. سجّل الدخول بدلًا من ذلك.',
    'This e-mail is already verified. Sign in.': 'هذا البريد مؤكَّد مسبقًا. سجّل الدخول.',
    'Start by creating an account.': 'ابدأ بإنشاء حساب.', 'Please sign in.': 'يرجى تسجيل الدخول.',
    'Please enter your first name.': 'يرجى إدخال اسمك الأول.', 'First name cannot be empty.': 'لا يمكن ترك الاسم الأول فارغًا.',

    // ---- hide
    'Image': 'صورة', 'Text': 'نص', 'Choose a picture': 'اختر صورة', 'Pick a picture': 'اختر صورة', 'Pick a picture.': 'اختر صورة.',
    'from the gallery or this computer, or drop one here': 'من المعرض أو من هذا الجهاز، أو أفلتها هنا',
    'Change': 'تغيير', 'Change picture': 'تغيير الصورة', 'Image type': 'نوع الصورة',
    'JPEG · WhatsApp-safe photo': 'JPEG · صورة آمنة لواتساب', 'PNG · send as a file': 'PNG · أرسلها كملف', 'BMP · send as a file': 'BMP · أرسلها كملف',
    'How will you send it?': 'كيف ستُرسلها؟', 'PNG, JPEG, BMP or HEIC (iPhone photos)': 'PNG أو JPEG أو BMP أو HEIC (صور آيفون)',
    'Visible text everyone will see': 'النص الظاهر الذي يراه الجميع', 'Secret message': 'الرسالة السرية',
    'Lock with a password': 'قفل بكلمة مرور', 'No password: anyone can read the message.': 'بدون كلمة مرور: يستطيع أي شخص قراءة الرسالة.',
    'Password (at least 6 characters)': 'كلمة المرور (6 أحرف على الأقل)', 'Suggest a strong password': 'اقترح كلمة مرور قوية',
    'Too short': 'قصيرة جدًا', 'Weak': 'ضعيفة', 'Fair': 'مقبولة', 'Good': 'جيدة', 'Strong': 'قوية',
    'Hide password': 'إخفاء كلمة المرور', 'Show password': 'إظهار كلمة المرور',
    'Copied. Keep it somewhere safe': 'تم النسخ. احفظها في مكان آمن', 'Write it down somewhere safe': 'دوّنها في مكان آمن',
    'Split into two pictures': 'تقسيم على صورتين',
    'Choose the second picture': 'اختر الصورة الثانية', 'Choose the second picture.': 'اختر الصورة الثانية.',
    'Second picture': 'الصورة الثانية',
    'Add another picture': 'أضف صورة أخرى',
    'Download all': 'تنزيل الكل', 'Previous picture': 'الصورة السابقة', 'Next picture': 'الصورة التالية',
    'The secret message is too long for text mode.': 'الرسالة السرية أطول من أن يتسع لها وضع النص.', 'Added picture': 'صورة مضافة',
    'For a split or spread message, choose all its pictures, in any order': 'لرسالة مقسّمة أو موزّعة، اختر كل صورها بأي ترتيب',
    'A split message has exactly two halves. Remove the extra pictures.': 'للرسالة المقسّمة نصفان فقط. أزل الصور الزائدة.', 'the message is spread across them': 'الرسالة موزّعة عليها',
    'Still too long. Add another picture.': 'ما زالت طويلة. أضف صورة أخرى.',
    'One of the added pictures is missing. Choose it again.': 'إحدى الصور المضافة مفقودة. اخترها مجددًا.',
    'One of the added files is not an image we can read.': 'أحد الملفات المضافة ليس صورة يمكننا قراءتها.',
    'One of these pictures is not part of this message.': 'إحدى هذه الصور ليست جزءًا من هذه الرسالة.',
    'These pictures belong to different messages.': 'هذه الصور من رسائل مختلفة.',
    'Each picture alone holds only random noise; both together give the message': 'كل صورة وحدها تحمل ضجيجًا عشوائيًا فقط، والصورتان معًا تعطيان الرسالة',
    'Hide and download': 'إخفاء وتنزيل', 'Hide in two pictures': 'إخفاء في صورتين', 'Hiding…': 'جارٍ الإخفاء…',
    'Checking…': 'جارٍ التحقق…', 'Picture too small': 'الصورة صغيرة جدًا',
    'Write the visible text.': 'اكتب النص الظاهر.', 'Write the secret message.': 'اكتب الرسالة السرية.',
    'Enter a password.': 'أدخل كلمة مرور.', 'Cannot reach the server.': 'تعذّر الوصول إلى الخادم.',
    'Choose a picture from the gallery or upload one.': 'اختر صورة من المعرض أو ارفع صورة.',
    'Unknown image type.': 'نوع صورة غير معروف.',
    'Downloaded': 'تم التنزيل', 'Downloaded both halves': 'تم تنزيل النصفين', 'Done': 'تم',
    'From gallery': 'من المعرض', 'Built-in pictures and your own': 'صور جاهزة وصورك الخاصة',
    'From this computer': 'من هذا الجهاز', 'PNG, JPEG, BMP or HEIC': 'PNG أو JPEG أو BMP أو HEIC',
    'Generate with AI': 'إنشاء بالذكاء الاصطناعي', 'A new random picture, or from your description': 'صورة جديدة عشوائية أو من وصفك',
    'Generate a picture': 'إنشاء صورة', 'Generate picture': 'إنشاء الصورة', 'Describe the picture': 'صف الصورة',
    '(optional: leave it empty for a random one)': '(اختياري: اتركه فارغًا لصورة عشوائية)', 'Random idea': 'فكرة عشوائية',
    'How much do you want to hide?': 'كم تريد أن تُخفي؟', 'Picture size': 'حجم الصورة', 'Making your picture…': 'جارٍ إنشاء صورتك…',
    'Choose a picture size.': 'اختر حجم الصورة.', 'Picture ready. Now write your secret.': 'الصورة جاهزة. اكتب سرّك الآن.',
    'Could not load the picture options': 'تعذّر تحميل خيارات الصورة',
    'Made on this server, no AI service set up': 'أُنشئت على هذا الخادم، لا توجد خدمة ذكاء اصطناعي',
    'Nothing leaves this server. The picture is not kept.': 'لا يغادر شيء هذا الخادم. لا تُحفظ الصورة.',
    'Your description is sent to the AI service. The picture is not kept on the server.': 'يُرسل وصفك إلى خدمة الذكاء الاصطناعي. لا تُحفظ الصورة على الخادم.',
    'Could not load the gallery': 'تعذّر تحميل المعرض', 'Hide in this picture': 'أخفِ في هذه الصورة',

    // ---- result panel
    'Hello': 'مرحبًا', 'Download': 'تنزيل', 'Part 1': 'الجزء 1', 'Part 2': 'الجزء 2', 'Copy text': 'نسخ النص',
    'QR code': 'رمز QR', 'Open in Reveal': 'افتح في الكشف', 'Copied': 'تم النسخ',
    'Select the text and press Ctrl+C': 'حدّد النص واضغط Ctrl+C',
    'Compare': 'مقارنة', 'Changes': 'التغييرات', 'Show hidden': 'إظهار المخفي',
    'Original': 'الأصلية', 'With message': 'مع الرسالة', 'Original picture': 'الصورة الأصلية',
    'Compare original and result': 'قارن الأصل بالنتيجة', 'Slide between the original and the result': 'اسحب بين الأصل والنتيجة',
    'Light up every value that changed': 'أضئ كل قيمة تغيّرت',
    'Show the invisible characters': 'أظهر الأحرف غير المرئية',
    'Drag across the picture': 'اسحب عبر الصورة', 'None found': 'لم يُعثر على شيء',
    'Image still loading': 'الصورة ما زالت تُحمَّل', 'Picture still loading': 'الصورة ما زالت تُحمَّل',
    'Cannot compare: the picture was turned when it was loaded': 'تعذّرت المقارنة: تم تدوير الصورة عند تحميلها',
    'Identical': 'مطابقة', 'picture quality (PSNR)': 'جودة الصورة (PSNR)',
    'of colour values changed': 'من قيم الألوان تغيّرت', 'of colour values changed (each by 1)': 'من قيم الألوان تغيّرت (كلٌّ بمقدار 1)',
    "of the picture's space used": 'من مساحة الصورة مستخدمة', 'Unchanged': 'دون تغيير', 'visible text': 'النص الظاهر',
    'invisible characters added': 'حرفًا غير مرئي أُضيف', '2 halves': 'نصفان', 'each one alone is random noise': 'كل نصف وحده ضجيج عشوائي',
    'Looks identical to the original. Above 40 dB the eye cannot see a difference.': 'تبدو مطابقة للأصل. فوق 40 dB لا تستطيع العين رؤية أي فرق.',
    'Looks exactly like the sentence you wrote.': 'تبدو تمامًا مثل الجملة التي كتبتها.',
    'Scan on a phone': 'امسح بالهاتف', 'Scan it, copy the text, and paste it into Reveal.': 'امسحه، وانسخ النص، والصقه في صفحة الكشف.',
    'QR code of the text with the hidden message': 'رمز QR للنص الذي يحمل الرسالة المخفية',
    'This text is too long for a QR code. Use a shorter message or cover.': 'هذا النص أطول من أن يتسع له رمز QR. استخدم رسالة أو نصًا أقصر.',
    'Nothing to put in the QR code.': 'لا يوجد ما يوضع في رمز QR.',

    // ---- tips
    'Share pictures as files, not photos: apps that shrink photos erase the hidden message.': 'شارك الصور كملفات لا كصور: التطبيقات التي تصغّر الصور تمحو الرسالة المخفية.',
    'Share the password another way, like a phone call.': 'شارك كلمة المرور بطريقة أخرى، كمكالمة هاتفية.',
    'PNG holds the most. JPEG holds less but survives a re-save.': 'PNG يتسع لأكثر. JPEG يتسع لأقل لكنه يصمد عند إعادة الحفظ.',
    'Text mode hides your secret in invisible characters inside a normal sentence.': 'وضع النص يخفي سرّك في أحرف غير مرئية داخل جملة عادية.',
    'Add your own pictures in Gallery to use them again and again.': 'أضف صورك الخاصة في المعرض لاستخدامها مرارًا.',

    // ---- reveal
    'Upload or drop the picture': 'ارفع الصورة أو أفلتها هنا', 'Paste the text': 'الصق النص',
    'Password (if it has one)': 'كلمة المرور (إن وُجدت)', 'Revealing…': 'جارٍ الكشف…',
    'Add the other half': 'أضف النصف الآخر', 'Other half': 'النصف الآخر', 'Remove': 'إزالة',
    'Choose a picture first.': 'اختر صورة أولًا.', 'Paste the text first.': 'الصق النص أولًا.', 'Paste the text first': 'الصق النص أولًا',
    'That file is not an image we can read.': 'هذا الملف ليس صورة يمكننا قراءتها.',
    'The other half is not an image we can read.': 'النصف الآخر ليس صورة يمكننا قراءتها.',
    'This picture holds half of a split message. Add the other half.': 'تحمل هذه الصورة نصف رسالة مقسّمة. أضف النصف الآخر.',
    'These two halves belong to different messages.': 'هذان النصفان من رسالتين مختلفتين.',
    'That is the same half twice. Add the other half.': 'هذا النصف نفسه مرتين. أضف النصف الآخر.',
    'Both pictures must be halves of a split message.': 'يجب أن تكون الصورتان نصفَي رسالة مقسّمة.',
    'This message needs its password.': 'هذه الرسالة تحتاج إلى كلمة مرورها.',
    'This message is protected. Enter the password to reveal it.': 'هذه الرسالة محمية. أدخل كلمة المرور لكشفها.',
    'Wrong password or image damaged; authentication failed.': 'كلمة المرور خاطئة أو الصورة تالفة، فشل التحقق.',
    'Wrong password, or the text was changed after the message was hidden.': 'كلمة المرور خاطئة، أو تغيّر النص بعد إخفاء الرسالة.',
    'No hidden message found in this text.': 'لم يُعثر على رسالة مخفية في هذا النص.',
    'No readable Image Stego Lab payload; the file may be unsupported or altered.': 'لا توجد رسالة قابلة للقراءة، قد يكون الملف غير مدعوم أو معدَّلًا.',
    'Hidden message is damaged.': 'الرسالة المخفية تالفة.', 'Hidden message is incomplete or corrupted.': 'الرسالة المخفية ناقصة أو تالفة.',
    'Hidden message failed CRC32 check; text was modified.': 'فشل فحص CRC32 للرسالة المخفية، تم تعديل النص.',
    'Image is too small to contain a compatible message.': 'الصورة أصغر من أن تحتوي على رسالة.',
    'This text cannot carry a message safely. Please use a different sentence.': 'لا يمكن لهذا النص حمل رسالة بأمان. استخدم جملة أخرى.',
    'Carrier already contains a hidden message. Use clean text.': 'النص يحتوي على رسالة مخفية مسبقًا. استخدم نصًا نظيفًا.',
    'This image has transparency. Choose PNG to preserve it.': 'لهذه الصورة شفافية. اختر PNG للحفاظ عليها.',
    'That file is too large. Please use an image under 40 MB.': 'الملف كبير جدًا. استخدم صورة أصغر من 40 ميغابايت.',
    'That picture is too large. Use one under 25 megapixels.': 'الصورة كبيرة جدًا. استخدم صورة أقل من 25 ميغابكسل.',
    'JPEG is not available on this server yet. Please choose PNG.': 'JPEG غير متاح على هذا الخادم بعد. اختر PNG.',
    'Something went wrong on the server. Please try again.': 'حدث خطأ في الخادم. حاول مرة أخرى.',
    'Server error.': 'خطأ في الخادم.', 'File too large (max 40 MB).': 'الملف كبير جدًا (الحد 40 ميغابايت).', 'Not found.': 'غير موجود.',

    // ---- gallery
    'Add picture': 'إضافة صورة', 'Add a picture to your gallery': 'أضف صورة إلى معرضك', 'Removed': 'تمت الإزالة',
    'Remove from my gallery': 'إزالة من معرضي', 'Only pictures you added can be removed.': 'يمكن إزالة الصور التي أضفتها فقط.',
    'Beach walk': 'نزهة على الشاطئ', 'Mother and daughter': 'أم وابنتها', 'Puppy': 'جرو', 'Fjord': 'مضيق بحري',
    'Tulips': 'زهور التوليب', 'Fawn': 'غزال صغير', 'Pug': 'كلب بَغ', 'Strawberries': 'فراولة',
    'Friend and dog': 'صديق وكلبه', 'Castle trip': 'رحلة إلى القلعة',

    // ---- learn (Member 3's steps at the top)
    'Pick a picture, or choose': 'اختر صورة، أو اختر',
    'to hide inside a sentence. Write the secret and, if you want, add a password.': 'للإخفاء داخل جملة. اكتب السر، وأضف كلمة مرور إن أردت.',
    'Save the picture, or copy the text. It looks completely ordinary.': 'احفظ الصورة أو انسخ النص. يبدو عاديًا تمامًا.',
    'Upload the picture or paste the text in': 'ارفع الصورة أو الصق النص في',
    'and enter the password if it has one.': 'وأدخل كلمة المرور إن وُجدت.',
    'Start hiding': 'ابدأ الإخفاء', 'How it hides': 'كيف يتم الإخفاء',

    // ---- settings
    'Profile': 'الملف الشخصي', 'Appearance': 'المظهر', 'Security': 'الأمان', 'Privacy': 'الخصوصية', 'About': 'حول',
    'Save': 'حفظ', 'Saved': 'تم الحفظ', 'Update': 'تحديث', 'Current': 'الحالية', 'New': 'الجديدة',
    'Password updated': 'تم تحديث كلمة المرور', 'Picture updated': 'تم تحديث الصورة', 'Fill in both fields.': 'املأ الحقلين.',
    'Your current password is wrong.': 'كلمة مرورك الحالية خاطئة.', 'Wrong password.': 'كلمة المرور خاطئة.',
    'Theme': 'السمة', 'System': 'النظام', 'Light': 'فاتح', 'Dark': 'داكن', 'Colour': 'اللون', 'Language': 'اللغة',
    'Navy': 'كحلي', 'Light blue': 'أزرق فاتح', 'Red': 'أحمر', 'Green': 'أخضر', 'Purple': 'بنفسجي', 'Unknown colour.': 'لون غير معروف.',
    'Always': 'دائمًا', 'You are signed out every time you leave or reload': 'يتم تسجيل خروجك في كل مرة تغادر فيها أو تعيد التحميل',
    'Your data': 'بياناتك', 'Download my data': 'تنزيل بياناتي', 'Delete account': 'حذف الحساب', 'Delete my account': 'حذف حسابي',
    'Removes your pictures, history and profile. Cannot be undone.': 'يحذف صورك وسجلك وملفك الشخصي. لا يمكن التراجع عن ذلك.',
    'Your password': 'كلمة مرورك', 'Enter your password.': 'أدخل كلمة مرورك.', 'Account deleted': 'تم حذف الحساب',
    'Member since': 'عضو منذ', 'My pictures': 'صوري', 'Cancel': 'إلغاء', 'Adjust picture': 'ضبط الصورة',
    'Zoom': 'تكبير', 'Zoom in': 'تكبير', 'Zoom out': 'تصغير',
    'Pictures and text are made on the spot and handed straight to you.': 'تُصنع الصور والنصوص فورًا وتُسلَّم إليك مباشرة.',
    'Nothing you hide or reveal is saved': 'لا يُحفظ أي شيء تخفيه أو تكشفه',
    ', and your password is used only for that moment.': '، وتُستخدم كلمة مرورك في تلك اللحظة فقط.',

    // ---- added 2026-12-01: sign-up notes, automatic recipient protection, AI pictures, server messages
    'Testing': 'الاختبار', 'Language': 'اللغة',
    'Accounts live on the computer (or Codespace) that runs this website. An account made on someone else\'s copy does not exist here, so create it here once.':
      'تُحفظ الحسابات على الجهاز (أو Codespace) الذي يشغّل هذا الموقع. الحساب المُنشأ على نسخة شخص آخر غير موجود هنا، فأنشئه هنا مرة واحدة.',
    'We\'ll email a 6-digit verification code to confirm you own this address.': 'سنرسل إلى بريدك رمز تحقق من 6 أرقام لنتأكد أنك صاحب هذا العنوان.',
    'Account verification requires SMTP setup by the website owner before registration works.': 'يتطلب تأكيد الحسابات أن يُعدّ صاحب الموقع خدمة SMTP قبل أن يعمل التسجيل.',
    'Local testing only: verification codes appear in the server terminal, NOT in email.': 'للاختبار المحلي فقط: تظهر رموز التحقق في نافذة الخادم، وليس في البريد.',
    'Enter the 6-digit code for': 'أدخل الرمز المكوّن من 6 أرقام المرسل إلى',
    'A verification code was sent to your email.': 'أُرسل رمز تحقق إلى بريدك.', 'New verification code emailed.': 'أُرسل رمز تحقق جديد إلى بريدك.',
    'LOCAL TEST ONLY: code was printed in the server terminal, not emailed.': 'للاختبار المحلي فقط: طُبع الرمز في نافذة الخادم ولم يُرسل بالبريد.',
    'LOCAL TEST ONLY: new code printed in the terminal.': 'للاختبار المحلي فقط: طُبع الرمز الجديد في نافذة الخادم.',
    'Signing in…': 'جارٍ تسجيل الدخول…', 'Please verify your email and sign in.': 'يرجى تأكيد بريدك ثم تسجيل الدخول.',
    'Too many codes were requested from this connection. Try again in a few minutes.': 'طُلبت رموز كثيرة من هذا الاتصال. حاول مجددًا بعد بضع دقائق.',
    'Email delivery is not configured. Ask the website owner to set up SMTP before registering.': 'إرسال البريد غير مُعدّ. اطلب من صاحب الموقع إعداد SMTP قبل التسجيل.',
    'Email verification is enabled, but no email-sending account is configured. Ask the website owner to set up SMTP.': 'تأكيد البريد مفعّل، لكن لا يوجد حساب مُعدّ لإرسال البريد. اطلب من صاحب الموقع إعداد SMTP.',
    'Delete your account and everything in it? This cannot be undone.': 'حذف حسابك وكل ما فيه؟ لا يمكن التراجع عن ذلك.',

    'Text limit: 65,535 UTF-8 bytes. Invisible characters add length to the output; use short secrets for messaging apps.':
      'الحد الأقصى للنص 65,535 بايت UTF-8. الأحرف غير المرئية تزيد طول الناتج، فاستخدم رسائل سرية قصيرة لتطبيقات المراسلة.',
    'Select a carrier first': 'اختر الحامل أولًا', 'Enter visible text first': 'اكتب النص الظاهر أولًا',
    'Automatic recipient protection': 'حماية تلقائية للمستلم',
    'To another registered Stego Studio account — no shared password needed.': 'إلى حساب آخر مسجَّل في ستيغو ستوديو، دون الحاجة إلى كلمة مرور مشتركة.',
    'Receiver\'s registered email': 'البريد المسجَّل للمستلم',
    'Works with one or several pictures (split or spread) and with text. Send the receiver all the pictures.': 'يعمل مع صورة واحدة أو عدة صور (مقسّمة أو موزّعة) ومع النص. أرسل إلى المستلم كل الصور.',
    'Manual password protection': 'حماية بكلمة مرور يدوية',
    'For automatic recipient protection, paste the received text or upload the original image and leave the password blank.':
      'للحماية التلقائية للمستلم، الصق النص الذي وصلك أو ارفع الصورة الأصلية واترك كلمة المرور فارغة.',
    'Manual password (leave blank for automatic)': 'كلمة مرور يدوية (اتركها فارغة للوضع التلقائي)',
    'Paste a text, for example one copied from Hide': 'الصق نصًا، مثلًا نصًا نسخته من الإخفاء',
    'Enter the receiver’s registered email.': 'أدخل البريد المسجَّل للمستلم.',
    'Automatic sending supports one image at a time. Turn off Split / extra images.': 'الإرسال التلقائي يدعم صورة واحدة في كل مرة. أوقف التقسيم أو الصور الإضافية.',
    'Wait for a valid capacity estimate.': 'انتظر حتى يُحسب تقدير صالح للسعة.', 'Secret exceeds the available capacity.': 'الرسالة السرية أكبر من السعة المتاحة.',
    'Automatic delivery cannot be combined with manual password settings.': 'لا يمكن الجمع بين التسليم التلقائي وإعدادات كلمة المرور اليدوية.',
    'Automatic delivery currently supports one image or text, not split/spread images.': 'التسليم التلقائي يدعم حاليًا صورة واحدة أو نصًا واحدًا، وليس الصور المقسّمة أو الموزّعة.',
    'Choose an existing verified receiver email. They must finish registration first.': 'اختر بريد مستلم موجود ومؤكَّد. يجب أن يُكمل تسجيله أولًا.',
    'Automatic external key limit reached. Use manual password mode.': 'بلغت الحد الأقصى للمفاتيح التلقائية. استخدم كلمة مرور يدوية.',
    'Receiver inbox is full. Ask them to delete old messages.': 'صندوق المستلم ممتلئ. اطلب منه حذف رسائل قديمة.',
    'Image is too large for automatic delivery (12 MB). Use password mode or a smaller image.': 'الصورة أكبر من حد التسليم التلقائي (12 ميغابايت). استخدم كلمة مرور أو صورة أصغر.',
    'Stored automatic key cannot be unlocked. Check server key backup.': 'تعذّر فتح المفتاح التلقائي المحفوظ. تحقّق من النسخة الاحتياطية لمفتاح الخادم.',
    'Message not found or you are not the receiver.': 'الرسالة غير موجودة أو لست المستلم.', 'Choose text or image.': 'اختر نصًا أو صورة.',
    'Too many pictures.': 'صور كثيرة جدًا.', 'Choose a picture.': 'اختر صورة.',

    'Capacity unavailable': 'السعة غير متاحة', 'JPEG · WhatsApp-safe': 'JPEG · آمن لواتساب', 'PNG / BMP': 'PNG / BMP',
    'PNG holds the most. JPEG · WhatsApp-safe holds less but survives WhatsApp and other apps that re-compress photos.':
      'تتسع PNG لأكبر قدر. أما JPEG · آمن لواتساب فتتسع لأقل، لكن الرسالة تنجو من واتساب والتطبيقات التي تعيد ضغط الصور.',
    'Nothing to compare.': 'لا يوجد ما يُقارن.', 'Too many comparisons. Try again in a few minutes.': 'مقارنات كثيرة. حاول مجددًا بعد بضع دقائق.',
    'Cannot compare pixel by pixel: the picture was resized (WhatsApp-safe mode) or turned': 'لا يمكن المقارنة بكسلًا ببكسل: تغيّر حجم الصورة (وضع «آمن لواتساب») أو دُوّرت',
    'Cannot compare pixel by pixel: the picture was resized (WhatsApp-safe mode) or turned.': 'لا يمكن المقارنة بكسلًا ببكسل: تغيّر حجم الصورة (وضع «آمن لواتساب») أو دُوّرت.',
    'That picture does not look like a result made from this gallery picture.': 'لا يبدو أن هذه الصورة ناتجة عن صورة المعرض هذه.',
    'failed': 'فشل',

    // AI pictures (sizes and amounts come from Member 3/imagegen.py)
    'e.g. a quiet harbour at dawn, soft watercolour': 'مثلًا: ميناء هادئ عند الفجر، بألوان مائية ناعمة',
    'Small': 'صغيرة', 'Standard': 'عادية', 'Large': 'كبيرة', 'Wide': 'عريضة', 'Square': 'مربعة',
    'A short note': 'ملاحظة قصيرة', 'A few paragraphs': 'بضع فقرات', 'A long text': 'نص طويل', 'A big document': 'مستند كبير', 'As much as possible': 'أكبر قدر ممكن',
    'Made on this server, no AI service set up': 'صُنعت على هذا الخادم، دون خدمة ذكاء اصطناعي',
    'Choose how much you want to hide.': 'اختر مقدار ما تريد إخفاءه.',
    'You made a lot of pictures in a short time. Try again in a few minutes.': 'أنشأت صورًا كثيرة في وقت قصير. حاول مجددًا بعد بضع دقائق.',
    'Could not load the picture options': 'تعذّر تحميل خيارات الصورة',
    'The image service sent something too large.': 'أرسلت خدمة الصور ملفًا كبيرًا جدًا.', 'The image service did not return a picture.': 'لم تُرجع خدمة الصور أي صورة.',
    'The image service sent a picture that is too large.': 'أرسلت خدمة الصور صورة كبيرة جدًا.', 'The image service did not return a readable picture.': 'لم تُرجع خدمة الصور صورة قابلة للقراءة.',
    'Holds up to': 'تتسع حتى', 'as PNG, or': 'بصيغة PNG، أو', 'as WhatsApp-safe JPEG (with a password).': 'بصيغة JPEG الآمنة لواتساب (مع كلمة مرور).',
    'Safe to send as a normal WhatsApp photo or on other chat apps. Small messages only.': 'آمنة للإرسال كصورة عادية على واتساب أو تطبيقات الدردشة الأخرى. للرسائل الصغيرة فقط.',
  };

  const N = (s) => s;   // numbers stay as written
  const PATTERNS = [
    [/^Good (morning|afternoon|evening), (.+)$/, (m) => `${m[1] === 'morning' ? 'صباح الخير' : 'مساء الخير'}، ${m[2]}`],
    [/^([\d,]+) \/ ([\d,]+) characters$/, (m) => `${N(m[1])} / ${N(m[2])} بايت`],
    [/^Too many wrong passwords\. Try again in (\d+) minutes?\.$/, (m) => `محاولات خاطئة كثيرة. حاول مجددًا بعد ${m[1]} دقيقة.`],
    [/^Use a (new )?password of at least (\d+) characters\.$/, (m) => `استخدم كلمة مرور ${m[1] ? 'جديدة ' : ''}من ${m[2]} أحرف على الأقل.`],
    [/^A code was just sent\. Wait (\d+) seconds before asking for another\.$/, (m) => `أُرسل رمز للتو. انتظر ${m[1]} ثانية قبل طلب رمز آخر.`],
    [/^Your gallery is full \((\d+) pictures\)\. Remove one first\.$/, (m) => `معرضك ممتلئ (${m[1]} صورة). احذف واحدة أولًا.`],
    [/^([\d,]+) invisible characters · ([\d,]+) bytes$/, (m) => `${m[1]} حرفًا غير مرئي · ${m[2]} بايت`],
    [/^([\d,]+) invisible characters$/, (m) => `${m[1]} حرفًا غير مرئي`],
    [/^([\d,]+) of ([\d,]+) pixels changed \((.+)\)$/, (m) => `تغيّر ${m[1]} من ${m[2]} بكسل (${m[3]})`],
    [/^Added "(.+)"$/, (m) => `أُضيفت "${m[1]}"`],
    [/^([\d,]+) \/ ([\d,]+) characters · (\d+) pictures$/, (m) => `${m[1]} / ${m[2]} بايت · ${m[3]} صور`],
    [/^Picture (\d+) has no hidden message from this site\.$/, (m) => `الصورة ${m[1]} لا تحمل رسالة مخفية من هذا الموقع.`],
    [/^Picture (\d+)$/, (m) => `الصورة ${m[1]}`],
    [/^Download part (\d+)$/, (m) => `تنزيل الجزء ${m[1]}`],
    [/^Part (\d+)$/, (m) => `الجزء ${m[1]}`],
    [/^(\d+) pictures$/, (m) => `${m[1]} صور`],
    [/^Downloaded (\d+) pictures$/, (m) => `تم تنزيل ${m[1]} صور`],
    [/^Up to (\d+) pictures$/, (m) => `حتى ${m[1]} صور`],
    [/^This message is spread over (\d+) pictures\. Add the others\.$/, (m) => `هذه الرسالة موزّعة على ${m[1]} صور. أضف البقية.`],
    [/^This message is spread over (\d+) pictures\. Add pictures? ([\d, ]+(?: and \d+)?) of (\d+)\.$/, (m) => `هذه الرسالة موزّعة على ${m[1]} صور. أضف ${/and|,/.test(m[2]) ? 'الصور' : 'الصورة'} ${m[2].replace(' and ', ' و')} من ${m[3]}.`],
    [/^✓ (.+)$/, (m) => `✓ ${AR[m[1]] || m[1]}`],
    [/^(\d[\d,]*) invisible characters$/, (m) => `${m[1]} حرفًا غير مرئي`],
    [/^Remove "(.+)" from your gallery\?$/, (m) => `إزالة "${m[1]}" من معرضك؟`],
    [/^(\d[\d,.]*) (bytes|KB)$/, (m) => `${m[1]} ${m[2] === 'KB' ? 'كيلوبايت' : 'بايت'}`],
    [/^holds up to (\d[\d,.]*) (bytes|KB)$/, (m) => `تتسع حتى ${m[1]} ${m[2] === 'KB' ? 'كيلوبايت' : 'بايت'}`],
    [/^(.+) \(up to (\d[\d,.]*) (bytes|KB)\)$/, (m) => `${AR[m[1]] || m[1]} (حتى ${m[2]} ${m[3] === 'KB' ? 'كيلوبايت' : 'بايت'})`],
    [/^PNG ([\d,]+) bytes( · WhatsApp-safe JPEG ([\d,]+) bytes)?$/, (m) => `PNG ${m[1]} بايت` + (m[2] ? ` · JPEG آمن لواتساب ${m[3]} بايت` : '')],
    [/^(.+) · PNG ([\d,]+) bytes( · WhatsApp-safe JPEG ([\d,]+) bytes)?$/, (m) => `${m[1]} · PNG ${m[2]} بايت` + (m[3] ? ` · JPEG آمن لواتساب ${m[4]} بايت` : '')],
    [/^AI service: (.+)$/, (m) => `خدمة الذكاء الاصطناعي: ${m[1]}`],
    [/^The AI is busy\. Try again in about (\d+) seconds\.$/, (m) => `الذكاء الاصطناعي مشغول. حاول مجددًا بعد نحو ${m[1]} ثانية.`],
    [/^Protected for (.+?)\.$/, (m) => `محمية للمستلم ${m[1]}.`],
    [/^Protected for (.+?)\. Send the original result normally; they can reveal it while signed in, without a password\.$/,
      (m) => `محمية للمستلم ${m[1]}. أرسل الناتج الأصلي كالمعتاد؛ يستطيع كشفها وهو مسجّل الدخول دون كلمة مرور.`],
    [/^Safe to send as a normal WhatsApp photo or on other chat apps\. Small messages only; this picture will be reduced to (\d+)×(\d+) so chat apps do not resize it\.$/,
      (m) => `آمنة للإرسال كصورة عادية على واتساب أو تطبيقات الدردشة الأخرى. للرسائل الصغيرة فقط؛ ستُصغَّر هذه الصورة إلى ${m[1]}×${m[2]} كي لا تغيّر تطبيقات الدردشة حجمها.`],
    [/^(PNG|BMP) holds much more, but it must be sent as a file\. WhatsApp turns photos into JPEG and erases the message, so attach it as a Document\.$/,
      (m) => `تتسع ${m[1]} لأكثر بكثير، لكن يجب إرسالها كملف. واتساب يحوّل الصور إلى JPEG فيمحو الرسالة، لذا أرفقها كمستند.`],
    [/^A (.+) picture holds about ([\d,]+) bytes, less than “(.+)” needs\. Choose a bigger size\.$/,
      (m) => `صورة بحجم «${AR[m[1][0].toUpperCase() + m[1].slice(1)] || m[1]}» تتسع لنحو ${m[2]} بايت، أقل مما يحتاجه «${AR[m[3][0].toUpperCase() + m[3].slice(1)] || m[3]}». اختر حجمًا أكبر.`],
    [/^(.+) On the server, run: pip install -r requirements\.txt$/, (m) => `${m[1]} على الخادم، شغّل: pip install -r requirements.txt`],
  ];

  // Never translate what the user typed, a revealed secret, stego text, or names.
  const SKIP = '[data-secret],[data-out-text],[data-r-text],textarea,pre,script,style,[data-me-name],[data-cover-name],' +
               '[data-part2-name],[data-verify-email],.avatar,[translate="no"],code,kbd';
  const ATTRS = ['placeholder', 'title', 'aria-label', 'alt'];
  const original = new WeakMap();          // text node -> English it replaced
  // Whole paragraphs: normalised English text of an element -> Arabic HTML for its inside. Used for
  // long text with <b>, <a> etc. inside, which reads wrongly if each piece is translated alone.
  const BLOCKS = Object.create(null);
  const M3_BLOCKS = {
    'PNG, JPEG or BMP. WhatsApp photos work if they were hidden as WhatsApp-safe.Split or spread message? Choose all its pictures.':
      'PNG أو JPEG أو BMP. تعمل صور واتساب إذا أُخفيت الرسالة بوضع «آمن لواتساب».<br>رسالة مقسّمة أو موزّعة؟ اختر كل صورها.',
    'Download or copy the result and send it normally. The receiver signs in, uploads or pastes it, and leaves the password blank. No key is shared with the carrier.Both users must use the same Stego Studio server. Send "JPEG · WhatsApp-safe" pictures as normal photos; send PNG or BMP only as a file (in WhatsApp, attach it as a Document).':
      'نزّل الناتج أو انسخه وأرسله كالمعتاد. يسجّل المستلم دخوله ويرفعه أو يلصقه ويترك كلمة المرور فارغة. لا يُرفق أي مفتاح مع الحامل.<br>يجب أن يستخدم الطرفان خادم ستيغو ستوديو نفسه. أرسل صور «JPEG · آمن لواتساب» كصور عادية، وأرسل PNG أو BMP كملف فقط (في واتساب أرفقها كمستند).',
    'Upload the original picture or paste the text in Reveal. Leave the password blank for automatic recipient protection or enter the manual password.':
      'ارفع الصورة الأصلية أو الصق النص في <em>كشف</em>. اترك كلمة المرور فارغة للحماية التلقائية للمستلم، أو أدخل كلمة المرور اليدوية.',
    'Manual Hide/Reveal: no message or password is saved. Automatic delivery: the server stores a carrier fingerprint and a protected per-message secret for the receiver; the picture or text itself is never stored. These records last until either account is deleted. This mode trusts the website server and is not end-to-end encryption.':
      '<b>الإخفاء والكشف اليدوي:</b> لا تُحفظ أي رسالة أو كلمة مرور. <b>التسليم التلقائي:</b> يحفظ الخادم بصمة للحامل وسرًّا محميًا خاصًا بكل رسالة للمستلم؛ أما الصورة أو النص نفسه فلا يُحفظ أبدًا. تبقى هذه السجلات حتى يُحذف أحد الحسابين. هذا الوضع يثق بخادم الموقع وليس تشفيرًا من طرف إلى طرف.',
    'PNG / BMP · colour values change by ±1 in busy areas only; matrix embedding alters at most 1 value in 7.':
      '<b>PNG / BMP</b> · تتغيّر قيم الألوان بمقدار ±1 في المناطق المزدحمة فقط؛ والتضمين المصفوفي يغيّر قيمة واحدة على الأكثر من كل 7.',
    'JPEG · WhatsApp-safe · quantization index modulation on the picture\'s DCT coefficients, with error correction. Survives chat apps that re-compress photos; the picture is reduced to at most 1024 px so they do not resize it.':
      '<b>JPEG · آمن لواتساب</b> · تعديل مؤشر التكميم (QIM) على معاملات DCT للصورة، مع تصحيح للأخطاء. تنجو الرسالة من تطبيقات الدردشة التي تعيد ضغط الصور؛ وتُصغَّر الصورة إلى 1024 بكسل على الأكثر كي لا تغيّر تلك التطبيقات حجمها.',
    'Text · zero-width Unicode characters after the first word: 2 bits each, or 1 bit each in Arabic text.':
      '<b>نص</b> · أحرف Unicode عديمة العرض بعد الكلمة الأولى: بتّان لكل حرف، أو بت واحد لكل حرف في النص العربي.',
    'Lock · AES-256-GCM; the key comes from your password through scrypt.':
      '<b>القفل</b> · AES-256-GCM؛ ويُشتق المفتاح من كلمة مرورك عبر scrypt.',
  };
  const INLINE = new Set(['B', 'STRONG', 'I', 'EM', 'A', 'SPAN', 'BR', 'SUB', 'SUP', 'SMALL', 'MARK', 'U', 'ABBR', 'CODE', 'KBD', 'Q', 'S', 'DFN', 'TIME', 'WBR']);
  for (const k in M3_BLOCKS) BLOCKS[k.replace(/\s+/g, ' ').trim()] = M3_BLOCKS[k];
  const swapped = new Set();                // elements whose inside was replaced by a BLOCKS entry
  const norm = (s) => s.replace(/\s+/g, ' ').trim();
  let lang = 'en';
  try { lang = localStorage.getItem('lang') === 'ar' ? 'ar' : 'en'; } catch (e) { /* private mode */ }
  try { const q = new URLSearchParams(location.search).get('lang'); if (q === 'ar' || q === 'en') lang = q; } catch (e) { /* old browser */ }

  function translate(s) {
    const k = norm(s);                   // text written over several lines in a template matches too
    if (!k || !/[A-Za-z]/.test(k)) return null;
    if (Object.prototype.hasOwnProperty.call(AR, k)) return AR[k];
    for (const [re, fn] of PATTERNS) { const m = k.match(re); if (m) return fn(m); }
    return null;
  }
  function doText(n) {
    const p = n.parentElement;
    if (!p || p.closest(SKIP)) return;
    const v = n.nodeValue, a = translate(v);
    if (a == null) return;
    const nv = v.match(/^\s*/)[0] + a + v.match(/\s*$/)[0];
    if (nv === v) return;
    original.set(n, v); n.nodeValue = nv;
  }
  function onlyInline(el) {
    for (const c of el.children) if (!INLINE.has(c.tagName) || !onlyInline(c)) return false;
    return true;
  }
  // The element's text as it was in English, even if some of its words were already swapped one by one.
  function englishText(el) {
    let s = '';
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) s += original.has(n) ? original.get(n) : n.nodeValue;
    return s;
  }
  function doBlock(el) {
    if (swapped.has(el) && el.innerHTML === el.__arHtml) return;   // already Arabic (the app may since have redrawn it)
    if (el.textContent.length > 4000) return;                       // whole sections are never one entry
    const ar = BLOCKS[norm(englishText(el))];
    if (ar == null || !onlyInline(el)) return;
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);   // undo single-word swaps, so English comes back whole
    for (let n = w.nextNode(); n; n = w.nextNode()) if (original.has(n)) { n.nodeValue = original.get(n); original.delete(n); }
    el.__enHtml = el.innerHTML; el.innerHTML = ar; el.__arHtml = el.innerHTML; swapped.add(el);
  }
  function doEl(el) {
    if (el.closest(SKIP) && !el.matches('textarea,[data-r-text]')) return;   // a textarea's placeholder is fine
    doBlock(el);
    for (const at of ATTRS) {
      const v = el.getAttribute(at);
      if (!v) continue;
      const a = translate(v);
      if (a == null || a === v) continue;
      (el.__en || (el.__en = {}))[at] = v;
      el.setAttribute(at, a);
    }
  }
  function apply(root) {
    if (lang !== 'ar') return;
    if (root.nodeType === 3) return doText(root);
    if (root.nodeType !== 1) return;
    doEl(root);
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    for (let n = w.nextNode(); n; n = w.nextNode()) n.nodeType === 3 ? doText(n) : doEl(n);
  }
  function restore() {
    for (const el of swapped) if (el.__enHtml != null && el.innerHTML === el.__arHtml) el.innerHTML = el.__enHtml;
    swapped.clear();
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      if (n.nodeType === 3) { if (original.has(n)) { n.nodeValue = original.get(n); original.delete(n); } }
      else if (n.__en) { for (const at in n.__en) n.setAttribute(at, n.__en[at]); n.__en = null; }
    }
  }

  const observer = new MutationObserver((muts) => {
    if (lang !== 'ar') return;
    for (const m of muts) {
      if (m.type === 'characterData') { if (m.target.parentElement) doEl(m.target.parentElement); if (m.target.isConnected) doText(m.target); }
      else if (m.type === 'attributes') doEl(m.target);
      else { if (m.target.nodeType === 1) doEl(m.target); m.addedNodes.forEach(n => n.isConnected && apply(n)); }
    }
  });

  function paintSwitches() {
    document.querySelectorAll('[data-lang]').forEach(b => b.classList.toggle('active', b.dataset.lang === lang));
    document.querySelectorAll('[data-lang-toggle]').forEach(b => { b.textContent = lang === 'ar' ? 'English' : 'العربية'; });
  }
  function setLang(l) {
    lang = l === 'ar' ? 'ar' : 'en';
    try { localStorage.setItem('lang', lang); } catch (e) { /* private mode */ }
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
    document.querySelectorAll('.m4[dir], .m5[dir]').forEach(el => { el.dir = document.documentElement.dir; });
    if (lang === 'ar') apply(document.body); else restore();
    paintSwitches();
    document.dispatchEvent(new CustomEvent('langchange', { detail: lang }));
  }

  document.addEventListener('click', (e) => {
    const t = e.target.closest('[data-lang-toggle]');
    if (t) return setLang(lang === 'ar' ? 'en' : 'ar');
    const b = e.target.closest('[data-lang]');
    if (b) setLang(b.dataset.lang);
  });

  observer.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  setLang(lang);
  /* More translations, kept by each member in their own folder (Member 4/static/member4-ar.js, ...):
       i18n.add({ 'English text': 'نص عربي' },                       // whole text of a text node or label
                { 'Whole paragraph, with bold words.': '<b>...</b>' },  // BLOCKS: whole inside of an element
                [[/^Part (\d+) of (\d+)$/, (m) => `...`]]);          // PATTERNS for text with numbers */
  function add(words, blocks, patterns) {
    Object.assign(AR, words || {});
    for (const k in (blocks || {})) BLOCKS[norm(k)] = blocks[k];
    if (patterns) PATTERNS.push(...patterns);
    if (lang === 'ar') apply(document.body);
  }
  window.i18n = { setLang, add, get lang() { return lang; }, t: (s) => (lang === 'ar' ? translate(s) ?? s : s) };
})();
