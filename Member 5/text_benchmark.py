"""Text-steganalysis benchmark: how often do the text detectors catch a hidden message, and how often
do they raise a false alarm on normal writing?

detect.check_text is the text half of the Testing tab's "Can it be detected?" panel. It runs five
blind detectors (invisible characters, spaces and tabs at line ends, look-alike letters, unusual
spaces, tag characters and stray variation selectors) and one format check (Member 2's TS / TL or
DS / DL packet), and detect.wipe_text is the censor that removes all of these channels. Until now both
were checked on about twenty hand-picked examples (tests/test_detect.py). A detector is only useful if it
also stays quiet on normal text, and normal text in many languages legitimately contains invisible
characters: Persian needs U+200C inside words, Indic scripts use U+200D and U+200C in conjuncts,
emoji families are glued with U+200D, Japanese names carry ideographic variation selectors, French
puts no-break spaces before ! ? ; :, and e-mails and code have spaces at the ends of lines. So this
script measures both sides on a corpus built locally (nothing is downloaded).

Clean corpus, nothing hidden in any text: 268 texts in 23 categories written for this benchmark, and
249 texts in 3 categories taken from the team's own files. The two groups are reported apart and never
pooled into one rate: the team's files contain almost none of the special characters, so mixing them in
would halve the false-alarm rate. Written for this benchmark (short, realistic messages, e-mails, posts
and documents):
  English prose (20)                          everyday messages and notices
  Arabic (14)                                 sentences with diacritics, tatweel, a Quran citation with U+06DD
  Persian, with ZWNJ (12)                     U+200C inside words (mi-khaham, ketab-ha)
  Hindi and other Indic (16)                  Hindi, Marathi, Bengali, Malayalam, Sinhala, Tamil, Telugu, ...,
                                              conjuncts written with U+200D / U+200C after a virama, and the
                                              Bengali ra-phala written with a joiner before the virama
  Chinese and Japanese (16)                   ideographic variation selectors (U+E0100...), a standardised
                                              variant (U+FE00), and the ideographic space U+3000 that starts
                                              Japanese paragraphs and separates family and given names
  Korean (8), Russian (10), Greek (8), Hebrew (6), Turkish (8), Spanish (8)
  Thai and Khmer, with zero-width spaces (8)  U+200B between words, as Khmer is usually typed and as some
                                              Thai web pages carry it for line breaking; two Thai texts have none
  Right-to-left with direction marks (6)      Hebrew and Arabic with U+200E / U+200F around numbers or at the start
  French, with no-break spaces (15)           U+00A0 / U+202F before ! ? ; : and inside guillemets, and also
                                              after "Mme", in "10 h" and "p. 12" (typeset French)
  German (9)                                  including "z. B." with a narrow no-break space
  Emoji and social media (43)                 ZWJ families, skin tones, flags (regional indicators and the
                                              England, Scotland and Wales tag sequences), keycaps, text and
                                              emoji variation selectors, rainbow, trans and pirate flags, and
                                              newer ZWJ sequences (mending heart, eye in speech bubble, head
                                              shaking, person running facing right)
  Windows line breaks, CRLF (8)               letters, lists and CSV rows with CR LF
  E-mails (10)                                the "-- " signature line and format=flowed soft line breaks
                                              (a space at the end of every wrapped line, RFC 3676)
  Code (10)                                   Python, Go, SQL, YAML, a Makefile, HTML, TSV; some with
                                              indented blank lines, a trailing tab or trailing spaces
  Markdown, hand-written (8)                  lists, tables, fences, two-space hard line breaks
  Numbers with thin spaces (9)                SI-style thousands separators (U+2009), phone numbers
  Science with Greek letters (7)              alpha-v-beta-3 integrins, alpha-synuclein, neutrinos, micrometres
  Copied from web pages and word processors (9)
                                              a byte-order mark at the start of a file, soft hyphens, no-break
                                              spaces (&nbsp;) in English, word joiners, a zero-width space in a
                                              long web address, the Arabic letter mark around a number
Taken from the team's files (the counts are those of the run saved in results/; they change whenever a
teammate edits these files, so the clean table gives each source with a fingerprint of its contents):
  Arabic: website interface, i18n.js (77)     every Arabic string of 25+ characters in Member 3/static/i18n.js
  Markdown: team README files (77)            paragraphs of 60+ characters of the README files of the
                                              repository and of Members 1 to 4
  Markdown: Member 2's research notes (95)    paragraphs of Member 2/Research.md
tests/test_text_benchmark.py checks the hand-written counts. Some hard cases (the rainbow flag, the heart
on fire, the Sinhala "Sri", Persian ZWNJ) are exactly the cases detect.py was written to accept, so their
silence partly re-tests known exceptions; the newer emoji sequences and the web and Thai texts were not
in detect.py's own tests.

Stego corpus: messages of 1, 4, 16 and 64 random bytes (ASCII letters and spaces, so the "very short"
case is one letter) hidden in clean covers from the corpus. A cover is used only if its own text is
clean for every blind detector, so that any flag comes from the hidden data. Methods that need room
(one bit per letter or per space) get a cover of several texts of the same pool joined by blank
lines, like a longer e-mail or document.
  (a) Team's zero-width method  Member 2's text_stega.hide: invisible characters spread over the
                                spaces of the cover (tags DS and DL; covers with joiners of their own
                                still get one block after the first space, tags TS and TL), 2 bits
                                per character (English covers) or 1 bit per character (Arabic
                                covers), with and without a password (AES-GCM).
                                6 covers for each language, password and length: 96 texts.
  (b) SNOW whitespace           in the style of SNOW (Kwan, "The SNOW home page", 1998): a tab marks
                                the start, then every 3 bits are 0 to 7 spaces and a tab, appended to
                                line ends while the line stays shorter than 80 columns; when the cover
                                runs out, lines of whitespace only are added at the end.
                                So in a cover whose lines are all 80 columns or longer (one
                                paragraph per line) everything lands after the last visible
                                character; the tables give the two cases apart.
  (c) Homoglyphs                each letter that has a Cyrillic look-alike (a c e i j o p s x y and
                                A B C E H I J K M O P S T X Y) carries one bit: 1 = Cyrillic
                                (Rizzo, Bertini and Montesi, "Content-preserving text watermarking
                                through Unicode homoglyph substitution", IDEAS 2016).
  (d) Zero-width per word gap   after every space one zero-width character, U+200B for 0 and U+200C
                                for 1: a simple form of the zero-width schemes of the literature,
                                such as AITSteg (Taleby Ahvanooey et al., IEEE Access, 2018).
  (e) Tag characters            the message spelled in invisible Unicode tag characters (U+E0020 to
                                U+E007E), "ASCII smuggling" (Goodside; Rehberger, 2024). Unicode's
                                recommended emoji use tags only in the England, Scotland and Wales
                                flags (UTS #51, RGI tag sequences).
  (f) Variation selectors       one variation selector per byte (U+FE00-FE0F for 0-15, U+E0100-E01EF
                                for 16-255) after one base character (Butler, "Smuggling arbitrary
                                data through an emoji", 2025): after the last emoji of the cover if it
                                has one, otherwise after the first letter.
  (g) Unusual spaces            every space carries 2 bits: 00 = normal space, 01 = U+2004, 10 = U+2005,
                                11 = U+2006, in the spirit of UniSpaCh (Por, Wong and Chee, "UniSpaCh: a
                                text-based data hiding method using Unicode space characters", Journal
                                of Systems and Software, 2012).
  (h) Joiners in Arabic words   between two Arabic or Persian letters that are joined anyway, a
                                zero-width joiner (U+200D) for 1 and nothing for 0, so nothing changes on
                                screen (lam before alef is skipped: it is a ligature). In the spirit of
                                the pseudo-connection character of Shirali-Shahreza and Shirali-Shahreza,
                                "Steganography in Persian and Arabic Unicode texts using pseudo-space
                                and pseudo-connection characters", Journal of Theoretical and Applied
                                Information Technology, 2008. It is aimed at detect.py's exception list:
                                a joiner between two letters of a joining script counts as spelling.
Methods (b), (c), (d), (g) and (h) hide a 1-byte length before the message, so their 1-byte message is 16
hidden bits; (e) and (f) hide 8. 15 covers per method and length: 60 texts each, 516 stego texts in all.
Every stego text is read back before it is measured. A pool smaller than the covers it must give is
reused (the methods table says how many distinct clean texts each method used).

What is measured, for every text:
  likely               at least one blind detector gives a strong sign ("Hidden data is likely")
  possible or likely   at least one blind detector gives a weak or strong sign
  found                the format check recognises Member 2's packet (a certainty, not a statistic)
and which detector gave each sign. On clean texts these are false alarms, given per category with a
95% upper bound (Wilson, "Probable inference, the law of succession, and statistical inference",
Journal of the American Statistical Association, 1927), because 0 false alarms in 8 texts proves
little. The categories are chosen strata, not a random sample of real texts, so the summary rows (the
hand-written texts, the team's files, the mean over the categories) get no bound. After
detect.wipe_text: the share of stego texts whose message is gone (the team's reveal, or the method's own
reader, fails or returns something else) or partly left, and the share of clean texts left exactly
unchanged (the censor's collateral damage; every change is listed). The detectors have no trained
parameters: their thresholds were set in detect.py before this benchmark and nothing is tuned on this
corpus.

Length matters: the strong thresholds of check_text count signs (8 odd spaces, 3 lines with trailing
whitespace, 2 mixed words, 16 invisible characters), so a long clean document raises more alarms than a
short one. Clean texts are measured one by one (most are short), while covers that need room are several
texts joined. So the tables give the median length of both, and a second test joins each hand-written
category into one document.

Run from the "Member 5" folder:
    python text_benchmark.py
Tables and a chart are saved in the "results" folder (a few seconds).
"""
from __future__ import annotations

import difflib
import hashlib
import math
import re
import statistics
import unicodedata
from collections import Counter
from dataclasses import dataclass
from typing import Callable

import numpy as np

import common
import detect
from common import text_stega

SEED = 1700
LENGTHS = (1, 4, 16, 64)                 # message bytes; 1 = a single letter
COVERS_PER_CELL = 15                     # covers per (method, length) for methods (b) to (g)
TEAM_COVERS_PER_CELL = 6                 # per (language, password, length) for the team's method
PASSWORD = "pw-text-benchmark"
ALPHABET = list("abcdefghijklmnopqrstuvwxyz ")
SNOW_LINE = 80                           # SNOW keeps every line shorter than 80 columns
MIN_PARAGRAPH = 60                       # README paragraphs shorter than this are headings or links
MIN_INTERFACE_STRING = 25                # Arabic interface strings shorter than this are single words
Z = 1.959964                             # 95% two-sided normal quantile

# Short names for the five blind detectors of detect.check_text (matched on the start of their title).
DETECTORS = {
    "Invisible characters": "invisible characters",
    "Spaces and tabs": "line-end spaces and tabs",
    "Look-alike letters": "look-alike letters",
    "Unusual space": "unusual spaces",
    "Unicode tag": "tags and variation selectors",
}

# ================================================================== clean corpus
# Invisible and special characters are written as escapes so that they can be seen in the source.

ENGLISH = (
    "The weekly meeting is moved to Thursday afternoon in the main hall. Please bring your notes and laptop.",
    "Hi Sam, thanks for the quick reply. I'll send the revised budget by Friday morning.",
    "Reminder: the library closes at 6 pm during the exam period, so plan your study sessions accordingly.",
    "We had a great time at the beach yesterday, although the wind was much stronger than the forecast said.",
    "Can you pick up bread, milk and two lemons on your way home? The shop on the corner is open until nine.",
    "The train to Manchester was delayed by forty minutes because of a signal failure near Crewe.",
    "Please find attached the minutes of the last committee meeting. Comments are welcome until Monday.",
    "Our lab report is due next week. I've written the introduction and method; could you check the results?",
    "The new café on the high street serves excellent coffee, but the queue at lunchtime is far too long.",
    "If the printer jams again, open the side panel, remove the paper carefully and restart the machine.",
    "Congratulations on your graduation! We are all very proud of you and wish you the best of luck.",
    "The museum's new exhibition covers two thousand years of navigation, from star charts to satellites.",
    "Don't forget that the clocks go back an hour this weekend, so you get an extra hour of sleep.",
    "I read the article you recommended. The argument is interesting, but the data in the second chart look odd.",
    "Tickets for the concert sell out quickly, so book early if you want seats near the front.",
    "The recipe needs 200 g of flour, two eggs, a pinch of salt and about 300 ml of milk.",
    "Our flight lands at 7:45, so we should be at the hotel before ten if the traffic is light.",
    "Thank you for your order. Your parcel will be delivered within three to five working days.",
    "The council will repair the road next month; expect delays on the bridge between 8 am and 5 pm.",
    "She finished the marathon in under four hours, despite the heat and a painful blister.",
)

ARABIC = (
    "مرحبا بكم جميعا في الاجتماع الأسبوعي يوم الخميس بعد الظهر في القاعة الرئيسية.",
    "شكرا جزيلا على مساعدتك أمس، سأرسل لك الملفات قبل نهاية الأسبوع.",
    "الطقس جميل اليوم، هل تريد أن نذهب إلى البحر بعد العمل؟",
    "تبدأ الامتحانات النهائية في الأسبوع القادم، لذلك ستبقى المكتبة مفتوحة حتى منتصف الليل.",
    "يرجى إحضار بطاقة الهوية عند الدخول إلى المبنى.",
    "قرأت الكتاب الذي اقترحته، وأعجبني الفصل الأخير كثيرًا.",
    "سيصل القطار في الساعة السابعة والنصف مساءً.",
    "عيد مبارك وكل عام وأنتم بخير!",
    "الرجاء عدم التدخين داخل المطعم.",
    "تم تأجيل المحاضرة إلى يوم الاثنين بسبب سفر الأستاذ.",
    "اشتريت خبزًا وحليبًا وبعض الفواكه من السوق.",
    "الدرس الثالث عن التشفير بالمفتاح العام، وسنحل التمارين معًا في الصف.",
    "المنظر من الجبل جميــــل جدًا في الصباح الباكر.",
    "قال تعالى: ﴿وَقُل رَّبِّ زِدْنِي عِلْمًا﴾ \u06dd١١٤",
)

PERSIAN = (
    "می\u200cخواهم فردا به کتابخانه بروم و چند کتاب امانت بگیرم.",
    "آن\u200cها دیروز به خانه\u200cی ما آمدند و تا شب ماندند.",
    "این کتاب\u200cها را از نمایشگاه خریدم.",
    "می\u200cتوانی فردا صبح به من زنگ بزنی؟",
    "دانشجویان باید تکالیفشان را تا پنج\u200cشنبه تحویل بدهند.",
    "ما در حال برنامه\u200cریزی برای سفر تابستانی هستیم.",
    "هوا امروز خیلی سرد است، لباس گرم بپوشید.",
    "نمی\u200cدانم چرا قطار امروز دیر کرده است.",
    "او بهترین دوست من در دوران دبیرستان بود.",
    "لطفاً گزارش\u200cهای هفتگی را به مدیر پروژه بفرستید.",
    "خبرنگاران از ساختمان\u200cهای آسیب\u200cدیده عکس گرفتند.",
    "بچه\u200cها در پارک بازی می\u200cکنند.",
)

INDIC = (
    "आज मौसम बहुत अच्छा है, चलो पार्क में घूमने चलते हैं।",
    "कृपया अपना पहचान पत्र साथ लाएँ।",
    "क्\u200dष और क्\u200cष दोनों रूप हिंदी टंकण में दिखते हैं।",
    "आर्\u200dया उद्या पुण्याला जाणार आहे.",
    "मराठी भाषा दिन २७ फेब्रुवारीला साजरा केला जातो.",
    "আমি প্রতিদিন সকালে চা খাই।",
    "র\u200d্যাব সদস্যরা গতকাল ঢাকায় অভিযান চালিয়েছে।",
    "അവന്\u200d നാളെ വരും.",
    "ශ්\u200dරී ලංකාව ලස්සන රටකි.",
    "කාර්\u200dයාලය අද වසා ඇත.",
    "தமிழ் ஒரு பழமையான மொழி ஆகும்.",
    "ఈ రోజు వాతావరణం చాలా బాగుంది.",
    "આજે હવામાન ખૂબ સરસ છે.",
    "ਮੈਂ ਕੱਲ੍ਹ ਅੰਮ੍ਰਿਤਸਰ ਜਾਵਾਂਗਾ।",
    "ಕನ್ನಡ ನಾಡಿನ ಸುಂದರ ಭಾಷೆ.",
    "म भोलि काठमाडौं जान्छु।",
)

CJK = (
    "今天天气很好，我们去公园散步吧。",
    "请在星期五之前提交你的报告，谢谢。",
    "這家餐廳的牛肉麵非常好吃，值得一試。",
    "北京是中国的首都，有三千多年的历史。",
    "我的电话是１３８００１３８０００。",
    "明日の会議は午後三時からです。資料を準備してください。",
    "葛\U000E0100飾区役所は駅から歩いて十分です。",
    "辻\U000E0100さんは来週東京に戻ります。",
    "渡邉\U000E0102部長、資料をお送りします。",
    "\U00020BB7野家で牛丼を食べました。",
    "神\ufe00社の祭りは毎年八月に行われます。",
    "\u3000春になると、川沿いの桜並木を多くの人が訪れる。",
    "\u3000この町は古くから港町として栄えてきた。",
    "氏名：山田\u3000太郎",
    "担当：佐藤\u3000花子（営業部）",
    "コーヒーを一杯ください。",
)

KOREAN = (
    "안녕하세요, 오늘 회의는 오후 세 시에 시작합니다.",
    "주말에 가족과 함께 바닷가에 다녀왔어요.",
    "이 책은 정말 재미있어서 하루 만에 다 읽었어요.",
    "내일 비가 온다고 하니 우산을 꼭 챙기세요.",
    "학생들은 다음 주까지 보고서를 제출해야 합니다.",
    "서울에서 부산까지 KTX로 두 시간 반 걸려요.",
    "커피 한 잔 하실래요?",
    "도서관은 시험 기간 동안 자정까지 문을 엽니다.",
)

THAI_KHMER = (
    "วันนี้\u200bอากาศ\u200bดี\u200bมาก",
    "ขอบคุณ\u200bมาก\u200bครับ",
    "ฉัน\u200bจะ\u200bไป\u200bตลาด\u200bพรุ่งนี้",
    "ประชุม\u200bประจำ\u200bสัปดาห์\u200bจะ\u200bจัด\u200bขึ้น\u200bใน\u200bวัน\u200bพฤหัสบดี\u200bเวลา\u200bบ่าย\u200bสอง\u200bโมง"
    "\u200bที่\u200bห้อง\u200bประชุม\u200bใหญ่\u200bกรุณา\u200bนำ\u200bเอกสาร\u200bมา\u200bด้วย",
    "ខ្ញុំ\u200bស្រឡាញ់\u200bប្រទេស\u200bកម្ពុជា",
    "សាលា\u200bរៀន\u200bនឹង\u200bបិទ\u200bនៅ\u200bថ្ងៃ\u200bច័ន្ទ\u200bក្រោយ\u200bដោយសារ\u200bពិធី\u200bបុណ្យ\u200bជាតិ",
    "สวัสดีครับ ยินดีที่ได้รู้จัก",
    "ร้านนี้เปิดทุกวันตั้งแต่เก้าโมงเช้า",
)

RUSSIAN = (
    "Завтра в десять утра у нас собрание в главном корпусе.",
    "Спасибо за помощь, я пришлю отчёт до пятницы.",
    "Погода сегодня отличная, пойдём гулять в парк?",
    "Поезд из Москвы прибывает в 7:45 на второй путь.",
    "Я купил новый ноутбук, но Windows пришлось переустановить.",
    "Пожалуйста, не забудьте взять паспорт и билеты.",
    "Скачайте приложение в App Store или Google Play.",
    "Лекция по криптографии перенесена на четверг.",
    "В субботу мы едем на дачу к бабушке.",
    "Библиотека работает до девяти вечера во время сессии.",
)

GREEK = (
    "Καλημέρα σε όλους, η συνάντηση θα γίνει την Πέμπτη στις δέκα.",
    "Ευχαριστώ πολύ για τη βοήθειά σου χθες.",
    "Το μουσείο της Ακρόπολης είναι ανοιχτό κάθε μέρα.",
    "Θα φτάσω στην Αθήνα με το πλοίο του απογεύματος.",
    "Το iPhone μου χάλασε πάλι, το πήγα για επισκευή.",
    "Η θερμοκρασία θα ανέβει στους 35 βαθμούς αύριο.",
    "Τι ώρα ξεκινάει η διάλεξη;",
    "Η γωνία α είναι 30 μοίρες και η β είναι 60.",
)

HEBREW = (
    "שלום לכולם, הפגישה תתקיים ביום חמישי בשעה עשר.",
    "תודה רבה על העזרה אתמול.",
    "הרכבת לתל אביב יוצאת כל חצי שעה.",
    "אני לומד קריפטוגרפיה באוניברסיטה.",
    "בְּרֵאשִׁית בָּרָא אֱלֹהִים אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ.",
    "הספרייה פתוחה עד חצות בתקופת המבחנים.",
)

RTL_MARKS = (
    "המספר שלי הוא \u200e050-1234567\u200e, תתקשר אחרי שש.",
    "رقم الطلب \u200f#4521\u200f جاهز للاستلام.",
    "הפגישה נקבעה ל-\u200e10:30\u200e בבוקר.",
    "سعر المنتج \u200e$25\u200e فقط حتى نهاية الشهر.",
    "\u200fשלום, הקובץ report.pdf מצורף.",
    "تم إرسال الرمز إلى \u200e+961 70 123 456\u200e عبر رسالة نصية.",
)

TURKISH = (
    "Yarın sabah saat onda ana binada toplantımız var.",
    "Yardımın için çok teşekkür ederim, raporu cuma gününe kadar gönderirim.",
    "İstanbul'da hava bugün çok güzel, sahile gidelim mi?",
    "Ödevlerinizi perşembeye kadar teslim etmeyi unutmayın.",
    "Kütüphane sınav döneminde gece yarısına kadar açık.",
    "Çay mı kahve mi istersiniz?",
    "Iğdır ve Ağrı arasındaki yol kar nedeniyle kapandı.",
    "Şehir merkezindeki yeni müze çok kalabalıktı.",
)

FRENCH = (
    "Bonjour\u202f! Comment allez-vous aujourd’hui\u202f?",
    "Attention\u00a0: la réunion commence à 10\u00a0h précises.",
    "Il a dit\u00a0: «\u00a0Je reviens demain\u00a0».",
    "Le prix est de 1\u202f250\u00a0€ TTC\u202f; livraison offerte.",
    "Pourquoi pas\u202f? On peut se retrouver devant la gare.",
    "Merci beaucoup pour votre aide\u00a0!",
    "Mme\u00a0Durand vous attend au bureau 214.",
    "Le stock est passé de 12\u202f000 à 15\u202f500 unités en un an.",
    "Rendez-vous samedi devant la librairie, c’est près du métro.",
    "Ça va très bien, merci beaucoup. À bientôt à la réunion !",
    "Taux de réussite\u00a0: 87\u00a0%.",
    "Quelle belle journée\u202f! Profitez-en bien.",
    "Voir p.\u00a012 et le chapitre\u00a03.",
    "La séance est levée à 18\u202fh\u202f30.",
    "«\u00a0Liberté, égalité, fraternité\u00a0» est la devise de la République.",
)

SPANISH = (
    "¿Nos vemos mañana a las diez en la biblioteca?",
    "¡Muchas gracias por tu ayuda con el informe!",
    "El tren a Sevilla sale cada media hora desde la estación de Atocha.",
    "Por favor, envía las fotos del viaje cuando puedas.",
    "La reunión se ha aplazado hasta el jueves por la tarde.",
    "Compré pan, leche y unas naranjas en el mercado.",
    "El niño pequeño aprendió a montar en bicicleta este verano.",
    "Hace mucho calor en Madrid; mejor salimos después de las ocho.",
)

GERMAN = (
    "Die Besprechung findet am Donnerstag um 10 Uhr im Hauptgebäude statt.",
    "Vielen Dank für deine Hilfe, ich schicke dir den Bericht bis Freitag.",
    "Die Straßenbahnlinie 5 fährt wegen Bauarbeiten nur bis zum Hauptbahnhof.",
    "Können wir das Treffen auf nächste Woche verschieben?",
    "Größere Änderungen müssen z.\u202fB. vorher mit der Abteilung abgestimmt werden.",
    "Der Preis beträgt 1.299\u00a0€ inklusive Mehrwertsteuer.",
    "Fußball ist in Deutschland sehr beliebt.",
    "Bitte schließen Sie die Tür, wenn Sie den Raum verlassen.",
    "Das Ergebnis lag bei 3,5\u00a0% über dem Vorjahr.",
)

ENGLAND, SCOTLAND, WALES = ("\U0001F3F4" + "".join(chr(0xE0000 + ord(c)) for c in code) + "\U000E007F"
                            for code in ("gbeng", "gbsct", "gbwls"))
EMOJI = (
    "Family day at the zoo \U0001F468\u200d\U0001F469\u200d\U0001F467\u200d\U0001F466 so much fun!",
    "Congrats!! \U0001F389\U0001F389 \U0001F44F\U0001F3FD\U0001F44F\U0001F3FD",
    f"Heading to Edinburgh {SCOTLAND} for the festival!",
    f"Come on England {ENGLAND} ⚽\ufe0f",
    f"Cymru am byth {WALES} see you in Cardiff",
    "Holidays this year: \U0001F1EB\U0001F1F7 \U0001F1EA\U0001F1F8 \U0001F1EF\U0001F1F5 \U0001F1F1\U0001F1E7",
    "Step 1\ufe0f\u20e3 open the app, step 2\ufe0f\u20e3 sign in, step 3\ufe0f\u20e3 done ✅",
    "I love it ❤\ufe0f",
    "Weather today: ☀\ufe0e sunny in the morning, ☁\ufe0f cloudy later",
    "\U0001F3F3\ufe0f\u200d\U0001F308 Happy Pride month everyone!",
    "Proud ally \U0001F3F3\ufe0f\u200d⚧\ufe0f",
    "Anniversary dinner \U0001F469\u200d❤\ufe0f\u200d\U0001F468 so happy",
    "\U0001F469\U0001F3FD\u200d\U0001F4BB coding all night again",
    "Friends forever \U0001F9D1\U0001F3FF\u200d\U0001F91D\u200d\U0001F9D1\U0001F3FB",
    "My \U0001F408\u200d⬛ sleeps all day",
    "This song ❤\ufe0f\u200d\U0001F525",
    "©\ufe0f 2026 Stego Studio, all rights reserved",
    "Thanks‼\ufe0f you saved my day",
    "Best pizza in town \U0001F355\U0001F525\U0001F525 #foodie #weekend",
    "Exam tomorrow \U0001F62D\U0001F62D pray for me \U0001F64F\U0001F3FB",
    "New puppy alert \U0001F436❤\ufe0f meet Biscuit!",
    "Mood: \U0001F937\U0001F3FC\u200d♀\ufe0f",
    "Score: 3\ufe0f\u20e3-1\ufe0f\u20e3 ⚽\ufe0f what a game",
    "Text heart ♥\ufe0e or emoji heart ♥\ufe0f?",
    "\U0001F3F4\u200d☠\ufe0f Talk like a pirate day, arr!",
    "رمضان كريم \U0001F319✨",
    "お疲れ様でした\U0001F64F\U0001F60A",
    "Morning run done \U0001F3C3\u200d➡\ufe0f 5 km before work",
    "Healing slowly but surely ❤\ufe0f\u200d\U0001FA79",
    "I see what you did there \U0001F441\ufe0f\u200d\U0001F5E8\ufe0f",
    "Pineapple on pizza? \U0001F642\u200d↕\ufe0f absolutely yes",
    "Happy birthday Lina \U0001F382\U0001F381\U0001F973",
    "Leg day at the gym \U0001F4AA\U0001F3FE no excuses",
    "Coffee first, then e-mails ☕",
    "Snow day! ❄\ufe0f⛄ schools are closed",
    "Our team won the pub quiz \U0001F3C6 thanks everyone",
    "Locked my keys in the car again \U0001F926\u200d♂\ufe0f",
    "Thinking of you and your family \U0001F917",
    "Rainy Monday \U0001F327\ufe0f stay dry out there",
    "Two tickets booked ✈\ufe0f see you in Lisbon",
    "Great talk by Dr Okafor today \U0001F44F\U0001F3FF\U0001F44F\U0001F3FF",
    "Weekend plans: \U0001F3D5\ufe0f camping and \U0001F3A3 fishing",
    "The kids made pancakes for breakfast \U0001F95E\U0001F60D",
)

CRLF = (
    "Dear team,\r\n\r\nThe server will be down for maintenance on Saturday.\r\nPlease save your work before 6 pm.\r\n"
    "\r\nRegards,\r\nIT Support\r\n",
    "Shopping list:\r\n- eggs\r\n- flour\r\n- butter\r\n- apples\r\n",
    "name,score,grade\r\nAlice,91,A\r\nBob,78,B\r\nChen,85,A\r\n",
    "Agenda\r\n1. Welcome\r\n2. Budget for next year\r\n3. Any other business\r\n",
    "Hello,\r\nYour appointment is confirmed for 14 March at 10:30.\r\nPlease arrive ten minutes early.\r\n",
    "Line one of the notes\r\nLine two of the notes\r\nLine three of the notes",
    "Bonjour,\r\nLe colis est arrivé ce matin.\r\nMerci,\r\nJulie\r\n",
    "مرحبا،\r\nتم استلام طلبك وسيصل غدا.\r\nشكرا لك\r\n",
)

EMAILS = (
    "Hi Maria,\n\nThe slides for Monday are in the shared folder. Let me know if anything is missing.\n\nBest,\nTom\n"
    "\n-- \nTom Becker\nResearch Assistant, Physics Department\n",
    "Dear colleagues,\n\nThe workshop on secure messaging will start at nine on \nFriday morning in room 214. "
    "Coffee and pastries will be \nserved from half past eight, and lunch is provided for \neveryone who registered "
    "before Wednesday.\n\nPlease bring a laptop with Python installed; the \nexercises use only the standard "
    "library and a text \neditor.\n\nKind regards,\nNadia\n",
    "Hello everyone,\n\nA short update on the move to the new building. The \nremovals company will collect the "
    "boxes on Thursday, so \nplease pack your desk by Wednesday evening and label \nevery box with your name and "
    "new room number. The \nnetwork in the new building will be switched on on \nFriday at noon; until then "
    "please work from home if \nyou can. Printers and the coffee machine will follow \nthe week after. If you "
    "have heavy equipment, tell \nFacilities before Tuesday so that they can book a \ntrolley.\n\nThanks,\nOmar\n",
    "Sounds good, see you then.\n\nOn Tue, 3 Mar 2026 at 09:14, Ana Lopes wrote:\n> Shall we meet at the station "
    "at ten?\n> I can bring the tickets.\n",
    "Hello Mr Grant, \n\nThank you for the invoice. Payment will be made this week. \n\nRegards, \nLeila",
    "Hi all,\nThe fire alarm test is at 11:00 tomorrow. No need to leave the building.\nThanks,\nFacilities",
    "Thank you for your message. I am out of the office until 12 January with no access to e-mail.\n"
    "For urgent matters please contact the front desk.",
    "Got it, thanks!\n\nSent from my phone",
    "Hallo Jonas,\n\ndie Unterlagen sind angehängt.\n\nViele Grüße\nAnna\n\n-- \nAnna Keller\nProjektbüro\n",
    "Subject: Reading group\n\nThis week we read chapter 4. Bring one question each.\n\n"
    "Date: Wednesday\nTime: 17:00\nRoom: Library seminar room\n",
)

CODE = (
    "def area(radius):\n    return 3.14159 * radius * radius\n\n\nprint(area(2))\n",
    "def area(radius):\n    pi = 3.14159\n    \n    return pi * radius * radius\n\n\ndef perimeter(radius):\n"
    "    \n    return 2 * 3.14159 * radius\n",
    "class Account:\n    def __init__(self, owner):\n        self.owner = owner\n        \n        self.balance = 0\n"
    "    \n    def deposit(self, amount):\n        \n        self.balance += amount\n",
    "package main\n\nimport \"fmt\"\n\nfunc main() {\n\tname := \"world\"\n\t\n\tfmt.Println(\"hello\", name)\n}\n",
    "all: build\n\nbuild:\n\tgcc -O2 -o app main.c\n\nclean:\n\trm -f app\n",
    "SELECT id, \n       name, \n       email \nFROM users \nWHERE active = 1;\n",
    "server:\n  host: localhost\n  port: 8080\nlogging:\n  level: info\n",
    "name\tscore\tcomment\nAlice\t91\tgood\nBob\t78\t\nChen\t85\tvery good\n",
    "#include <stdio.h>\n\nint main(void) {\n    printf(\"hello\\n\");\n    return 0;\n}\n",
    "<ul>  \n  <li>Home</li>  \n  <li>About</li>\n</ul>\n",
)

MARKDOWN = (
    "**Ship to:**  \nDr Amira Haddad  \nDepartment of Chemistry  \n12 Station Road  \nCambridge CB1 2AB",
    "Roses on the wall,  \nrain upon the roof,  \nthe kettle sings for all  \nand needs no other proof.",
    "## Shopping\n\n- eggs\n- flour\n- milk\n",
    "| Name | Score |\n|------|------:|\n| Ana  |    91 |\n| Ben  |    78 |\n",
    "Install the packages first:\n\n```\npip install -r requirements.txt\n```\n\nThen run `python app.py`.",
    "See the [course page](https://example.org/course) and the *reading list* for this week.",
    "# Notes\n\n**Important:** submit the report by _Friday_.\n",
    "First line of the address\\\nSecond line of the address",
)

NUMBERS = (
    "Population of the region: 8\u2009100\u2009000 people (2025 estimate).",
    "Speed of light: 299\u2009792\u2009458 m/s\nDistance to the Moon: 384\u2009400 km\nRadius of the Earth: 6\u2009371 km",
    "Annual budget: 12\u2009500 € for travel, 7\u2009250 € for equipment and 3\u2009100 € for printing.",
    "Ticket sales reached 1\u202f204\u202f310 this season.",
    "Results: 0.25, 0.50, 0.75 and 1.00 for the four groups.",
    "Invoice total: 2 450.00 to be paid within 30 days.",
    "Call the office on +44\u200920\u20097946\u20090000 before noon.",
    "Mass of the Earth: 5\u2009972\u2009000\u2009000\u2009000\u2009000\u2009000\u2009000 kg\nMass of the Moon: "
    "73\u2009420\u2009000\u2009000\u2009000\u2009000\u2009000\u2009000 kg",
    "Room 3.14, floor 2, building B.",
)

SCIENCE = (
    "Integrin αvβ3 binds the RGD motif in fibronectin.",
    "Both αvβ3 and αvβ5 integrins bind vitronectin in these cells.",
    "Alpha-synuclein (αSyn) aggregates were counted in each slice.",
    "The electron neutrino νe was detected in 12 of the 40 events.",
    "In the αβ and γδ T cell populations, expression rose by 30%.",
    "The angle θ is 30° and the angular frequency ω equals 2πf.",
    "A 5 μm filter and 10 μL of buffer were used for each sample.",
)

WEB = (
    "\ufeffMeeting notes, 12 March\nAttendees: Ana, Ben, Chen\nNext meeting: 19 March\n",
    "\ufeffid,name,city\n1,Ana,Lisbon\n2,Ben,Leeds\n3,Chen,Leiden\n",
    "The inter\u00adnational confer\u00adence on infor\u00admation security starts on Monday.",
    "Opening hours: Monday\u00a0to\u00a0Friday, 9\u00a0am to 5\u00a0pm.",
    "Price:\u00a0£25 per\u00a0person, lunch included.",
    "Press Ctrl\u2060+\u2060C to copy and Ctrl\u2060+\u2060V to paste.",
    "Read the full story at example.org/news/2026/\u200bsecurity-update-for-all-users",
    "Copyright\u00a0©\u00a02026 Example Ltd. All\u00a0rights\u00a0reserved.",
    "رقم الهاتف \u061c+961 1 234 567\u061c متاح على مدار الساعة.",
)

WRITTEN = "written for this benchmark"
HAND_WRITTEN = (
    ("English prose", ENGLISH), ("Arabic", ARABIC), ("Persian, with ZWNJ", PERSIAN),
    ("Hindi and other Indic", INDIC), ("Chinese and Japanese", CJK), ("Korean", KOREAN),
    ("Thai and Khmer, with zero-width spaces", THAI_KHMER), ("Russian", RUSSIAN),
    ("Greek", GREEK), ("Hebrew", HEBREW), ("Right-to-left with direction marks", RTL_MARKS), ("Turkish", TURKISH),
    ("French, with no-break spaces", FRENCH), ("Spanish", SPANISH), ("German", GERMAN),
    ("Emoji and social media", EMOJI), ("Windows line breaks, CRLF", CRLF), ("E-mails", EMAILS), ("Code", CODE),
    ("Markdown, hand-written", MARKDOWN), ("Numbers with thin spaces", NUMBERS),
    ("Science with Greek letters", SCIENCE), ("Copied from web pages and word processors", WEB),
)
README_FILES = ("README.md", "Member 1/README.md", "Member 2/README.md", "Member 3/README.md", "Member 4/README.md")
RESEARCH_NOTES = ("Member 2/Research.md",)
INTERFACE_FILE = ("Member 3/static/i18n.js",)
INTERFACE = "Arabic: website interface, i18n.js"
ARABIC_LETTER = re.compile("[\u0620-\u064a\u0671-\u06d3]")


def fingerprint(paths: tuple[str, ...]) -> str:
    """The first 12 hex digits of the SHA-256 of the files (as found), to tell which version a run used."""
    digest = hashlib.sha256()
    for name in paths:
        path = common.REPO / name
        digest.update(path.read_bytes() if path.exists() else b"(missing)")
    return digest.hexdigest()[:12]


def _paragraphs(paths: tuple[str, ...]) -> list[str]:
    """Paragraphs (blocks between blank lines) of 60+ characters of local Markdown files, as written."""
    out = []
    for name in paths:
        path = common.REPO / name
        if path.exists():
            blocks = re.split(r"\r?\n[ \t]*\r?\n", path.read_text(encoding="utf-8"))
            out += [b.strip("\r\n") for b in blocks if len(b.strip()) >= MIN_PARAGRAPH]
    return out


def _interface_arabic() -> list[str]:
    """The Arabic translations of the website interface (Member 3), 25+ characters with at least one space."""
    path = common.MEMBER3 / "static" / "i18n.js"
    if not path.exists():
        return []
    values = re.findall(r":\s*'((?:[^'\\]|\\.)*)'", path.read_text(encoding="utf-8"))
    return [v for v in values if ARABIC_LETTER.search(v) and " " in v and len(v) >= MIN_INTERFACE_STRING]


def clean_corpus() -> list[dict]:
    """Every clean text once: {"id", "category", "source", "text"}."""
    groups = [(name, WRITTEN, texts) for name, texts in HAND_WRITTEN]
    groups += [(INTERFACE, f"Member 3/static/i18n.js (sha256 {fingerprint(INTERFACE_FILE)})", _interface_arabic()),
               ("Markdown: team README files",
                f"README.md files of the repository and Members 1 to 4 (sha256 {fingerprint(README_FILES)})",
                _paragraphs(README_FILES)),
               ("Markdown: Member 2's research notes", f"Member 2/Research.md (sha256 {fingerprint(RESEARCH_NOTES)})",
                _paragraphs(RESEARCH_NOTES))]
    seen, corpus = set(), []
    for category, source, texts in groups:
        number = 0
        for text in texts:
            if text in seen:
                continue
            seen.add(text)
            number += 1
            corpus.append({"id": f"{_slug(category)}-{number:03d}", "category": category, "source": source,
                           "text": text})
    return corpus


def _slug(category: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", category.lower()).strip("-")[:24]


def categories(corpus: list[dict]) -> dict[str, int]:
    return dict(Counter(t["category"] for t in corpus))


# ===================================================================== the methods

def _framed_bits(message: bytes) -> str:
    """A 1-byte length, then the message, as a string of bits."""
    if len(message) > 255:
        raise ValueError("at most 255 bytes")
    return "".join(f"{byte:08b}" for byte in bytes([len(message)]) + message)


def _unframe(bits: str) -> bytes:
    if len(bits) < 8:
        raise ValueError("no length byte")
    size = int(bits[:8], 2)
    if len(bits) < 8 + 8 * size:
        raise ValueError("message cut short")
    return bytes(int(bits[8 + 8 * i:16 + 8 * i], 2) for i in range(size))


LINE_BREAK = re.compile(r"\r\n|\n|\r")


def _columns(line: str) -> int:
    """Width of a line on screen, with a tab stop every 8 columns."""
    column = 0
    for ch in line:
        column = (column // 8 + 1) * 8 if ch == "\t" else column + 1
    return column


def snow_hide(cover: str, message: bytes) -> str:
    """SNOW style: a start tab, then 0-7 spaces and a tab for every 3 bits, appended to line ends while the
    line stays shorter than 80 columns; extra lines of whitespace only are added when the cover runs out."""
    bits = _framed_bits(message)
    bits += "0" * (-len(bits) % 3)
    chunks = ["\t"] + [" " * int(bits[i:i + 3], 2) + "\t" for i in range(0, len(bits), 3)]
    lines, breaks = LINE_BREAK.split(cover), LINE_BREAK.findall(cover)
    newline, used = (breaks[0] if breaks else "\n"), 0

    def fill(line: str) -> str:
        nonlocal used
        while used < len(chunks) and _columns(line + chunks[used]) < SNOW_LINE:
            line, used = line + chunks[used], used + 1
        return line

    lines = [fill(line) for line in lines]
    while used < len(chunks):
        lines.append(fill(""))
        breaks.append(newline)
    return "".join(line + end for line, end in zip(lines, breaks + [""]))


def snow_reveal(text: str) -> bytes:
    tails = "".join(line[len(line.rstrip(" \t")):] for line in LINE_BREAK.split(text))
    start = tails.find("\t")
    if start < 0:
        raise ValueError("no whitespace data")
    groups = tails[start + 1:].split("\t")[:-1]
    if any(set(g) - {" "} or len(g) > 7 for g in groups):
        raise ValueError("not SNOW data")
    return _unframe("".join(f"{len(g):03b}" for g in groups))


def snow_placement(cover: str, stego: str) -> str:
    """Where SNOW put the data: on line ends inside the text, or only after its last visible character
    (lines too long to take any, so everything went on the final empty line or on added blank lines)."""
    inside = stego.rstrip(" \t\r\n") != cover.rstrip(" \t\r\n")
    return "on line ends inside the text" if inside else "only after the last visible character"


# Latin letters and their Cyrillic look-alikes.
CYRILLIC_FOR = dict(zip("aceijopsxyABCEHIJKMOPSTXY",
                        "асеіјорѕхуАВСЕН"
                        "ІЈКМОРЅТХУ"))
LATIN_OF = {cyrillic: latin for latin, cyrillic in CYRILLIC_FOR.items()}


def homoglyph_hide(cover: str, message: bytes) -> str:
    bits = _framed_bits(message)
    spots = [i for i, ch in enumerate(cover) if ch in CYRILLIC_FOR]
    if len(spots) < len(bits):
        raise ValueError("cover too short")
    out = list(cover)
    for i, bit in zip(spots, bits):
        if bit == "1":
            out[i] = CYRILLIC_FOR[cover[i]]
    return "".join(out)


def homoglyph_reveal(text: str) -> bytes:
    return _unframe("".join("1" if ch in LATIN_OF else "0" for ch in text if ch in CYRILLIC_FOR or ch in LATIN_OF))


GAP_SYMBOLS = ("\u200b", "\u200c")       # zero-width space = 0, zero-width non-joiner = 1


def gaps_hide(cover: str, message: bytes) -> str:
    bits = _framed_bits(message)
    spaces = [i for i, ch in enumerate(cover) if ch == " "]
    if len(spaces) < len(bits):
        raise ValueError("cover too short")
    out = list(cover)
    for i, bit in zip(spaces, bits):
        out[i] = " " + GAP_SYMBOLS[int(bit)]
    return "".join(out)


def gaps_reveal(text: str) -> bytes:
    return _unframe("".join(str(GAP_SYMBOLS.index(ch)) for ch in text if ch in GAP_SYMBOLS))


TAG_FLAG = re.compile("\U0001F3F4[\U000E0020-\U000E007E]+\U000E007F")   # a flag such as Scotland's, not data


def tags_hide(cover: str, message: bytes) -> str:
    if any(not 0x20 <= byte < 0x7F for byte in message):
        raise ValueError("tag characters carry printable ASCII only")
    at = cover.find(" ") + 1 or len(cover)
    return cover[:at] + "".join(chr(0xE0000 + byte) for byte in message) + cover[at:]


def tags_reveal(text: str) -> bytes:
    return bytes(ord(ch) - 0xE0000 for ch in TAG_FLAG.sub("", text) if 0xE0020 <= ord(ch) <= 0xE007E)


SELECTORS = re.compile("[\ufe00-\ufe0f\U000E0100-\U000E01EF]+")
NOT_AFTER = re.compile("[\ufe00-\ufe0f\u200d\u20e3\U0001F3FB-\U0001F3FF\U000E0000-\U000E01EF]")


def selector(byte: int) -> str:
    """Butler's mapping: bytes 0-15 to U+FE00-FE0F, 16-255 to U+E0100-E01EF."""
    return chr(0xFE00 + byte) if byte < 16 else chr(0xE0100 + byte - 16)


def _selector_byte(ch: str) -> int:
    return ord(ch) - 0xFE00 if ord(ch) < 0xFE10 else ord(ch) - 0xE0100 + 16


def selector_base(cover: str) -> int:
    """Insert after the last complete emoji (not inside a ZWJ, skin-tone, keycap, flag or selector sequence),
    otherwise after the first letter."""
    for i in range(len(cover) - 1, -1, -1):
        code = ord(cover[i])
        emoji = code >= 0x1F000 and not 0x1F1E6 <= code <= 0x1F1FF and not 0x1F3FB <= code <= 0x1F3FF
        if emoji and code < 0xE0000 and not (i + 1 < len(cover) and NOT_AFTER.match(cover[i + 1])):
            return i + 1
    return next(i + 1 for i, ch in enumerate(cover) if ch.isalpha())


def selectors_hide(cover: str, message: bytes) -> str:
    at = selector_base(cover)
    return cover[:at] + "".join(selector(byte) for byte in message) + cover[at:]


def selectors_reveal(text: str) -> bytes:
    runs = SELECTORS.findall(text)
    if not runs:
        raise ValueError("no variation selectors")
    run = max(runs, key=lambda r: (len(r), any(ord(ch) >= 0xE0100 for ch in r)))
    return bytes(_selector_byte(ch) for ch in run)


def selector_placement(cover: str) -> str:
    at = selector_base(cover)
    return "after an emoji" if ord(cover[at - 1]) >= 0x1F000 else "after a letter"


SPACE_SYMBOLS = (" ", "\u2004", "\u2005", "\u2006")   # 00, 01, 10, 11


def spaces_hide(cover: str, message: bytes) -> str:
    bits = _framed_bits(message)
    pairs = [bits[i:i + 2] for i in range(0, len(bits), 2)]
    spaces = [i for i, ch in enumerate(cover) if ch == " "]
    if len(spaces) < len(pairs):
        raise ValueError("cover too short")
    out = list(cover)
    for i, pair in zip(spaces, pairs):
        out[i] = SPACE_SYMBOLS[int(pair, 2)]
    return "".join(out)


def spaces_reveal(text: str) -> bytes:
    return _unframe("".join(f"{SPACE_SYMBOLS.index(ch):02b}" for ch in text if ch in SPACE_SYMBOLS))


ZWJ = "\u200d"
DUAL_JOINING = set("بتثجحخسشصضطظعغفقكلمنهيئىپچگکی")     # Arabic and Persian letters that join on both sides
JOINING_LETTERS = DUAL_JOINING | set("اأإآدذرزوؤةژ")      # ... and those that join only to the letter before
ALEF = set("اأإآ")


def _joined(before: str, after: str) -> bool:
    """Two letters drawn joined anyway, so a joiner between them changes nothing on screen (not lam-alef)."""
    return before in DUAL_JOINING and after in JOINING_LETTERS and not (before == "ل" and after in ALEF)


def joiner_gaps(text: str) -> list[int]:
    """Positions of the second letter of every joined pair: each carries one bit."""
    return [i for i in range(1, len(text)) if _joined(text[i - 1], text[i])]


def joiners_hide(cover: str, message: bytes) -> str:
    bits = _framed_bits(message)
    if ZWJ in cover:
        raise ValueError("the cover already has joiners")
    gaps = joiner_gaps(cover)
    if len(gaps) < len(bits):
        raise ValueError("cover too short")
    out = list(cover)
    for i, bit in zip(gaps, bits):
        if bit == "1":
            out[i] = ZWJ + cover[i]
    return "".join(out)


def joiners_reveal(text: str) -> bytes:
    bits = []
    for i in range(1, len(text)):
        if text[i] == ZWJ:
            continue
        if text[i - 1] == ZWJ and i >= 2 and _joined(text[i - 2], text[i]):
            bits.append("1")
        elif _joined(text[i - 1], text[i]):
            bits.append("0")
    return _unframe("".join(bits))


@dataclass(frozen=True)
class Method:
    name: str
    hide: Callable[[str, bytes], str]
    reveal: Callable[[str], bytes]
    bits_room: Callable[[str], float]           # how many message bits (with the length byte) a cover holds
    pool: tuple[str, ...]                       # clean categories the covers come from
    detector: str                               # the blind detector meant to catch it


TEAM = "(a) team's zero-width method"
LATIN_PROSE = ("English prose", "Spanish", "German", "Turkish", "Markdown: team README files",
               "Markdown: Member 2's research notes")
ENGLISH_POOL = ("English prose", "E-mails", "Markdown: team README files", "Markdown: Member 2's research notes")
ARABIC_POOL = ("Arabic", INTERFACE)
UNLIMITED = float("inf")
METHODS = (
    Method("(b) SNOW whitespace", snow_hide, snow_reveal, lambda c: UNLIMITED,
           ("English prose", "E-mails", "Code", "Windows line breaks, CRLF", "Markdown, hand-written",
            "Markdown: team README files"), "line-end spaces and tabs"),
    Method("(c) homoglyphs", homoglyph_hide, homoglyph_reveal, lambda c: sum(ch in CYRILLIC_FOR for ch in c),
           ("English prose", "Markdown: team README files", "Markdown: Member 2's research notes"),
           "look-alike letters"),
    Method("(d) zero-width per word gap", gaps_hide, gaps_reveal, lambda c: c.count(" "), LATIN_PROSE,
           "invisible characters"),
    Method("(e) tag characters", tags_hide, tags_reveal, lambda c: UNLIMITED,
           tuple(name for name, _ in HAND_WRITTEN), "tags and variation selectors"),
    Method("(f) variation selectors", selectors_hide, selectors_reveal, lambda c: UNLIMITED,
           ("Emoji and social media", "English prose"), "tags and variation selectors"),
    Method("(g) unusual spaces", spaces_hide, spaces_reveal, lambda c: 2 * c.count(" "), LATIN_PROSE,
           "unusual spaces"),
    Method("(h) joiners in Arabic words", joiners_hide, joiners_reveal, lambda c: len(joiner_gaps(c)),
           ("Arabic", INTERFACE, "Persian, with ZWNJ"), "invisible characters"),
)
METHOD_NAMES = (TEAM,) + tuple(m.name for m in METHODS)


def message(rng: np.random.Generator, size: int) -> str:
    """size random ASCII letters and spaces."""
    return "".join(rng.choice(ALPHABET, size))


# ================================================================= measuring

def assess(text: str) -> dict:
    """detect.check_text, summarised: the blind result ("likely", "possible" or "none"), whether the format
    check found the team's packet, and each blind detector's level and explanation."""
    report = detect.check_text(text)
    levels, details = {}, {}
    for step in report["steps"]:
        if step.get("kind") == "detector":
            name = next((short for prefix, short in DETECTORS.items() if step["title"].startswith(prefix)),
                        step["title"])
            levels[name], details[name] = step["level"], step["detail"]
    own = next(s for s in report["steps"] if s.get("kind") == "known")["outcome"]
    values = set(levels.values())
    blind = "likely" if "strong" in values else "possible" if "weak" in values else "none"
    return {"blind": blind, "found": own == "found", "verdict": report["verdict"]["outcome"], "levels": levels,
            "details": details}


def fired(result: dict) -> list[str]:
    return [f"{name} ({level})" for name, level in result["levels"].items() if level != "none"]


class CoverPicker:
    """Covers from a pool of clean texts in a seeded order. A method that needs more room than one text has
    gets several consecutive texts of the pool joined by blank lines."""

    def __init__(self, pool: list[dict], rng: np.random.Generator):
        if not pool:
            raise ValueError("empty cover pool")
        self.pool = [pool[i] for i in rng.permutation(len(pool))]
        self.next = 0

    def take(self, bits_needed: int, room: Callable[[str], float]) -> tuple[str, list[dict]]:
        used = [self.pool[self.next % len(self.pool)]]
        cover = used[0]["text"]
        while room(cover) < bits_needed:
            if len(used) == len(self.pool):
                raise ValueError("the whole pool is too short")
            used.append(self.pool[(self.next + len(used)) % len(self.pool)])
            cover += "\n\n" + used[-1]["text"]
        self.next += len(used)
        return cover, used


def _category(used: list[dict]) -> str:
    names = {t["category"] for t in used}
    return names.pop() if len(names) == 1 else "several"


def build_stego(clean: list[dict], quiet_ids: set[str], rng: np.random.Generator, lengths=LENGTHS,
                covers=COVERS_PER_CELL, team_covers=TEAM_COVERS_PER_CELL, passwords=(None, PASSWORD)) -> list[dict]:
    """Every stego text with its cover, message and method. Only covers that are clean for every blind detector
    (quiet_ids) are used. Each stego text is read back before it is kept."""
    import ml_steganalysis

    quiet = [t for t in clean if t["id"] in quiet_ids]
    records = []
    for language, pool in (("English", ENGLISH_POOL), ("Arabic", ARABIC_POOL)):
        picker = CoverPicker([t for t in quiet if t["category"] in pool], rng)
        for password in passwords:
            variant = language + (" + password" if password else "")
            for size in lengths:
                for _ in range(team_covers):
                    cover, used = picker.take(0, lambda c: UNLIMITED)
                    secret = message(rng, size)
                    with ml_steganalysis.seeded_salt(rng):       # the salt and nonce of a locked packet
                        stego = text_stega.hide(cover, secret, password)
                    if text_stega.reveal(stego, password) != secret:
                        raise AssertionError("the team's method did not read its own message back")
                    records.append({"method": TEAM, "variant": variant, "message_bytes": size, "cover": cover,
                                    "cover_category": _category(used), "cover_ids": [t["id"] for t in used],
                                    "stego": stego, "message": secret, "password": password})
    for method in METHODS:
        picker = CoverPicker([t for t in quiet if t["category"] in method.pool], rng)
        for size in lengths:
            for _ in range(covers):
                secret = message(rng, size).encode()
                cover, used = picker.take(8 * (size + 1), method.bits_room)
                stego = method.hide(cover, secret)
                if method.reveal(stego) != secret:
                    raise AssertionError(f"{method.name} did not read its own message back")
                variant = (snow_placement(cover, stego) if method.hide is snow_hide
                           else selector_placement(cover) if method.hide is selectors_hide else "")
                records.append({"method": method.name, "variant": variant, "message_bytes": size, "cover": cover,
                                "cover_category": _category(used), "cover_ids": [t["id"] for t in used],
                                "stego": stego, "message": secret, "password": None})
    return records


def left_in(record: dict, text: str) -> str:
    """How much of the hidden message can still be read from `text`: "all", "part" (the reader gives a
    non-empty start of it, as when the wipe keeps the first variation selector after an emoji) or "none"."""
    try:
        if record["method"] == TEAM:
            got = text_stega.reveal(text, record["password"])
        else:
            got = next(m for m in METHODS if m.name == record["method"]).reveal(text)
    except ValueError:                       # TextStegoError is a ValueError too
        return "none"
    if got == record["message"]:
        return "all"
    return "part" if got and record["message"].startswith(got) else "none"


def message_gone(record: dict, text: str) -> bool:
    """True when the whole hidden message can no longer be read from `text`."""
    return left_in(record, text) != "all"


def measure_stego(records: list[dict]) -> list[dict]:
    rows = []
    for record in records:
        result = assess(record["stego"])
        left = left_in(record, detect.wipe_text(record["stego"])["text"])
        meant = "invisible characters" if record["method"] == TEAM else next(
            m.detector for m in METHODS if m.name == record["method"])
        rows.append({**{k: record[k] for k in ("method", "variant", "message_bytes", "cover_category", "cover_ids")},
                     "cover_chars": len(record["cover"]), "blind": result["blind"], "found": result["found"],
                     "fired": fired(result), "meant_detector": meant, "meant_level": result["levels"].get(meant, "?"),
                     "meant_detail": result["details"].get(meant, ""), "gone_after_wipe": left != "all",
                     "part_left_after_wipe": left == "part"})
    return rows


def measure_clean(clean: list[dict]) -> list[dict]:
    rows = []
    for item in clean:
        result = assess(item["text"])
        wiped = detect.wipe_text(item["text"])["text"]
        rows.append({**item, "blind": result["blind"], "found": result["found"], "fired": fired(result),
                     "details": [result["details"][n] for n, level in result["levels"].items() if level != "none"],
                     "wiped": wiped, "unchanged_by_wipe": wiped == item["text"]})
    return rows


def joined_documents(clean_rows: list[dict]) -> list[dict]:
    """Each hand-written category joined into one document (blank lines between its texts), as a test of length:
    the strong thresholds count signs, so a longer clean document of the same kind can reach "likely"."""
    rows = []
    for name, _ in HAND_WRITTEN:
        items = [r for r in clean_rows if r["category"] == name]
        gap = "\r\n\r\n" if all("\r\n" in r["text"] for r in items) else "\n\n"
        document = gap.join(r["text"] for r in items)
        result = assess(document)
        rows.append({"category": name, "texts_joined": len(items), "chars": len(document),
                     "single_texts_flagged": sum(r["blind"] != "none" for r in items),
                     "single_texts_likely": sum(r["blind"] == "likely" for r in items),
                     "joined_document": result["blind"], "signs": "; ".join(fired(result)) or "-"})
    return rows


def wipe_changes(clean_rows: list[dict]) -> list[dict]:
    """Every clean text the wipe changes, with each kind of change written out (before -> after)."""
    out = []
    for r in clean_rows:
        if r["unchanged_by_wipe"]:
            continue
        changes = []
        matcher = difflib.SequenceMatcher(None, r["text"], r["wiped"], autojunk=False)
        for op, i1, i2, j1, j2 in matcher.get_opcodes():
            change = f"'{shown(r['text'][i1:i2])}' -> '{shown(r['wiped'][j1:j2])}'"
            if op != "equal" and change not in changes:
                changes.append(change)
        out.append({"id": r["id"], "category": r["category"], "flagged": r["blind"],
                    "changes": "; ".join(changes), "text_start": shown(r["text"])})
    return out


# ===================================================================== tables

def wilson_upper(hits: int, total: int, z: float = Z) -> float:
    """Upper end of the 95% Wilson interval for a proportion hits / total."""
    if total == 0:
        return 1.0
    share = hits / total
    centre = share + z * z / (2 * total)
    spread = z * math.sqrt(share * (1 - share) / total + z * z / (4 * total * total))
    return min(1.0, (centre + spread) / (1 + z * z / total))


def _pct(hits: int, total: int) -> float:
    return round(100 * hits / total, 1) if total else 0.0


def _detector_counts(rows: list[dict]) -> str:
    counts = Counter(sign for row in rows for sign in row["fired"])
    return "; ".join(f"{sign}: {n}" for sign, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))) or "-"


def summarise_stego(rows: list[dict], keys=("method",)) -> list[dict]:
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        groups.setdefault(tuple(row[k] for k in keys), []).append(row)
    out = []
    for key, items in groups.items():
        n = len(items)
        likely = sum(r["blind"] == "likely" for r in items)
        flagged = sum(r["blind"] != "none" for r in items)
        uses = Counter(i for r in items for i in r["cover_ids"])
        out.append({**dict(zip(keys, key)), "stego_texts": n, "likely_pct": _pct(likely, n),
                    "possible_or_likely_pct": _pct(flagged, n), "found_own_format_pct": _pct(sum(r["found"] for r in items), n),
                    "missed": n - flagged - sum(r["found"] and r["blind"] == "none" for r in items),
                    "message_gone_after_wipe_pct": _pct(sum(r["gone_after_wipe"] for r in items), n),
                    "part_left_after_wipe_pct": _pct(sum(r["part_left_after_wipe"] for r in items), n),
                    "median_cover_chars": round(statistics.median(r["cover_chars"] for r in items)),
                    "clean_texts_used": len(uses), "most_uses_of_one_text": max(uses.values()),
                    "signs_given": _detector_counts(items)})
    return out


def methods_table(rows: list[dict]) -> list[dict]:
    """One row per method, followed by its variants (language and password, or where the data went)."""
    out = []
    for summary in summarise_stego(rows):
        out.append({"method": summary["method"], "variant": "all", **{k: v for k, v in summary.items() if k != "method"}})
        mine = [r for r in rows if r["method"] == summary["method"]]
        if len({r["variant"] for r in mine}) > 1:
            out += summarise_stego(mine, ("method", "variant"))
    return out


ALL_WRITTEN, ALL_FILES, MEAN_ROW = ("All hand-written texts", "All texts from the team's files",
                                    "Mean over the categories")


def summarise_clean(rows: list[dict]) -> list[dict]:
    """One row per category (with a 95% upper bound), then the hand-written texts and the team's files apart,
    and the plain mean over the categories. The summary rows get no bound: the categories are chosen strata,
    not a random sample, and a pooled rate would only reflect how many texts of each kind were chosen."""
    groups: dict[str, list[dict]] = {}
    for row in rows:
        groups.setdefault(row["category"], []).append(row)

    def line(name: str, items: list[dict], source: str, bound: bool) -> dict:
        n = len(items)
        likely = sum(r["blind"] == "likely" for r in items)
        flagged = sum(r["blind"] != "none" for r in items)
        return {"category": name, "source": source, "texts": n,
                "median_chars": round(statistics.median(len(r["text"]) for r in items)),
                "likely": likely, "likely_pct": _pct(likely, n), "possible_or_likely": flagged,
                "possible_or_likely_pct": _pct(flagged, n),
                "possible_or_likely_upper_95_pct": round(100 * wilson_upper(flagged, n), 1) if bound else "",
                "found_own_format": sum(r["found"] for r in items),
                "unchanged_by_wipe_pct": _pct(sum(r["unchanged_by_wipe"] for r in items), n),
                "false_alarm_signs": _detector_counts(items)}

    out = [line(name, items, items[0]["source"], True) for name, items in groups.items()]
    written = [r for r in rows if r["source"] == WRITTEN]
    files = [r for r in rows if r["source"] != WRITTEN]
    out.append(line(ALL_WRITTEN, written, f"{len({r['category'] for r in written})} categories", False))
    if files:
        out.append(line(ALL_FILES, files, f"{len({r['category'] for r in files})} categories", False))
    mean = {"category": MEAN_ROW, "source": f"{len(groups)} categories, each counted once"}
    for column in out[0]:
        if column.endswith("_pct") and column != "possible_or_likely_upper_95_pct":
            mean[column] = round(statistics.mean(row[column] for row in out[:len(groups)]), 1)
    out.append({column: mean.get(column, "") for column in out[0]})
    return out


def shown(text: str, limit: int = 110) -> str:
    """The start of a text for a CSV cell, with invisible and special characters written as <U+XXXX>."""
    out = []
    for ch in text[:limit]:
        if ch in "\r\n\t":
            out.append({"\r": "<CR>", "\n": "<LF>", "\t": "<TAB>"}[ch])
        elif unicodedata.category(ch) in ("Cf", "Zs") and ch != " " or 0xE0000 <= ord(ch) <= 0xE01EF \
                or 0xFE00 <= ord(ch) <= 0xFE0F:
            out.append(f"<U+{ord(ch):04X}>")
        else:
            out.append(ch)
    return "".join(out) + ("..." if len(text) > limit else "")


def false_alarm_rows(rows: list[dict]) -> list[dict]:
    return [{"id": r["id"], "category": r["category"], "blind": r["blind"], "signs": "; ".join(r["fired"]),
             "what_the_detector_says": " | ".join(r["details"]), "text_start": shown(r["text"])}
            for r in rows if r["blind"] != "none" or r["found"]]


def miss_rows(rows: list[dict]) -> list[dict]:
    """Stego texts that were not called "likely" and not found by the format check."""
    return [{"method": r["method"], "variant": r["variant"], "message_bytes": r["message_bytes"],
             "cover_category": r["cover_category"], "blind": r["blind"], "detector_meant_to_catch_it": r["meant_detector"],
             "its_level": r["meant_level"], "what_it_says": r["meant_detail"]}
            for r in rows if r["blind"] != "likely" and not r["found"]]


# ====================================================================== chart

def chart(stego_rows: list[dict], clean: list[dict]):
    """Left: detection rate per method (SNOW in its two cases). Right: false-alarm rate per clean category."""
    import matplotlib.pyplot as plt

    import charts

    methods = []
    for row in summarise_stego(stego_rows):
        if row["method"] == METHODS[0].name:
            snow = [r for r in stego_rows if r["method"] == row["method"]]
            for part in summarise_stego(snow, ("method", "variant")):
                where = "on inner line ends" if part["variant"].startswith("on line ends") else "after the text's end"
                methods.append({**part, "method": f"(b) SNOW, {where}"})
        else:
            methods.append(row)
    categories_shown = [r for r in clean if r["category"] != MEAN_ROW]
    figure, (left, right) = plt.subplots(1, 2, figsize=(14, 9.4), dpi=160, gridspec_kw={"width_ratios": [1, 1.15]})
    figure.patch.set_facecolor(charts.SURFACE)
    written = next(r for r in clean if r["category"] == ALL_WRITTEN)
    files = next((r for r in clean if r["category"] == ALL_FILES), {"texts": 0})
    figure.suptitle("7 of 8 hiding methods are caught 90-100% of the time; joiners inside Arabic words pass; "
                    "false alarms come from everyday characters", x=0.015, y=0.98, ha="left", va="top", fontsize=12.5,
                    fontweight="bold", color=charts.INK)
    figure.text(0.015, 0.945, f"detect.check_text on {sum(r['stego_texts'] for r in methods)} stego texts (messages of "
                f"1 to 64 bytes), {written['texts']} hand-written clean texts and {files['texts']} from the team's "
                "files. Dark = \"Hidden data is likely\", light = \"possible\" or \"likely\"", ha="left", va="top",
                fontsize=9.5, color=charts.INK_SECONDARY)
    panels = ((left, methods, "method", charts.BLUE, "Stego texts flagged by the blind detectors (%)",
               "Detection rate per hiding method"),
              (right, categories_shown, "category", charts.ORANGE,
               "Clean texts flagged (%): false alarms", "False-alarm rate per clean category (last two: summaries)"))
    for axes, rows, key, colour, xlabel, title in panels:
        axes.set_facecolor(charts.SURFACE)
        for side in ("top", "right"):
            axes.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            axes.spines[side].set_color(charts.AXIS)
        axes.grid(axis="x", color=charts.GRID, linewidth=0.8)
        axes.set_axisbelow(True)
        axes.tick_params(colors=charts.INK_MUTED, labelsize=9, length=0)
        labels = [f"{r[key]} ({r['stego_texts'] if key == 'method' else r['texts']})" for r in rows]
        y = np.arange(len(rows))[::-1]
        axes.barh(y, [r["possible_or_likely_pct"] for r in rows], color=colour, alpha=0.3, height=0.7,
                  label="possible or likely")
        axes.barh(y, [r["likely_pct"] for r in rows], color=colour, height=0.7, label="likely")
        for yy, r in zip(y, rows):
            axes.text(r["possible_or_likely_pct"] + 1, yy, f"{r['possible_or_likely_pct']:g}", va="center",
                      fontsize=8, color=charts.INK_SECONDARY)
        axes.set_yticks(y, labels, fontsize=8.5, color=charts.INK)
        axes.set_xlim(0, 108)
        axes.set_title(title, fontsize=10.5, color=charts.INK, loc="left")
        axes.set_xlabel(xlabel, fontsize=9, color=charts.INK_SECONDARY)
    figure.subplots_adjust(top=0.89, left=0.215, right=0.99, bottom=0.07, wspace=0.62)
    return charts.save(figure, common.RESULTS / "text_benchmark.png")


# ======================================================================= main

def run(seed: int = SEED, **options) -> dict:
    """The whole benchmark at full detail (records and per-text rows), without printing or saving."""
    rng = np.random.default_rng(seed)
    clean = clean_corpus()
    clean_rows = measure_clean(clean)
    quiet = {r["id"] for r in clean_rows if r["blind"] == "none" and not r["found"]}
    records = build_stego(clean, quiet, rng, **options)
    return {"clean": clean, "clean_rows": clean_rows, "records": records, "stego_rows": measure_stego(records)}


def main() -> dict[str, list[dict]]:
    import time

    start = time.time()
    data = run()
    counts = categories(data["clean"])
    print(f"Text-steganalysis benchmark: {len(data['clean'])} clean texts in {len(counts)} categories, "
          f"{len(data['records'])} stego texts by {len(METHOD_NAMES)} methods.")
    out = {
        "text_benchmark_methods": methods_table(data["stego_rows"]),
        "text_benchmark_lengths": summarise_stego(data["stego_rows"], ("method", "variant", "message_bytes")),
        "text_benchmark_clean": summarise_clean(data["clean_rows"]),
        "text_benchmark_joined": joined_documents(data["clean_rows"]),
        "text_benchmark_false_alarms": false_alarm_rows(data["clean_rows"]),
        "text_benchmark_wipe_changes": wipe_changes(data["clean_rows"]),
        "text_benchmark_misses": miss_rows(data["stego_rows"]),
    }
    titles = {
        "text_benchmark_methods": "Stego texts: share flagged per hiding method, then per variant (%)",
        "text_benchmark_lengths": "Stego texts by method, variant and message length (%)",
        "text_benchmark_clean": "Clean texts: false alarms per category, the two groups apart, and what the wipe changes",
        "text_benchmark_joined": "Each hand-written category joined into one longer document",
        "text_benchmark_false_alarms": "Every clean text that raised a sign, and the detector responsible",
        "text_benchmark_wipe_changes": "Every clean text the wipe changes, and how",
        "text_benchmark_misses": "Every stego text not called likely and not found, with the detector meant to catch it",
    }
    hidden = {"text_benchmark_methods": ("signs_given",),
              "text_benchmark_lengths": ("signs_given", "clean_texts_used", "most_uses_of_one_text"),
              "text_benchmark_clean": ("source", "false_alarm_signs"),
              "text_benchmark_false_alarms": ("what_the_detector_says", "text_start"),
              "text_benchmark_wipe_changes": ("text_start",),
              "text_benchmark_misses": ("cover_category", "detector_meant_to_catch_it", "what_it_says")}
    for name, rows in out.items():
        if not rows:
            rows = [{"note": "none"}]
            out[name] = rows
        common.write_table(name, rows)
        common.print_table(titles[name], rows, [c for c in rows[0] if c not in hidden.get(name, ())])
    chart(data["stego_rows"], out["text_benchmark_clean"])
    print(f"\nSaved results/text_benchmark_*.csv and results/text_benchmark.png ({time.time() - start:.0f} s)")
    return out


if __name__ == "__main__":
    main()
