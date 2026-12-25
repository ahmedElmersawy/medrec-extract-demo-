# Arabic lines for native review (stages 1–6, 22 Dec 2026)

Every Arabic line in the build, next to its English. `${…}` marks names, numbers and dates the app fills in.
Please check wording, gender (the app avoids gendered forms where it can), numbers and dates, and anything that reads as machine-translated.
116 interface words and 859 other lines.


## Interface words (`src/i18n.tsx`)

| Key | English | Arabic |
|---|---|---|
| appName | Medora | ميدورا |
| tabHome | Home | الرئيسية |
| tabRecords | Records | السجلات |
| tabAdd | Add | أضف |
| tabVisits | Visits | الزيارات |
| tabAsk | Ask | اسأل |
| yourRecord | Your record | سجلك |
| recordOf | ${n}'s record | سجل ${n} |
| viewing | You're viewing ${n}'s record | أنت تعرض سجل ${n} |
| switchP | Switch | تبديل |
| whoseRecord | Whose record? | سجل من؟ |
| you | You | أنت |
| daughter | Daughter | الابنة |
| father | Father | الأب |
| open | Open | مفتوح |
| addFamily | Add a family member | إضافة فرد من العائلة |
| close | Close | إغلاق |
| back | Back | رجوع |
| notifications | Notifications | الإشعارات |
| unreadN | ${n} unread | ${n} غير مقروءة |
| profile | Profile and settings | الملف الشخصي والإعدادات |
| changePerson | Change person. Open now: ${n} | تغيير الشخص. المفتوح الآن: ${n} |
| nextVisit | Next visit | الزيارة القادمة |
| prepareSummary | Prepare a 1-page summary | إعداد ملخص من صفحة واحدة |
| attention | Needs your attention | يحتاج إلى انتباهك |
| visitNoteFrom | Visit note from ${dr} | ملاحظة زيارة ${dr} |
| notInRecordYet | Not in the record until you check it | لا تُضاف إلى السجل قبل مراجعتك |
| needsCheck | Needs your check | تحتاج مراجعتك |
| rxCovers | ${med} prescription covers until ${d} | وصفة ${med} تكفي حتى ${d} |
| rxCoversFrom | From the prescription of ${d}: ${days} days | حسب وصفة ${d}: ${days} يومًا |
| allergies | Allergies | الحساسية |
| fromDoc | From: ${doc}, ${d} | المصدر: ${doc}، ${d} |
| recordVisit | Record a visit | تسجيل زيارة |
| recordHint | Everyone in the room is asked to agree first. | تُطلب أولًا موافقة كل الحاضرين. |
| latestResults | Latest results | أحدث النتائج |
| seeAllResults | See all results | كل النتائج |
| recentDocs | Recent documents | أحدث المستندات |
| viewAll | View all | عرض الكل |
| emptyHint | Add a lab result, prescription or visit summary to start. | يمكنك البدء بإضافة نتيجة تحليل أو وصفة أو ملخص زيارة. |
| addDoc | Add a document | إضافة مستند |
| segTimeline | Timeline | الجدول الزمني |
| segMeds | Medicines | الأدوية |
| segLabs | Lab results | التحاليل |
| summaryLabel | Plain-language summary | ملخص بلغة بسيطة |
| aiNote | Written by Medora's AI from this report. Check it against the page. | كتبه الذكاء الاصطناعي في ميدورا من هذا التقرير. يُرجى مقارنته بالصفحة. |
| panelTitle | Metabolic panel · ${d} | لوحة الأيض · ${d} |
| source | Source: ${lab} · page ${p} | المصدر: ${lab} · صفحة ${p} |
| openReport | Open the report | فتح التقرير |
| trendTitle | ${n} over 6 months | ${n} خلال 6 أشهر |
| lower | ${d} lower than ${when} (${v}) | أقل بمقدار ${d} مما كان ${when} (${v}) |
| higher | ${d} higher than ${when} (${v}) | أعلى بمقدار ${d} مما كان ${when} (${v}) |
| same | The same as ${when} | مثل ما كان ${when} |
| inMonth | in ${m} | في ${m} |
| onDate | on ${d} | في ${d} |
| bandNote | Shaded: the lab's range, ${r} | المنطقة المظللة: نطاق المختبر ${r} |
| resultsOn | Results · ${d} | النتائج · ${d} |
| resultsN | ${n} results | ${n} نتائج |
| labRange | Lab's range | نطاق المختبر |
| above | Above the lab's range | أعلى من نطاق المختبر |
| within | Within the lab's range | ضمن نطاق المختبر |
| below | Below the lab's range | أقل من نطاق المختبر |
| critical | Contact your doctor today | يُرجى التواصل مع طبيبك اليوم |
| printedFlag | The lab printed: ${f} | كتب المختبر: ${f} |
| chartLabel | ${n} results: ${pts} | نتائج ${n}: ${pts} |
| changeSince | Change since last time | التغير منذ المرة السابقة |
| measures | What this test measures | ماذا يقيس هذا التحليل |
| measuresSource | About this test: ${s}, U.S. National Library of Medicine | عن هذا التحليل: ${s}، المكتبة الوطنية الأمريكية للطب |
| whereFrom | Where this comes from | من أين جاءت هذه النتيجة |
| printedLine | The printed line | السطر المطبوع |
| addQ | Add to my questions | إضافة إلى أسئلتي |
| inQ | In your questions | ضمن أسئلتك |
| addedQ | Added to your questions for ${dr}, ${d} | أُضيف إلى أسئلتك لزيارة ${dr}، ${d} |
| removedQ | Removed from your questions | أُزيل من أسئلتك |
| undo | Undo | تراجع |
| medsCount | ${total} medicines: ${rx} prescribed, ${mine} added by ${self ? 'you' : n} | ${total} أدوية: ${rx} بوصفة طبية، و${mine} ${self ? 'أضفته بنفسك' :  |
| printedOnRx | Printed on the prescription: ${p} | مكتوب في الوصفة: ${p} |
| supply | The prescription covers until ${end} (${days} days from ${start}) | الوصفة تكفي حتى ${end} (${days} يومًا من ${start}) |
| searchRecords | Search your records | البحث في سجلاتك |
| recordsN | ${n} records | ${n} سجلًا |
| fAll | All | الكل |
| fLab | Lab results | التحاليل |
| fRx | Prescriptions | الوصفات |
| fVisit | Visits | الزيارات |
| fImaging | Imaging | الأشعة |
| fOther | Other | أخرى |
| noMatch | Nothing in the record matches “${q}”. | لا يوجد في السجل ما يطابق «${q}». |
| clearSearch | Clear the search | مسح البحث |
| lab | Lab result | نتيجة تحليل |
| prescription | Prescription | وصفة طبية |
| visit | Visit or hospital summary | ملخص زيارة أو مستشفى |
| imaging | Imaging | أشعة |
| other | Other | أخرى |
| addTitle | Add to the record | إضافة إلى السجل |
| forP | For: ${n} | لـ: ${n} |
| change | Change | تغيير |
| srcScan | Scan paper pages | تصوير أوراق |
| srcScanSub | Many pages become one document | عدة صفحات في مستند واحد |
| srcPhoto | Photo from your phone | صورة من هاتفك |
| srcPhotoSub | A picture you already took | صورة التقطتها من قبل |
| srcFile | PDF or file | ملف PDF أو غيره |
| srcFileSub | From Files, Drive or an email | من الملفات أو Drive أو البريد الإلكتروني |
| srcLink | Paste a link | لصق رابط |
| srcLinkSub | A results link from a lab or clinic | رابط نتائج من مختبر أو عيادة |
| srcHospital | Connect a hospital | ربط مستشفى |
| srcHospitalSub | Epic, Oracle Health or athenahealth portals | بوابات Epic وOracle Health وathenahealth |
| later | This screen is built in stage ${n} of the plan. Nothing here yet. | تُبنى هذه الشاشة في المرحلة ${n} من الخطة. لا يوجد شيء هنا بعد. |
| recording | Record a visit | تسجيل زيارة |
| visitNote | Visit note | ملاحظة الزيارة |
| brief | 1-page summary | ملخص من صفحة واحدة |
| notifications | Notifications | الإشعارات |
| settings | Profile and settings | الملف الشخصي والإعدادات |
| document | Document | المستند |
| addSource | Add a document | إضافة مستند |
| family | Add a family member | إضافة فرد من العائلة |
| visits | Visits | الزيارات |
| ask | Ask | اسأل |

## `src/App.tsx` (3)

| English | Arabic |
|---|---|
| Back | رجوع |
| This screen isn’t here | هذه الشاشة غير موجودة |
| Go to Home | الذهاب إلى الرئيسية |

## `src/chrome.tsx` (8)

| English | Arabic |
|---|---|
| You | أنت |
| Daughter | الابنة |
| Son | الابن |
| Father | الأب |
| Mother | الأم |
| Husband or wife | الزوج أو الزوجة |
| Family member | فرد من العائلة |
| You're offline. Saved records still open. New uploads and recordings wait and send later. | أنت غير متصل. السجلات المحفوظة متاحة. ما تضيفه أو تسجله الآن ينتظر ويُرسل لاحقًا. |

## `src/data.ts` (37)

| English | Arabic |
|---|---|
| Nadia Al-Mansoor | نادية المنصور |
| Nadia | نادية |
| Sarah Al-Mansoor | سارة المنصور |
| Sarah | سارة |
| Ahmed Al-Mansoor | أحمد المنصور |
| Ahmed | أحمد |
| Dr. Rami Haddad | د. رامي حداد |
| Dr. Layla Khoury | د. ليلى خوري |
| City Diagnostics | مختبر سيتي للتشخيص |
| Metabolic panel | لوحة الأيض |
| Prescription: Metformin and Atorvastatin | وصفة: Metformin و Atorvastatin |
| Endocrinology visit summary | ملخص زيارة الغدد الصماء |
| HbA1c result | نتيجة HbA1c |
| Annual check-up summary | ملخص الفحص السنوي |
| Prescription: Lisinopril | وصفة: Lisinopril |
| Lipid panel | تحليل الدهون |
| Eye exam report | تقرير فحص العين |
| Vision Plus Eye Clinic | عيادة فيجن بلس للعيون |
| Chest X-ray report | تقرير أشعة الصدر |
| City Imaging | سيتي للأشعة |
| Vaccination record | سجل التطعيمات |
| Fasting glucose | سكر الدم الصائم |
| The amount of sugar in your blood after not eating for at least 8 hours. | كمية السكر في الدم بعد الامتناع عن الأكل 8 ساعات على الأقل. |
| HbA1c | الهيموغلوبين السكري |
| Your average blood sugar over the past 2 to 3 months. | متوسط السكر في الدم خلال الشهرين أو الثلاثة الماضية. |
| LDL cholesterol | الكوليسترول منخفض الكثافة |
| The amount of LDL cholesterol in your blood. | كمية الكوليسترول منخفض الكثافة (LDL) في الدم. |
| eGFR (kidney filtering) | معدل الترشيح الكبيبي |
| An estimate of how well your kidneys filter your blood. | تقدير لمدى جودة ترشيح الكليتين للدم. |
| 500 mg, twice a day with meals | 500 mg، مرتين يوميًا مع الوجبات |
| 20 mg, once a day at night | 20 mg، مرة يوميًا في الليل |
| 10 mg, once a day | 10 mg، مرة يوميًا |
| 1000 IU, once a day | 1000 IU، مرة يوميًا |
| Penicillin | البنسلين |
| rash | طفح جلدي |
| Type 2 diabetes | السكري من النوع الثاني |
| Hyperlipidemia | ارتفاع دهون الدم |

## `src/lib/glossary.ts` (83)

| English | Arabic |
|---|---|
| Haemoglobin | الهيموغلوبين |
| Carries oxygen in your blood. | يحمل الأكسجين في الدم. |
| HbA1c (3-month sugar) | السكر التراكمي |
| Your average blood sugar over about 3 months. | متوسط سكر الدم خلال نحو 3 أشهر. |
| Blood sugar | سكر الدم |
| The sugar in your blood at the time of the test. | كمية السكر في الدم وقت التحليل. |
| HbF (fetal haemoglobin) | الهيموغلوبين الجنيني |
| A type of haemoglobin; often followed in sickle cell disease. | نوع من الهيموغلوبين يُتابع غالبًا في فقر الدم المنجلي. |
| Young red cells | الخلايا الشبكية |
| How fast your body makes new red blood cells. | مدى سرعة الجسم في صنع خلايا دم حمراء جديدة. |
| Ferritin (iron store) | مخزون الحديد (الفيريتين) |
| How much iron your body has stored. | كمية الحديد المخزنة في الجسم. |
| LDH | إنزيم LDH |
| An enzyme released when cells are damaged. | إنزيم يخرج عند تلف الخلايا. |
| Bilirubin | البيليروبين |
| A yellow substance from old red cells, cleared by the liver. | مادة صفراء من خلايا الدم القديمة يتخلص منها الكبد. |
| LDL cholesterol | كوليسترول LDL |
| Cholesterol that can build up in blood vessels. | كوليسترول قد يتراكم في الأوعية الدموية. |
| HDL cholesterol | كوليسترول HDL |
| Cholesterol that helps clear fat from the blood. | كوليسترول يساعد على إزالة الدهون من الدم. |
| Triglycerides | الدهون الثلاثية |
| A type of fat in the blood. | نوع من الدهون في الدم. |
| Creatinine (kidneys) | الكرياتينين (الكلى) |
| A waste product the kidneys remove. | فضلات تتخلص منها الكلى. |
| eGFR (kidney filtering) | معدل ترشيح الكلى |
| An estimate of how well your kidneys filter blood. | تقدير لمدى كفاءة الكلى في تنقية الدم. |
| Urine protein (ACR) | البروتين في البول |
| Protein in the urine, a check on the kidneys. | البروتين في البول، فحص للكلى. |
| Potassium | البوتاسيوم |
| A salt that helps your heart and muscles work. | ملح يساعد القلب والعضلات على العمل. |
| Sodium | الصوديوم |
| A salt that balances water in your body. | ملح يوازن الماء في الجسم. |
| INR (blood thinning) | سيولة الدم (INR) |
| How long your blood takes to clot; checked with warfarin. | مدة تجلط الدم؛ يُفحص مع الوارفارين. |
| NT-proBNP (heart strain) | هرمون إجهاد القلب |
| A hormone released when the heart works harder. | هرمون يُفرز عندما يعمل القلب بجهد أكبر. |
| White blood cells | كريات الدم البيضاء |
| Cells that fight infection. | خلايا تقاوم العدوى. |
| Red blood cells | كريات الدم الحمراء |
| Cells that carry oxygen. | خلايا تحمل الأكسجين. |
| Platelets | الصفائح الدموية |
| Cells that help blood clot. | خلايا تساعد على تجلط الدم. |
| Haematocrit | الهيماتوكريت |
| The share of your blood made of red cells. | نسبة خلايا الدم الحمراء في الدم. |
| Red cell size (MCV) | حجم الكرية الحمراء |
| The average size of your red blood cells. | متوسط حجم خلايا الدم الحمراء. |
| Haemoglobin per red cell | الهيموغلوبين في الكرية |
| How much haemoglobin each red cell carries. | كمية الهيموغلوبين في كل خلية حمراء. |
| Red cell size range (RDW) | تفاوت حجم الكريات |
| How much your red cells vary in size. | مدى اختلاف أحجام خلايا الدم الحمراء. |
| Neutrophils | العدلات |
| White cells that fight bacteria. | خلايا بيضاء تقاوم البكتيريا. |
| Lymphocytes | الخلايا اللمفاوية |
| White cells that fight viruses. | خلايا بيضاء تقاوم الفيروسات. |
| TSH (thyroid) | هرمون الغدة الدرقية |
| A hormone that controls the thyroid gland. | هرمون يتحكم في الغدة الدرقية. |
| Vitamin D | فيتامين د |
| A vitamin for bones and muscles. | فيتامين للعظام والعضلات. |
| ALT (liver) | إنزيم الكبد ALT |
| A liver enzyme. | إنزيم من الكبد. |
| AST (liver) | إنزيم الكبد AST |
| An enzyme found in the liver and muscles. | إنزيم في الكبد والعضلات. |
| Total cholesterol | الكوليسترول الكلي |
| All the cholesterol in your blood. | كل الكوليسترول في الدم. |
| Above the lab's range | أعلى من معدل المختبر |
| Below the lab's range | أقل من معدل المختبر |
| Within the lab's range | ضمن معدل المختبر |
| Sickle cell disease | فقر الدم المنجلي |
| An inherited blood condition where red cells can change shape and block blood flow. | مرض وراثي في الدم تتغير فيه أشكال الخلايا الحمراء وقد تسد مجرى الدم. |
| Avascular necrosis | نخر العظم اللاوعائي |
| Bone damage caused by poor blood supply to the bone. | تلف في العظم بسبب ضعف وصول الدم إليه. |
| Cholecystectomy | استئصال المرارة |
| An operation to remove the gallbladder. | عملية لإزالة المرارة. |
| Hypertension | ارتفاع ضغط الدم |
| High blood pressure. | ضغط دم مرتفع. |
| Diabetes | السكري |
| A condition where blood sugar stays too high. | حالة يبقى فيها سكر الدم مرتفعًا. |
| GERD (acid reflux) | ارتجاع المريء |
| Stomach acid coming back up into the food pipe. | رجوع حمض المعدة إلى المريء. |
| Hydroxyurea | هيدروكسي يوريا |
| A medicine often used in sickle cell disease to reduce pain crises. | دواء يُستخدم غالبًا في فقر الدم المنجلي لتقليل نوبات الألم. |
| Folic acid | حمض الفوليك |
| A B vitamin the body needs to make new cells. | فيتامين ب يحتاجه الجسم لصنع خلايا جديدة. |

## `src/lib/redflags.ts` (12)

| English | Arabic |
|---|---|
| chest pain or pressure | ألم أو ضغط في الصدر |
| trouble breathing | صعوبة في التنفس |
| signs of a stroke | علامات جلطة دماغية |
| fainting | الإغماء |
| heavy bleeding | نزيف شديد |
| a seizure | نوبة تشنج |
| a severe allergic reaction | حساسية شديدة |
| thoughts of self-harm | أفكار إيذاء النفس |
| Saudi Red Crescent | الهلال الأحمر السعودي |
| MOH 937 line | خط وزارة الصحة 937 |
| Emergency services | خدمات الطوارئ |
| 988 Suicide & Crisis Lifeline | خط 988 للأزمات |

## `src/screens/Account.tsx` (192)

| English | Arabic |
|---|---|
| Step ${step[0]} of ${step[1]} | الخطوة ${step[0]} من ${step[1]} |
| Your family’s health papers, in one place | أوراق عائلتك الصحية في مكان واحد |
| Add lab results and prescriptions, record what the doctor says, and take a 1-page summary to your next visit. | أضف نتائج التحاليل والوصفات، وسجّل ما يقوله الطبيب، وخذ ملخصًا من صفحة واحدة إلى زيارتك القادمة. |
| Get started | ابدأ |
| I already have an account | لدي حساب بالفعل |
| Look around with a sample record | تجوّل بسجل تجريبي |
| Skip | تخطٍّ |
| Page ${i + 1} of 3 | الصفحة ${i + 1} من 3 |
| Next | التالي |
| Create my account | إنشاء حسابي |
| Back | رجوع |
| Please sign in again | يُرجى تسجيل الدخول مجددًا |
| Sign in or create an account | سجّل الدخول أو أنشئ حسابًا |
| You were signed out to keep the record safe. Nothing was lost. | سُجّل خروجك للحفاظ على أمان السجل. لم يُفقد شيء. |
| We send you a code. There is no password to remember. | نرسل لك رمزًا. لا توجد كلمة مرور لتتذكرها. |
| Send the code by | أرسل الرمز عبر |
| Email | البريد الإلكتروني |
| Text message | رسالة نصية |
| Email address | البريد الإلكتروني |
| Mobile number | رقم الجوال |
| Send the code | إرسال الرمز |
| Enter the code | أدخل الرمز |
| We sent a 6-digit code to | أرسلنا رمزًا من 6 أرقام إلى |
| Change the number | تغيير الرقم |
| Change the email | تغيير البريد |
| This test build sends no messages. The code is ${TEST_CODE}. | نسخة التجربة هذه لا ترسل رسائل. الرمز هو ${TEST_CODE}. |
| Code | الرمز |
| That code is not right. Check it and try again. | هذا الرمز غير صحيح. تحقق منه وأعد المحاولة. |
| This code has expired. Ask for a new one. | انتهت صلاحية هذا الرمز. اطلب رمزًا جديدًا. |
| Continue | متابعة |
| Send a new code in ${wait} s | إرسال رمز جديد بعد ${fmt.int(wait)} ث |
| Send a new code | إرسال رمز جديد |
| Text size | حجم النص |
| Standard | عادي |
| Large | كبير |
| Larger | أكبر |
| Largest | الأكبر |
| Preview | معاينة |
| HbA1c 5.9 % on 14 December 2026 | ⁦HbA1c 5.9 %⁩ في 14 ديسمبر 2026 |
| Bold text | نص عريض |
| About you | عنك |
| Your name | اسمك |
| Date of birth (optional) | تاريخ الميلاد (اختياري) |
| Shown on the summary you give a doctor. | يظهر في الملخص الذي تعطيه للطبيب. |
| Where do you live? | أين تعيش؟ |
| Saudi Arabia | السعودية |
| Emergency number 997 | رقم الطوارئ 997 |
| United States | الولايات المتحدة |
| Emergency number 911 | رقم الطوارئ 911 |
| Each choice is saved with its wording and the time. You can change it at any time in Settings. | يُحفظ كل اختيار مع نصه ووقته. يمكنك تغييره في أي وقت من الإعدادات. |
| Your choices | اختياراتك |
| All of these are off. Turn on only what you want. Medora works without AI, but it can’t read documents for you. | كل هذه الخيارات متوقفة. فعّل ما تريده فقط. يعمل ميدورا دون ذكاء اصطناعي، لكنه لا يستطيع قراءة المستندات عنك. |
| 4 to 6 digits | من 4 إلى 6 أرقام |
| Choose a PIN for Medora | اختر رمز PIN لميدورا |
| Not now | ليس الآن |
| Medora asks for it when you open the app after 5 minutes away. | يطلبه ميدورا عند فتح التطبيق بعد غياب 5 دقائق. |
| Enter the PIN again | أدخل رمز PIN مرة أخرى |
| The two PINs are different. Start again. | الرمزان مختلفان. ابدأ من جديد. |
| Use Face ID or your fingerprint? | استخدام Face ID أو بصمة الإصبع؟ |
| Instead of typing the PIN each time. The PIN still works. | بدلًا من كتابة الرمز كل مرة. يبقى الرمز صالحًا. |
| Turn it on | تفعيله |
| Enter your PIN | أدخل رمز PIN |
| That PIN is not right. | رمز PIN غير صحيح. |
| Use Face ID or fingerprint | استخدام Face ID أو البصمة |
| I forgot my PIN | نسيت رمز PIN |
| After 3 wrong tries, you can sign in again with a code instead. | بعد 3 محاولات خاطئة، يمكنك تسجيل الدخول مجددًا برمز. |
| Sign in again to choose a new PIN | سجّل الدخول مجددًا لاختيار رمز جديد |
| Your record stays on this phone. We send a code to | يبقى سجلك على هذا الهاتف. نرسل رمزًا إلى |
| Profile and settings | الملف الشخصي والإعدادات |
| Family | العائلة |
| Add a family member | إضافة فرد من العائلة |
| Reading and language | القراءة واللغة |
| Language | اللغة |
| Where you live | مكان إقامتك |
| Emergency 997 · mental health 937 | الطوارئ 997 · الصحة النفسية 937 |
| Emergency 911 · crisis line 988 | الطوارئ 911 · خط الأزمات 988 |
| Notifications | الإشعارات |
| New results | نتائج جديدة |
| Visit notes ready to check | ملاحظات زيارة جاهزة للمراجعة |
| Appointment reminders | تذكير بالمواعيد |
| The message never shows health details. | لا تُظهر الرسالة أي معلومات صحية. |
| Privacy and security | الخصوصية والأمان |
| Privacy choices | خيارات الخصوصية |
| PIN and Face ID | رمز PIN وFace ID |
| PIN on | الرمز مفعّل |
| Off | متوقف |
| Download my data | تنزيل بياناتي |
| Delete my account | حذف حسابي |
| Help | المساعدة |
| Help and questions | المساعدة والأسئلة |
| Test build | نسخة التجربة |
| Reading is set up | القراءة مفعّلة |
| Reading not set up | القراءة غير مفعّلة |
| A sample record is loaded | تم تحميل سجل تجريبي |
| Nadia’s record is made up, to show how Medora works. | سجل نادية مُختلق لإظهار طريقة عمل ميدورا. |
| Sample record removed | أُزيل السجل التجريبي |
| Remove the sample record | إزالة السجل التجريبي |
| Sign out | تسجيل الخروج |
| Sign out of all devices (${st.account.devices}) | تسجيل الخروج من كل الأجهزة (${st.account.devices}) |
| Sign out on this phone? | تسجيل الخروج على هذا الهاتف؟ |
| Sign out on every device? | تسجيل الخروج على كل الأجهزة؟ |
| The record stays in your account. You sign in again with a code. | يبقى السجل في حسابك. تسجّل الدخول مجددًا برمز. |
| Cancel | إلغاء |
| test build | نسخة تجربة |
| Hide the history | إخفاء السجل |
| See every choice you made | عرض كل اختياراتك |
| on | مفعّل |
| off | متوقف |
| wording version | إصدار النص |
| No choices yet. | لا توجد اختيارات بعد. |
| Choose a new PIN | اختر رمزًا جديدًا |
| Ask for a PIN | طلب رمز PIN |
| When you open Medora after 5 minutes away. | عند فتح ميدورا بعد غياب 5 دقائق. |
| Face ID or fingerprint | Face ID أو البصمة |
| Face ID and fingerprint are not available in this browser. | Face ID والبصمة غير متاحين في هذا المتصفح. |
| Change the PIN | تغيير الرمز |
| Lock Medora now | قفل ميدورا الآن |
| One file with everything in your account: people, documents’ details, what was read, medicines, visits, summaries and your privacy choices. Page pictures and recordings stay on this phone. | ملف واحد بكل ما في حسابك: الأشخاص، وتفاصيل المستندات، وما قُرئ، والأدوية، والزيارات، والملخصات، واختيارات الخصوصية. صور الصفحات والتسجيلات تبقى على هذا الهاتف. |
| Download the file | تنزيل الملف |
| The file is in your downloads | الملف في مجلد التنزيلات |
| Keep it somewhere safe: it has health details. | احفظه في مكان آمن، ففيه معلومات صحية. |
| Everything is deleted: every person’s record, documents, recordings, summaries and links. This can’t be undone. You may want to download your data first. | يُحذف كل شيء: سجل كل شخص، والمستندات، والتسجيلات، والملخصات، والروابط. لا يمكن التراجع عن ذلك. قد ترغب في تنزيل بياناتك أولًا. |
| I understand everything will be deleted | أفهم أن كل شيء سيُحذف |
| Delete everything | حذف كل شيء |
| Reading documents, visit notes and AI answers need the test access code. It is kept only until you close this tab. | تحتاج قراءة المستندات وملاحظات الزيارات وإجابات الذكاء الاصطناعي إلى رمز التجربة. يُحفظ فقط حتى تغلق هذه الصفحة. |
| Forget the code | نسيان الرمز |
| Test access code | رمز التجربة |
| Save | حفظ |
| Sample record | السجل التجريبي |
| Load the sample record | تحميل السجل التجريبي |
| I am ${name}'s parent or legal guardian. | أنا والد ${name} أو وليّ أمره القانوني. |
| ${name} agreed that I keep their health record in Medora. | وافق ${name} على أن أحتفظ بسجله الصحي في ميدورا. |
| ${name.trim().split(/\s+/)[0]} was added | أُضيف ${name.trim().split(/\s+/)[0]} |
| Their name | الاسم |
| They are your | صلة القرابة |
| Date of birth | تاريخ الميلاد |
| I am their parent or legal guardian | أنا والده أو وليّ أمره القانوني |
| They agreed that I keep their record | وافق على أن أحتفظ بسجله |
| They are under 18. | عمره أقل من 18 عامًا. |
| They can ask you to stop at any time. Their agreement is saved with the date. | يمكنه أن يطلب منك التوقف في أي وقت. تُحفظ موافقته مع التاريخ. |
| Add | إضافة |
| This person is no longer in Medora. | لم يعد هذا الشخص في ميدورا. |
| Document added: ${d.title.en} | أُضيف مستند: ${d.title.ar} |
| Visit recorded | سُجّلت زيارة |
| Summary made | أُعدّ ملخص |
| Agreement saved | حُفظت الموافقة |
| Agreement withdrawn | سُحبت الموافقة |
| Recording agreed | تمت الموافقة على التسجيل |
| ${l(p.short)}'s record was removed | أُزيل سجل ${l(p.short)} |
| You are their parent or guardian | أنت والده أو وليّ أمره |
| They agreed to share their record with you | وافق على مشاركة سجله معك |
| No agreement saved | لا توجد موافقة محفوظة |
| Saved on | حُفظت في |
| Open ${l(p.short)}'s record | فتح سجل ${l(p.short)} |
| Activity | النشاط |
| Nothing yet. | لا شيء بعد. |
| Manage | إدارة |
| They asked to stop sharing | طلب إيقاف المشاركة |
| Remove ${l(p.short)} from Medora | إزالة ${l(p.short)} من ميدورا |
| Stop sharing and delete their record? | إيقاف المشاركة وحذف سجله؟ |
| Remove ${l(p.short)} and delete their record? | إزالة ${l(p.short)} وحذف سجله؟ |
| Their documents, visits and summaries are deleted from your account. This can’t be undone. | تُحذف مستنداته وزياراته وملخصاته من حسابك. لا يمكن التراجع عن ذلك. |
| Delete | حذف |
| Mark all as read | تعليم الكل كمقروء |
| not read | غير مقروء |
| New | جديد |
| No notifications. | لا توجد إشعارات. |
| Messages on your lock screen never show health details. | الرسائل على شاشة القفل لا تُظهر أي معلومات صحية. |
| Add any paper | أضف أي ورقة |
| Take a picture, choose a PDF, or paste a link. You check what Medora read before it is saved. | صوّر الورقة أو اختر ملف PDF أو الصق رابطًا. تراجع ما قرأه ميدورا قبل حفظه. |
| Remember the visit | تذكّر الزيارة |
| With everyone’s agreement, record the visit and get a note you check line by line. | بموافقة الجميع، سجّل الزيارة واحصل على ملاحظة تراجعها سطرًا سطرًا. |
| For the whole family | للعائلة كلها |
| Keep a record for a child or a parent, with their agreement, and switch in one tap. | احتفظ بسجل لطفل أو لأحد الوالدين، بموافقته، وانتقل بينها بلمسة واحدة. |
| ar | العربية |
| arabic | ٠١٢٣٤٥٦٧٨٩ |
| Keep documents | حفظ المستندات |
| AI reading and answers | القراءة والإجابة بالذكاء الاصطناعي |
| Processing outside my region | المعالجة خارج منطقتي |
| Visit recording agreed | الموافقة على تسجيل زيارة |
| Family sharing agreed | الموافقة على مشاركة العائلة |
| Family sharing withdrawn | سحب موافقة مشاركة العائلة |
| How does Medora read a document? | كيف يقرأ ميدورا المستند؟ |
| AI reads the page and lists the results, medicines and allergies it finds. You compare each line with the page and fix anything wrong. Nothing is saved until you do. | يقرأ الذكاء الاصطناعي الصفحة ويعدّد النتائج والأدوية والحساسية التي يجدها. تقارن كل سطر بالصفحة وتصحح أي خطأ. لا يُحفظ شيء قبل ذلك. |
| Why doesn’t Medora say what a result means? | لماذا لا يقول ميدورا ماذا تعني النتيجة؟ |
| Only your doctor can say what a result means for you. Medora shows the value, the range the lab printed and any flag the lab printed, exactly as they are. | وحده طبيبك يستطيع أن يقول ماذا تعني النتيجة لك. يعرض ميدورا القيمة والنطاق الذي طبعه المختبر وأي علامة طبعها، كما هي تمامًا. |
| Who can see my record? | من يستطيع رؤية سجلي؟ |
| Only you, on the devices where you signed in. A doctor sees a summary only if you send a link and its code, and only until the link ends or you turn it off. | أنت فقط، على الأجهزة التي سجّلت الدخول عليها. لا يرى الطبيب الملخص إلا إذا أرسلت له رابطًا ورمزه، وحتى ينتهي الرابط أو توقفه. |
| Is it legal to record my visit? | هل يجوز تسجيل زيارتي؟ |
| Always ask first. Medora starts recording only after you confirm everyone agreed, and saves that agreement with the visit. | اسأل دائمًا أولًا. لا يبدأ ميدورا التسجيل إلا بعد أن تؤكد موافقة الجميع، ويحفظ تلك الموافقة مع الزيارة. |
| What if it’s an emergency? | ماذا لو كانت حالة طارئة؟ |
| Medora is not for emergencies. In Saudi Arabia call 997; for mental health, 937. In the United States call 911; for a crisis, 988. | ميدورا ليس للطوارئ. في السعودية اتصل بـ 997، وللصحة النفسية 937. في الولايات المتحدة اتصل بـ 911، وللأزمات 988. |

## `src/screens/Add.tsx` (161)

| English | Arabic |
|---|---|
| Medora needs the camera | يحتاج ميدورا إلى الكاميرا |
| To take pictures of your paper pages. The pictures stay on this phone until you choose to read them. Your phone will ask you next. | لتصوير أوراقك. تبقى الصور على هذا الهاتف حتى تختار قراءتها. سيسألك هاتفك بعد ذلك. |
| Medora needs your photos | يحتاج ميدورا إلى صورك |
| Only the picture you choose is used. Medora does not see your other photos. | تُستخدم الصورة التي تختارها فقط. لا يرى ميدورا صورك الأخرى. |
| Choose a file | اختيار ملف |
| Only the file you choose is used. PDF and photos work best. | يُستخدم الملف الذي تختاره فقط. ملفات PDF والصور هي الأفضل. |
| Continue | متابعة |
| Not now | ليس الآن |
| The camera is not allowed | الكاميرا غير مسموح بها |
| Photos are not allowed | الصور غير مسموح بها |
| To allow it, open your phone’s Settings, find your browser or Medora, and turn on the camera. Then come back here. | للسماح بها، افتح إعدادات الهاتف، واختر المتصفح أو ميدورا، وفعّل الكاميرا، ثم عد إلى هنا. |
| Choose a photo or file instead | اختيار صورة أو ملف بدلًا من ذلك |
| Scanned page ${i + 1} | صفحة ${i + 1} |
| Scan paper pages | تصوير أوراق |
| Camera view | عرض الكاميرا |
| Hold the phone flat above the page | أمسك الهاتف فوق الورقة بشكل مستوٍ |
| Take page ${pages.length + 1} | تصوير الصفحة ${fmt.int(pages.length + 1)} |
| Take a picture | التقاط صورة |
| ${pages.length} ${pages.length === 1 ? 'page' : 'pages'} so far | ${fmt.int(pages.length)} صفحات حتى الآن |
| Page ${i + 1} | الصفحة ${i + 1} |
| Page ${i + 1} | الصفحة ${fmt.int(i + 1)} |
| Move earlier | تقديم |
| Move later | تأخير |
| Delete this page | حذف هذه الصفحة |
| Save as one document (${pages.length} ${pages.length === 1 ? 'page' : 'pages'}) | حفظ كمستند واحد (${fmt.int(pages.length)} صفحات) |
| The picture is blurry. | الصورة غير واضحة. |
| There is a bright reflection on the page. | يوجد لمعان قوي على الورقة. |
| The picture is too dark. | الصورة مظلمة جدًا. |
| No writing can be seen. | لا تظهر أي كتابة. |
| Part of the page is cut off. | جزء من الورقة مقطوع. |
| Medora may not read it correctly. | قد لا يقرؤها ميدورا بشكل صحيح. |
| Take it again | التقطها مرة أخرى |
| Use it anyway | استخدامها على أي حال |
| Photo from your phone | صورة من هاتفك |
| PDF or file | ملف PDF أو غيره |
| Choose the document on your phone. | اختر المستند من هاتفك. |
| Choose a photo | اختيار صورة |
| Opening the document on this phone… | جارٍ فتح المستند على هذا الهاتف… |
| This PDF has a password | ملف PDF هذا محمي بكلمة مرور |
| Open it on your phone, save a copy without the password, then add that copy. | افتحه على هاتفك واحفظ نسخة دون كلمة مرور، ثم أضف تلك النسخة. |
| Medora can't open this kind of file | لا يستطيع ميدورا فتح هذا النوع من الملفات |
| PDF files and photos (JPG, PNG, HEIC) work. | تعمل ملفات PDF والصور (JPG وPNG وHEIC). |
| This file is too large | هذا الملف كبير جدًا |
| The limit is 25 MB. Try a photo of each page instead. | الحد الأقصى 25 MB. جرّب تصوير كل صفحة بدلًا من ذلك. |
| This file is empty | هذا الملف فارغ |
| Choose the file again, or take a picture of the paper. | اختر الملف مرة أخرى، أو صوّر الورقة. |
| This file can't be opened | تعذّر فتح هذا الملف |
| It may be damaged. Download it again and add the new copy. | قد يكون تالفًا. نزّله مرة أخرى وأضف النسخة الجديدة. |
| Nothing readable was found | لم يُعثر على شيء يمكن قراءته |
| Take a clearer picture in bright light, with the whole page in view. | التقط صورة أوضح في إضاءة قوية تظهر فيها الصفحة كاملة. |
| No health details were found | لم يُعثر على معلومات صحية |
| This may not be a medical document. Check that you chose the right one. | قد لا يكون هذا مستندًا طبيًا. تأكد أنك اخترت المستند الصحيح. |
| No connection | لا يوجد اتصال |
| The document is kept on this phone and will be sent when you are back online. | المستند محفوظ على هذا الهاتف وسيُرسل عند عودة الاتصال. |
| Medora couldn't read it this time | لم يتمكن ميدورا من قراءته هذه المرة |
| Nothing was saved. Try again in a minute. | لم يُحفظ شيء. أعد المحاولة بعد دقيقة. |
| Reading is turned off | القراءة متوقفة |
| You turned off AI reading, so the document was saved without reading it. You can turn reading on in Settings. | أوقفت القراءة بالذكاء الاصطناعي، لذلك حُفظ المستند دون قراءته. يمكنك تشغيلها من الإعدادات. |
| Reading is not set up in this test build | القراءة غير مفعّلة في نسخة التجربة هذه |
| Enter the test access code in Settings › Test build to read real documents. You can see how checking works with the sample page. | أدخل رمز التجربة في الإعدادات › نسخة التجربة لقراءة مستندات حقيقية. ويمكنك رؤية طريقة المراجعة بالصفحة التجريبية. |
| Use the sample page | استخدام الصفحة التجريبية |
| Open the record | فتح السجل |
| Try again | أعد المحاولة |
| Back | رجوع |
| Nothing was chosen. | لم يُختر شيء. |
| Reading ${short}'s document. You can keep using Medora. | جارٍ قراءة مستند ${short}. يمكنك متابعة استخدام ميدورا. |
| Is this the right document? | هل هذا هو المستند الصحيح؟ |
| First page | الصفحة الأولى |
| No picture for this kind of file. | لا توجد صورة لهذا النوع من الملفات. |
| Scanned pages | صفحات مصوّرة |
| ${total} ${total === 1 ? 'page' : 'pages'} | ${total} صفحات |
| This document may already be in the record | قد يكون هذا المستند في السجل بالفعل |
| It matches “${dup.title.en}” from ${dup.date}. You can still add it. | يطابق «${dup.title.ar}» بتاريخ ${dup.date}. يمكنك إضافته مع ذلك. |
| What kind of document is it? | ما نوع المستند؟ |
| Medora’s guess | تخمين ميدورا |
| Read this document | قراءة هذا المستند |
| Nothing joins the record until you check what was read. | لا يُضاف شيء إلى السجل قبل أن تراجع ما قُرئ. |
| This document is no longer being added. | لم يعد هذا المستند قيد الإضافة. |
| Uploading… ${Math.round(j.progress * 100)}% | جارٍ الرفع… ${Math.round(j.progress * 100)}% |
| Reading. This takes about a minute. | جارٍ القراءة. يستغرق ذلك دقيقة تقريبًا. |
| You can leave this screen. A row on Home shows when it is ready. | يمكنك مغادرة هذه الشاشة. سيظهر سطر في الرئيسية عندما يصبح جاهزًا. |
| Waiting for a connection | بانتظار الاتصال |
| It will send by itself when you are back online. | سيُرسل تلقائيًا عند عودة الاتصال. |
| Remove it | إزالته |
| Nothing is waiting to be checked. | لا يوجد شيء بانتظار المراجعة. |
| Saved to ${short}'s record | حُفظ في سجل ${short} |
| Result | نتيجة |
| Medicine | دواء |
| Allergy | حساسية |
| Condition | حالة صحية |
| Check what was read | راجع ما قُرئ |
| Compare each line with the page. Nothing joins ${short}'s record until you save. | قارن كل سطر بالصفحة. لا يُضاف شيء إلى سجل ${short} قبل الحفظ. |
| The paper says “${j.nameOnPaper}” | مكتوب في الورقة «${j.nameOnPaper}» |
| This is ${short}'s record. Is the document for ${short}? | هذا سجل ${short}. هل المستند يخص ${short}؟ |
| Yes, it is for ${short} | نعم، يخص ${short} |
| Choose another person | اختيار شخص آخر |
| The real page | الصفحة الحقيقية |
| Page 1 of the document | الصفحة 1 من المستند |
| ${pending} left to check | بقي ${fmt.int(pending)} للمراجعة |
| All checked | تمت مراجعة الكل |
| page ${v.page} | صفحة ${fmt.int(v.page)} |
| show on the page | إظهار في الصفحة |
| Range | النطاق |
| Printed flag | العلامة المطبوعة |
| Medora read | قرأ ميدورا |
| The value printed on the page | القيمة المطبوعة في الصفحة |
| Save the fix | حفظ التصحيح |
| Cancel | إلغاء |
| Looks right | صحيح |
| Fix | تصحيح |
| Remove | إزالة |
| Fixed | صُحّح |
| Removed | أُزيل |
| Change | تغيير |
| Save to ${short}'s record | حفظ في سجل ${short} |
| Document from a link | مستند من رابط |
| Paste a link | لصق رابط |
| Paste the results link | الصق رابط النتائج |
| The link your lab or clinic sent by message or email. Medora never asks for that site’s password. | الرابط الذي أرسله المختبر أو العيادة برسالة أو بريد. لا يطلب ميدورا كلمة مرور ذلك الموقع أبدًا. |
| Link | الرابط |
| This site needs you to sign in | هذا الموقع يتطلب تسجيل الدخول |
| Sign in on that site yourself, download the PDF there, then add it here with “PDF or file”. | سجّل الدخول في ذلك الموقع بنفسك، ونزّل ملف PDF منه، ثم أضفه هنا من «ملف PDF أو غيره». |
| Add the PDF | إضافة ملف PDF |
| Medora couldn't open the link | تعذّر على ميدورا فتح الرابط |
| Medora doesn't open this kind of link | لا يفتح ميدورا هذا النوع من الروابط |
| Download the document there, then add it with “PDF or file”. | نزّل المستند من هناك، ثم أضفه من «ملف PDF أو غيره». |
| This is not a safe link | هذا ليس رابطًا آمنًا |
| Medora only opens links that start with https://. | يفتح ميدورا فقط الروابط التي تبدأ بـ https://. |
| Opening the link… | جارٍ فتح الرابط… |
| Get the document | جلب المستند |
| Connect a hospital | ربط مستشفى |
| Which patient portal does your hospital use? | ما بوابة المرضى التي يستخدمها مستشفاك؟ |
| Medora connects only to these portals, in the United States. You sign in on the hospital’s own page; Medora never sees your password. | يتصل ميدورا بهذه البوابات فقط، في الولايات المتحدة. تسجّل الدخول في صفحة المستشفى نفسه، ولا يرى ميدورا كلمة مرورك أبدًا. |
| Search | بحث |
| No portal matches. Ask your hospital for a PDF and add it as a file. | لا توجد بوابة مطابقة. اطلب من المستشفى ملف PDF وأضفه كملف. |
| What should come to Medora? | ما الذي يُنقل إلى ميدورا؟ |
| Lab results | نتائج التحاليل |
| Medicines | الأدوية |
| Visit summaries | ملخصات الزيارات |
| Allergies and conditions | الحساسية والحالات |
| Everything that arrives waits for your check, like any document. | كل ما يصل ينتظر مراجعتك، مثل أي مستند. |
| Sign in on ${portal.name} | تسجيل الدخول في ${portal.name} |
| Not available in this test build | غير متاح في نسخة التجربة هذه |
| Medora is not yet registered with ${portal.name}, so its sign-in page can't open. Ask the hospital for a PDF and add it as a file. | لم يُسجَّل ميدورا بعد لدى ${portal.name}، لذلك لا تفتح صفحة تسجيل الدخول. اطلب من المستشفى ملف PDF وأضفه كملف. |
| Add a PDF instead | إضافة ملف PDF بدلًا من ذلك |
| Getting your records for the first time. This can take a few minutes. | جارٍ جلب سجلاتك لأول مرة. قد يستغرق ذلك بضع دقائق. |
| Connected to ${portal.name} | متصل بـ ${portal.name} |
| Last update ${fmt.date('2026-12-21')}. 3 documents are waiting for your check. | آخر تحديث ${fmt.date('2026-12-21')}. 3 مستندات بانتظار مراجعتك. |
| Disconnect | قطع الاتصال |
| The update didn’t finish | لم يكتمل التحديث |
| Nothing was lost. Try again later. | لم يُفقد شيء. أعد المحاولة لاحقًا. |
| Access has ended | انتهت صلاحية الوصول |
| The hospital asks you to sign in again every few months. Your saved records stay. | يطلب المستشفى تسجيل الدخول مجددًا كل بضعة أشهر. تبقى سجلاتك المحفوظة. |
| Sign in again | تسجيل الدخول مجددًا |
| Added by you | أضفته بنفسك |
| A document is ready to check | مستند جاهز للمراجعة |
| Open Medora to check it. | افتح ميدورا لمراجعته. |
| From a document you added | من مستند أضفته |
| Hospitals and clinics that use Epic | المستشفيات والعيادات التي تستخدم Epic |
| Hospitals that use Oracle Health (Cerner) | المستشفيات التي تستخدم Oracle Health (Cerner) |
| Clinics that use athenahealth | العيادات التي تستخدم athenahealth |

## `src/screens/Ask.tsx` (40)

| English | Arabic |
|---|---|
| Ask | اسأل |
| Past questions | الأسئلة السابقة |
| Medora is not a doctor | ميدورا ليس طبيبًا |
| It answers only from the documents in ${short}'s record, shows where each answer comes from, and can be wrong. | يجيب فقط من المستندات في سجل ${short}، ويُظهر مصدر كل إجابة، وقد يخطئ. |
| AI answers are turned off | إجابات الذكاء الاصطناعي متوقفة |
| Medora can still answer simple questions from the record. Turn AI on in Settings › Privacy for the rest. | لا يزال ميدورا يجيب عن الأسئلة البسيطة من السجل. فعّل الذكاء الاصطناعي من الإعدادات › الخصوصية لبقية الأسئلة. |
| Open privacy settings | فتح إعدادات الخصوصية |
| You could ask | يمكنك أن تسأل |
| Your question | سؤالك |
| Ask about ${short}'s record | اسأل عن سجل ${short} |
| Send | إرسال |
| I’m safe. Close this | أنا بخير. إغلاق |
| Medora’s word list, not about your result | من قائمة كلمات ميدورا، وليس عن نتيجتك |
| Looking in the record… | جارٍ البحث في السجل… |
| No connection | لا يوجد اتصال |
| Ask again when you are back online. | اسأل مرة أخرى عند عودة الاتصال. |
| Medora couldn’t answer this time | لم يتمكن ميدورا من الإجابة هذه المرة |
| Try asking again in a minute. | جرّب السؤال مرة أخرى بعد دقيقة. |
| This needs AI answers, which are turned off | هذا يحتاج إلى إجابات الذكاء الاصطناعي، وهي متوقفة |
| If you might hurt yourself, call now | إن كنت قد تؤذي نفسك فاتصل الآن |
| This may be an emergency: ${a.flag.what.en} | قد تكون هذه حالة طارئة: ${a.flag.what.ar} |
| Call ${a.flag.mental ? E.mental.number : E.number} | اتصل بـ ${a.flag.mental ? E.mental.number : E.number} |
| For mental health crises: ${E.mental.number} | لأزمات الصحة النفسية: ${E.mental.number} |
| Medora does not give medicine advice | لا يقدّم ميدورا نصائح دوائية |
| Source | المصدر |
| page ${x.src!.page} | صفحة ${fmt.int(x.src!.page)} |
| Source: added by you | المصدر: أضفته بنفسك |
| Medora does not guess. Ask your doctor, or add the document that has the answer. | ميدورا لا يخمّن. اسأل طبيبك، أو أضف المستند الذي فيه الإجابة. |
| Read aloud | قراءة بصوت مسموع |
| Thanks. Marked as a mistake | شكرًا. عُلّمت كخطأ |
| Report a mistake | الإبلاغ عن خطأ |
| Kept on this phone only. | محفوظة على هذا الهاتف فقط. |
| Delete this question | حذف هذا السؤال |
| No questions yet. | لا توجد أسئلة بعد. |
| Delete all | حذف الكل |
| Delete every question and answer? | حذف كل الأسئلة والإجابات؟ |
| Cancel | إلغاء |
| What was my last HbA1c? | ما آخر نتيجة HbA1c عندي؟ |
| Which medicines am I taking? | ما الأدوية التي أتناولها؟ |
| When is my next appointment? | متى موعدي القادم؟ |

## `src/screens/Brief.tsx` (71)

| English | Arabic |
|---|---|
| Can we talk about my ${lower(r.en)} of ${fmt.num(r.value, r.dp)} ${r.unit}? | هل يمكننا الحديث عن نتيجة ${r.name.ar} (${fmt.num(r.value, r.dp)} ${r.unit})؟ |
| Is the test “${lx(x.text)}” still needed? | هل ما زال تحليل «${lx(x.text)}» مطلوبًا؟ |
| 1-page summary | ملخص من صفحة واحدة |
| A 1-page summary of ${short}'s record | ملخص من صفحة واحدة لسجل ${short} |
| Made from the documents you checked. You check it again before anyone sees it. | يُعدّ من المستندات التي راجعتها، وتراجعه مرة أخرى قبل أن يراه أحد. |
| For which visit? | لأي زيارة؟ |
| No particular visit | ليست لزيارة محددة |
| Language | اللغة |
| Both, one after the other | كلتاهما، الواحدة تلو الأخرى |
| Documents from | المستندات من |
| The last 30 days | آخر 30 يومًا |
| The last 90 days | آخر 90 يومًا |
| The last 12 months | آخر 12 شهرًا |
| What to include | ما الذي يُضمَّن |
| Allergies and conditions | الحساسية والحالات الصحية |
| Medicines | الأدوية |
| Recent results | أحدث النتائج |
| Recent visit notes | ملاحظات الزيارات الأخيرة |
| Questions for the doctor | أسئلة للطبيب |
| None are chosen yet. Tick the ones you want and change the words if you like. | لم يُختر أي منها بعد. اختر ما تريده وغيّر الكلمات إن شئت. |
| Words | الصياغة |
| Add your own question | أضف سؤالك |
| Add | إضافة |
| A note for the doctor (optional) | ملاحظة للطبيب (اختياري) |
| Make the draft | إعداد المسودة |
| Back | رجوع |
| This summary is no longer here. | لم يعد هذا الملخص موجودًا. |
| Ready to share | جاهز للمشاركة |
| Check the draft | راجع المسودة |
| Made | أُعدّ |
| I checked this brief | راجعت هذا الملخص |
| Every line matches the documents, and I chose the questions. | كل سطر يطابق المستندات، واخترت الأسئلة بنفسي. |
| Print or save as PDF | طباعة أو حفظ كملف PDF |
| Share with your doctor | المشاركة مع طبيبك |
| The link stops working after | يتوقف الرابط عن العمل بعد |
| 1 day | يوم واحد |
| 7 days | 7 أيام |
| 30 days | 30 يومًا |
| Making the link… | جارٍ إنشاء الرابط… |
| Make a link for the doctor | إنشاء رابط للطبيب |
| The link couldn’t be made | تعذّر إنشاء الرابط |
| Check the connection and try again. You can still print it. | تحقق من الاتصال وأعد المحاولة. لا يزال بإمكانك طباعته. |
| Delete this summary | حذف هذا الملخص |
| Delete this summary? Its links stop working. | حذف هذا الملخص؟ ستتوقف روابطه عن العمل. |
| Delete | حذف |
| Cancel | إلغاء |
| My visit summary from Medora. You will need the code I give you separately. | ملخص زيارتي من ميدورا. ستحتاج إلى الرمز الذي سأعطيك إياه بشكل منفصل. |
| Visit summary | ملخص الزيارة |
| Link copied | نُسخ الرابط |
| Turned off | متوقف |
| Expired | منتهي الصلاحية |
| Works until ${fmt.date(l.expiresAt.slice(0, 10))} | يعمل حتى ${fmt.date(l.expiresAt.slice(0, 10))} |
| QR code for the link. The doctor scans it with their phone camera. | رمز QR للرابط. يمسحه الطبيب بكاميرا هاتفه. |
| Access code | رمز الدخول |
| Tell the doctor this code, or send it in a separate message. The link does not work without it. | أخبر الطبيب بهذا الرمز، أو أرسله في رسالة منفصلة. لا يعمل الرابط بدونه. |
| Send the link | إرسال الرابط |
| Copy | نسخ |
| Before you send it | قبل الإرسال |
| Apps like WhatsApp keep a copy of the message. Send the code another way, so the link alone can’t open the summary. | تطبيقات مثل واتساب تحتفظ بنسخة من الرسالة. أرسل الرمز بطريقة أخرى، حتى لا يفتح الرابط وحده الملخص. |
| Send it | إرساله |
| Opened | مرات الفتح |
| Checking… | جارٍ التحقق… |
| Not opened yet. | لم يُفتح بعد. |
| Check again | تحقق مرة أخرى |
| Turn off this link | إيقاف هذا الرابط |
| Saved summaries | الملخصات المحفوظة |
| ${b.links.filter((l) => !l.revoked).length} links | ${fmt.int(b.links.filter((l) => !l.revoked).length)} روابط |
| Draft | مسودة |
| No summaries yet. | لا توجد ملخصات بعد. |
| Prepare a 1-page summary | إعداد ملخص من صفحة واحدة |
| ar | العربية |

## `src/screens/Docs.tsx` (87)

| English | Arabic |
|---|---|
| This document is no longer in the record. | لم يعد هذا المستند في السجل. |
| Document deleted | حُذف المستند |
| Moved to ${l(to.short)}'s record | نُقل إلى سجل ${l(to.short)} |
| The lab marked a result on this report critical. Call your doctor or the lab today. | علّم المختبر نتيجة في هذا التقرير بأنها حرجة. اتصل بطبيبك أو بالمختبر اليوم. |
| ${d.pages} ${d.pages === 1 ? 'page' : 'pages'} | ${fmt.int(d.pages)} صفحات |
| In ${l(owner.short)}'s record | في سجل ${l(owner.short)} |
| The document | المستند |
| Page ${i + 1} of the document | الصفحة ${i + 1} من المستند |
| This sample document has no picture of the page. The printed lines are below. | لا توجد صورة للصفحة في هذا المستند التجريبي. الأسطر المطبوعة أدناه. |
| The page picture is not on this phone. | صورة الصفحة غير موجودة على هذا الهاتف. |
| What Medora read | ما قرأه ميدورا |
| Read by AI from the page above and checked by you. If anything differs, the page is right. | قرأه الذكاء الاصطناعي من الصفحة أعلاه وراجعته أنت. إن اختلف شيء فالصفحة هي الصحيحة. |
| Read by AI from the document and checked by you. If anything differs, the paper is right. | قرأه الذكاء الاصطناعي من المستند وراجعته أنت. إن اختلف شيء فالورقة هي الصحيحة. |
| ${v.label}: show on the page | ${v.label}: إظهار في الصفحة |
| You corrected it. Medora read | صحّحته. قرأ ميدورا |
| Page ${v.page} | الصفحة ${fmt.int(v.page)} |
| See this result | عرض هذه النتيجة |
| The value printed on the page | القيمة المطبوعة في الصفحة |
| Value corrected | صُحّحت القيمة |
| Save the fix | حفظ التصحيح |
| Cancel | إلغاء |
| Correct this value | تصحيح هذه القيمة |
| Manage | إدارة |
| Move to another person | نقل إلى شخص آخر |
| Delete this document | حذف هذا المستند |
| Whose document is it? | لمن هذا المستند؟ |
| Move it | نقله |
| Delete this document? | حذف هذا المستند؟ |
| Its results leave the record too. You can undo for a few seconds. | ستُزال نتائجه من السجل أيضًا. يمكنك التراجع خلال ثوانٍ. |
| Delete | حذف |
| This medicine is no longer in the record. | لم يعد هذا الدواء في السجل. |
| Marked as stopped | وُضعت علامة إيقاف |
| Stopped on ${fmt.date(m.stopped.at)} | أُوقف في ${fmt.date(m.stopped.at)} |
| Where this comes from | مصدر هذه المعلومات |
| Added by you | أضفته بنفسك |
| No document | لا يوجد مستند |
| Prescribed by | وصفه |
| Supply | الكمية |
| History | السجل |
| Edit | تعديل |
| Mark as stopped | وضع علامة إيقاف |
| Only record this if your doctor told you to stop. | سجّل هذا فقط إذا طلب منك طبيبك التوقف. |
| Medora does not advise on starting, stopping or changing a medicine. | لا ينصح ميدورا ببدء دواء أو إيقافه أو تغييره. |
| My doctor told me to stop | طلب طبيبي التوقف |
| Medicine updated | حُدّث الدواء |
| Medicine added | أُضيف الدواء |
| Edit medicine | تعديل الدواء |
| Add a medicine | إضافة دواء |
| Add a medicine by hand | إضافة دواء يدويًا |
| Write it as it is on the box or the prescription. It shows as “Added by you”. | اكتبه كما هو على العلبة أو الوصفة. سيظهر بعبارة «أضفته بنفسك». |
| Medicine name | اسم الدواء |
| How much and when | الكمية والوقت |
| For example: 500 mg, twice a day with meals | مثال: 500 mg، مرتين يوميًا مع الوجبات |
| Save | حفظ |
| Allergies and conditions | الحساسية والحالات الصحية |
| No allergies in ${short}'s record. | لا توجد حساسية في سجل ${short}. |
| Conditions | الحالات الصحية |
| No conditions in ${short}'s record. | لا توجد حالات صحية في سجل ${short}. |
| Add an allergy | إضافة حساسية |
| Add a condition | إضافة حالة صحية |
| Allergic to | الحساسية من |
| Condition | الحالة الصحية |
| What happens (optional) | ماذا يحدث (اختياري) |
| Appointments | المواعيد |
| Remind me the day before | ذكّرني قبلها بيوم |
| Record this visit | تسجيل هذه الزيارة |
| Delete this appointment | حذف هذا الموعد |
| Delete this appointment? | حذف هذا الموعد؟ |
| Reminder on | التذكير مفعّل |
| No appointments yet. | لا توجد مواعيد بعد. |
| Add an appointment | إضافة موعد |
| Appointment updated | حُدّث الموعد |
| Appointment added | أُضيف الموعد |
| Edit appointment | تعديل الموعد |
| Doctor or clinic | الطبيب أو العيادة |
| Place (optional) | المكان (اختياري) |
| Date | التاريخ |
| This date has passed. | هذا التاريخ قد مضى. |
| Time (optional) | الوقت (اختياري) |
| Source | المصدر |
| Source: added by you | المصدر: أضفته بنفسك |
| ${short}'s record summary | ملخص سجل ${short} |
| Copied from the documents in the record, with each line’s source. Nothing here is a judgement. | منسوخ من المستندات في السجل، مع مصدر كل سطر. لا شيء هنا حكم طبي. |
| Nothing to summarise yet. Add a document first. | لا يوجد ما يُلخَّص بعد. أضف مستندًا أولًا. |
| Marked as stopped by you | وضعتَ علامة إيقاف |
| Edited by you | عدّلته أنت |
| Added by you | أضفته أنت |

## `src/screens/Home.tsx` (24)

| English | Arabic |
|---|---|
| Try Medora with a sample record | جرّب ميدورا بسجل تجريبي |
| A made-up record for Nadia Al-Mansoor, so you can see how Medora works. It is marked as a sample everywhere and you can remove it in one tap. | سجل غير حقيقي باسم نادية المنصور لترى كيف يعمل ميدورا. يظهر عليه أنه تجريبي في كل مكان، ويمكنك حذفه بلمسة واحدة. |
| Open the sample record | فتح السجل التجريبي |
| Sample record, not a real person | سجل تجريبي، ليس لشخص حقيقي |
| Sample record removed | حُذف السجل التجريبي |
| Remove it | حذفه |
| Waiting for a connection | بانتظار الاتصال |
| Uploading | جارٍ الرفع |
| Reading | جارٍ القراءة |
| Needs your check | تحتاج مراجعتك |
| Try again | أعد المحاولة |
| Not in the record until you check it | لا يُضاف إلى السجل قبل مراجعتك |
| Medora couldn't read it | لم يتمكن ميدورا من قراءته |
| It will send when you are back online | سيُرسل عند عودة الاتصال |
| You can keep using Medora | يمكنك متابعة استخدام ميدورا |
| Added by hand | أُضيف يدويًا |
| The lab marked this result critical. | علّم المختبر هذه النتيجة بأنها حرجة. |
| No visit is planned. | لا توجد زيارة مخطط لها. |
| Add an appointment | إضافة موعد |
| The note is being prepared | جارٍ إعداد الملاحظة |
| The note couldn't be prepared. The audio is kept. | تعذّر إعداد الملاحظة. التسجيل محفوظ. |
| Preparing | جارٍ الإعداد |
| See all | عرض الكل |
| No allergies in the record. | لا توجد حساسية في السجل. |

## `src/screens/LabDetail.tsx` (5)

| English | Arabic |
|---|---|
| This result is no longer in the record. | لم تعد هذه النتيجة في السجل. |
| What does my ${r.en} result of ${fmt.num(r.value, r.dp)} ${r.unit} mean for me? | ماذا تعني نتيجة ${l(r.name)} عندي (${fmt.num(r.value, r.dp)} ${r.unit})؟ |
| Added to your questions | أُضيف إلى أسئلتك |
| The lab marked this result critical. Call your doctor or the lab today. If you feel unwell, call emergency services. | علّم المختبر هذه النتيجة بأنها حرجة. اتصل بطبيبك أو بالمختبر اليوم. إن شعرت بتوعك فاتصل بالطوارئ. |
| not printed on the report | غير مطبوع في التقرير |

## `src/screens/Records.tsx` (15)

| English | Arabic |
|---|---|
| No lab results in the record yet. | لا توجد نتائج تحاليل في السجل بعد. |
| No medicines in the record. | لا توجد أدوية في السجل. |
| Add a medicine by hand | إضافة دواء يدويًا |
| Stopped | أُوقفت |
| Stopped on ${fmt.date(m.stopped!.at)} | أُوقف في ${fmt.date(m.stopped!.at)} |
| Adding now | تُضاف الآن |
| Try again | أعد المحاولة |
| Waiting for a connection | بانتظار الاتصال |
| Uploading | جارٍ الرفع |
| Reading | جارٍ القراءة |
| Also in the record | أيضًا في السجل |
| Allergies and conditions | الحساسية والحالات الصحية |
| Appointments | المواعيد |
| Record summary | ملخص السجل |
| Every line with its source | كل سطر مع مصدره |

## `src/screens/Visits.tsx` (99)

| English | Arabic |
|---|---|
| Needs your check | تحتاج مراجعتك |
| Reading | جارٍ القراءة |
| Try again | أعد المحاولة |
| Visits | الزيارات |
| Record a visit | تسجيل زيارة |
| Coming up | القادمة |
| Add | إضافة |
| No visits coming up. | لا توجد زيارات قادمة. |
| Past visits | الزيارات السابقة |
| Visit | زيارة |
| ${Math.round(v.seconds / 60)} min | ${fmt.int(Math.round(v.seconds / 60))} دقيقة |
| Typed notes | ملاحظات مكتوبة |
| No visits yet. Record your next visit so you can remember what the doctor said. | لا توجد زيارات بعد. سجّل زيارتك القادمة لتتذكر ما قاله الطبيب. |
| Ask everyone first | اسأل الجميع أولًا |
| Recording starts only after everyone in the room agrees. This is ${short}'s visit. | لا يبدأ التسجيل إلا بعد موافقة كل من في الغرفة. هذه زيارة ${short}. |
| You can read this aloud | يمكنك قراءة هذا بصوت مسموع |
| Who is the visit with? (optional) | مع من الزيارة؟ (اختياري) |
| Everyone agreed. Start recording | وافق الجميع. ابدأ التسجيل |
| They said no. Type notes instead | لم يوافقوا. اكتب ملاحظات بدلًا من ذلك |
| Medora saves what you agreed to, and when, with the visit. | يحفظ ميدورا ما وافقت عليه ووقته مع الزيارة. |
| Notes saved | حُفظت الملاحظات |
| Type notes | كتابة ملاحظات |
| Type what the doctor said | اكتب ما قاله الطبيب |
| Nothing is recorded. Write it in your own words. | لا يُسجَّل شيء. اكتبه بكلماتك. |
| What the doctor said | ما قاله الطبيب |
| What happens next | الخطوة التالية |
| Save the notes | حفظ الملاحظات |
| Back | رجوع |
| This recording is no longer here. | لم يعد هذا التسجيل موجودًا. |
| Recording | التسجيل |
| Medora needs the microphone | يحتاج ميدورا إلى الميكروفون |
| Only to record this visit. The recording stays on this phone until it is turned into a note. Your phone will ask you next. | لتسجيل هذه الزيارة فقط. يبقى التسجيل على هذا الهاتف حتى يتحول إلى ملاحظة. سيسألك هاتفك بعد ذلك. |
| Continue | متابعة |
| The microphone is not allowed | الميكروفون غير مسموح به |
| This phone can’t record here | لا يمكن لهذا الهاتف التسجيل هنا |
| Open your phone’s Settings, find your browser or Medora, and turn on the microphone. Then come back. | افتح إعدادات الهاتف، واختر المتصفح أو ميدورا، وفعّل الميكروفون، ثم عد. |
| This browser does not allow recording. You can type notes instead. | هذا المتصفح لا يسمح بالتسجيل. يمكنك كتابة الملاحظات بدلًا من ذلك. |
| Type notes instead | كتابة الملاحظات بدلًا من ذلك |
| Recording | جارٍ التسجيل |
| Paused | متوقف مؤقتًا |
| ${Math.floor(secs / 60)} minutes ${secs % 60} seconds | ${fmt.int(Math.floor(secs / 60))} دقيقة و${fmt.int(secs % 60)} ثانية |
| Kept on this phone as it records | يُحفظ على هذا الهاتف أثناء التسجيل |
| Recording paused for a call | توقف التسجيل بسبب مكالمة |
| Tap Continue when the call ends. Nothing recorded so far is lost. | اضغط متابعة عند انتهاء المكالمة. لم يُفقد شيء مما سُجّل. |
| Recording paused | توقف التسجيل |
| The screen locked or you left Medora. Tap Continue. | قُفلت الشاشة أو غادرت ميدورا. اضغط متابعة. |
| The battery is low | البطارية منخفضة |
| Plug in the phone if you can. If it turns off, what was recorded so far is kept. | اشحن الهاتف إن أمكن. إذا انطفأ، يبقى ما سُجّل حتى الآن. |
| The phone is almost full | ذاكرة الهاتف ممتلئة تقريبًا |
| Recording may stop soon. Finish the visit or free some space. | قد يتوقف التسجيل قريبًا. أنهِ الزيارة أو أفرغ بعض المساحة. |
| No connection | لا يوجد اتصال |
| Recording goes on. The note is made when you are back online. | يستمر التسجيل. تُعدّ الملاحظة عند عودة الاتصال. |
| Pause | إيقاف مؤقت |
| Finish visit | إنهاء الزيارة |
| Finish the recording? | إنهاء التسجيل؟ |
| Yes, finish | نعم، إنهاء |
| Keep recording | متابعة التسجيل |
| Keep Medora open with the screen on. On iPhone, recording stops if the screen locks or you switch apps. | أبقِ ميدورا مفتوحًا والشاشة مضاءة. على iPhone، يتوقف التسجيل إذا قُفلت الشاشة أو انتقلت إلى تطبيق آخر. |
| This visit is no longer here. | لم تعد هذه الزيارة موجودة. |
| Visit note saved | حُفظت ملاحظة الزيارة |
| Visit deleted | حُذفت الزيارة |
| Visit | الزيارة |
| Making the note. This can take a few minutes. You can leave this screen. | جارٍ إعداد الملاحظة. قد يستغرق ذلك بضع دقائق. يمكنك مغادرة هذه الشاشة. |
| The note couldn't be made | تعذّر إعداد الملاحظة |
| Reading is not set up in this test build. The recording is kept on this phone. | القراءة غير مفعّلة في نسخة التجربة هذه. التسجيل محفوظ على هذا الهاتف. |
| No connection. The recording is kept on this phone. | لا يوجد اتصال. التسجيل محفوظ على هذا الهاتف. |
| The recording is kept on this phone. Try again. | التسجيل محفوظ على هذا الهاتف. أعد المحاولة. |
| Check each part against what you remember | راجع كل جزء بحسب ما تتذكره |
| Medora wrote this from the recording and may have misheard. Nothing joins the record until you save. | كتب ميدورا هذا من التسجيل وقد يخطئ في السمع. لا يُضاف شيء إلى السجل قبل الحفظ. |
| Visit recording | تسجيل الزيارة |
| Write it as you remember it | اكتبه كما تتذكره |
| Save the fix | حفظ التصحيح |
| Cancel | إلغاء |
| Play from ${mmss(ln.t)} | تشغيل من ${mmss(ln.t)} |
| Looks right | صحيح |
| Fix | تصحيح |
| Fixed | صُحّح |
| Change | تغيير |
| Save the visit note | حفظ ملاحظة الزيارة |
| 1 part left to check | بقي جزء واحد للمراجعة |
| ${left} parts left to check | بقي ${fmt.int(left)} أجزاء للمراجعة |
| Written by Medora from the recording and checked by you. | كتبه ميدورا من التسجيل وراجعته أنت. |
| Keep the recording? | هل تحتفظ بالتسجيل؟ |
| It is kept only on this phone. The note stays either way. | يُحفظ على هذا الهاتف فقط. تبقى الملاحظة في الحالتين. |
| Keep it | الاحتفاظ به |
| Delete it | حذفه |
| Delete the recording | حذف التسجيل |
| Agreed before recording | تمت الموافقة قبل التسجيل |
| Delete this visit | حذف هذه الزيارة |
| Delete this visit and its recording? | حذف هذه الزيارة وتسجيلها؟ |
| Delete | حذف |
| Prepare a 1-page summary | إعداد ملخص من صفحة واحدة |
| I’d like to record this visit on my phone so I can remember what you tell me. Is that all right with everyone here? | أودّ تسجيل هذه الزيارة على هاتفي حتى أتذكر ما تقوله لي. هل يوافق الجميع هنا على ذلك؟ |
| Everyone in the room agreed to this recording. | وافق كل من في الغرفة على هذا التسجيل. |
| A visit note is ready to check | ملاحظة زيارة جاهزة للمراجعة |
| Open Medora to check it. | افتح ميدورا لمراجعتها. |
| Why you went | سبب الزيارة |
| Medicines mentioned | الأدوية المذكورة |
| Tests to do | التحاليل المطلوبة |

## `src/store.tsx` (22)

| English | Arabic |
|---|---|
| Added by Nadia | أضافته نادية |
| Prescribed | وُصف |
| Follow-up for type 2 diabetes and the results of 14 December. | متابعة السكري من النوع الثاني ونتائج 14 ديسمبر. |
| Dr. Haddad read out the HbA1c of 5.9 % and the fasting glucose of 108 mg/dL. | قرأ د. حداد نتيجة HbA1c ⁦5.9 %⁩ وسكر الدم الصائم 108 mg/dL. |
| Metformin 500 mg twice a day with meals and Atorvastatin 20 mg at night, as on the prescription. | Metformin ⁦500 mg⁩ مرتين يوميًا مع الوجبات و Atorvastatin ⁦20 mg⁩ في الليل، كما في الوصفة. |
| Repeat fasting glucose in 3 months (March 2027). | إعادة تحليل سكر الدم الصائم بعد 3 أشهر (مارس 2027). |
| Next visit with Dr. Layla Khoury on 12 January 2027. | الزيارة القادمة مع د. ليلى خوري في 12 يناير 2027. |
| A visit note is ready to check | ملاحظة زيارة جاهزة للمراجعة |
| Open Medora to check it. | افتح ميدورا لمراجعتها. |
| A new result is ready | نتيجة جديدة جاهزة |
| Open Medora to see it. | افتح ميدورا لرؤيتها. |
| Reminder | تذكير |
| Open Medora to see it. | افتح ميدورا لرؤيته. |
| Me | أنا |
| Medora keeps the documents you add, and what is read from them, in your account. You can export or delete them at any time. | يحفظ ميدورا المستندات التي تضيفها وما يُقرأ منها في حسابك. يمكنك تصديرها أو حذفها في أي وقت. |
| Medora sends your documents, questions and visit recordings to its AI service to read them and answer. The AI service does not keep them. | يرسل ميدورا مستنداتك وأسئلتك وتسجيلات زياراتك إلى خدمة الذكاء الاصطناعي لقراءتها والإجابة عنها. لا تحتفظ الخدمة بها. |
| Medora may process your documents on servers outside your region. | قد يعالج ميدورا مستنداتك على خوادم خارج منطقتك. |
| Potassium result | نتيجة البوتاسيوم |
| Your HbA1c on 14 December 2026 was 5.9 %. That is within the lab’s range. | كانت نتيجة الهيموغلوبين السكري في 14 ديسمبر 2026: ⁦5.9 %⁩. وهي ضمن نطاق المختبر. |
| Medora can’t advise on starting, stopping or changing a medicine. Please ask your doctor or pharmacist. | لا يستطيع ميدورا النصح ببدء دواء أو إيقافه أو تغييره. يُرجى سؤال طبيبك أو الصيدلي. |
| This isn’t in Nadia’s documents. | هذا غير موجود في مستندات نادية. |
| chest pain or pressure | ألم أو ضغط في الصدر |
