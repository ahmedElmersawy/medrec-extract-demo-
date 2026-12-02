# Data request emails (Gap 1)

Replace the `[brackets]` before sending. Each email has an English and an Arabic version. Send both in one message, Arabic first for Saudi recipients.

Suggested recipients:

| Who | Why | Contact |
|---|---|---|
| Dr Nazmus Saquib, Sulaiman Al Rajhi University | Holds scans of 556 handwritten Saudi prescriptions (Al-Qassim, 2016–17) from DOI 10.1177/2050312120977153 | a.saquib@sr.edu.sa (corresponding author on the paper) |
| Uploader of the Kaggle `arabic_rx` dataset | The licence is not visible; ask for terms and for the country of origin | Kaggle profile `nooralzoghby` (message through Kaggle) |
| Esraa Abdelmaksoud et al. (Egypt lab reports) | Ask whether the NER labels from their study can be shared | contact through the Mendeley dataset page |
| Saudi/Gulf lab chains and hospitals (quality or IT departments) | Blank report templates or reports for a fictitious patient | from their websites |

---

## Email 1 — to researchers who collected prescription or lab-report images

**Subject:** Request for de-identified prescription images for evaluation only / طلب صور وصفات طبية منزوعة الهوية لأغراض التقييم فقط

### English

Dear Dr [Surname],

I read your article "[title]" ([DOI]) with great interest. I work at [company], where we are building a system that turns Saudi medical documents (prescriptions, lab reports) into structured data. We currently have no Saudi documents to test it on, and your collection would fill that gap.

Would you be willing to share a de-identified subset of the prescription images, or tell us how a formal request should be made?

We would commit to the following:

- **Evaluation only.** The images would be used only to measure accuracy, not to train models (unless you agree otherwise).
- **De-identified.** We would accept only images with patient and prescriber identifiers removed, or we can do the redaction under your supervision before any transfer.
- **PDPL.** We would handle the data in line with the Saudi Personal Data Protection Law and any conditions from your ethics committee, store it encrypted with access limited to [n] named staff, and delete it on request.
- **No redistribution.** The data would not be published, shared or included in any product.
- **Credit.** We would acknowledge your team in any publication and share our aggregate results with you.

We are happy to sign a data-use agreement and to follow your institution's process. Thank you for considering this.

Kind regards,
[Name], [Title]
[Company], [City]
[Email] · [Phone]

### العربية

سعادة الدكتور/ة [الاسم] المحترم/ة،

السلام عليكم ورحمة الله وبركاته،

اطّلعتُ باهتمام على بحثكم "[عنوان البحث]" ([DOI]). أعمل في [اسم الشركة]، ونطوّر نظامًا يحوّل المستندات الطبية السعودية (الوصفات الطبية وتقارير المختبر) إلى بيانات منظّمة. لا تتوفر لدينا حاليًا مستندات سعودية لاختبار النظام عليها، ومجموعتكم تسدّ هذه الفجوة.

هل تتكرّمون بمشاركة جزء منزوع الهوية من صور الوصفات، أو إرشادنا إلى الطريقة الرسمية لتقديم الطلب؟

ونلتزم بما يلي:

- **التقييم فقط:** تُستخدم الصور لقياس الدقة فحسب، ولا تُستخدم لتدريب النماذج إلا بموافقتكم.
- **إزالة الهوية:** نقبل الصور بعد حذف بيانات المريض والطبيب، أو نتولّى الحجب تحت إشرافكم قبل أي نقل.
- **نظام حماية البيانات الشخصية:** نتعامل مع البيانات وفق نظام حماية البيانات الشخصية في المملكة وأي شروط تضعها لجنة أخلاقيات البحث لديكم. نحفظها مشفّرة، ويقتصر الوصول إليها على [عدد] موظفين محدّدين، ونحذفها عند الطلب.
- **عدم إعادة النشر:** لن تُنشر البيانات ولن تُشارك مع أي طرف ولن تُضمَّن في أي منتج.
- **الإشارة إلى فريقكم:** نذكر فريقكم في أي نشر علمي، ونشارككم النتائج المجمّعة.

يسعدنا توقيع اتفاقية لاستخدام البيانات واتباع إجراءات جهتكم. شاكرين لكم حسن تعاونكم.

مع خالص التحية،
[الاسم] — [المسمى الوظيفي]
[اسم الشركة]، [المدينة]
[البريد الإلكتروني] · [الهاتف]

---

## Email 2 — to laboratories and hospitals (blank or sample report templates)

**Subject:** Request for a sample (fictitious-patient) report layout / طلب نموذج تقرير لمريض افتراضي

### English

Dear [Lab/Hospital] team,

[Company] is building software that reads medical reports and turns them into structured data for patients and clinicians in Saudi Arabia. To test it on real layouts, we are asking laboratories and hospitals for **sample reports**: either a blank template or a report generated for a fictitious test patient. We are **not** asking for any real patient data.

The samples would be used only for internal accuracy testing. They would not be published or redistributed, and we would delete them on request. If useful, we can send you our accuracy results on your layout.

Would you be able to share one or more of the following?

- lab result report (PDF as issued to patients, ideally including a multi-page example)
- prescription or e-prescription printout
- radiology report, discharge summary or vaccination record

Thank you,
[Name] · [Company] · [Email] · [Phone]

### العربية

فريق [اسم المختبر/المستشفى] المحترم،

تطوّر [اسم الشركة] برنامجًا يقرأ التقارير الطبية ويحوّلها إلى بيانات منظّمة تخدم المرضى والأطباء في المملكة. ولاختباره على نماذج حقيقية، نطلب من المختبرات والمستشفيات **نماذج تقارير**: إما قالبًا فارغًا أو تقريرًا صادرًا لمريض اختبار افتراضي. **ولا نطلب أي بيانات لمرضى حقيقيين.**

تُستخدم النماذج داخليًا لاختبار الدقة فقط، ولن تُنشر أو يُعاد توزيعها، ونحذفها عند الطلب. ويسعدنا أن نرسل لكم نتائج الدقة على نموذجكم إن رغبتم.

هل يمكنكم تزويدنا بواحد أو أكثر مما يلي؟

- تقرير نتائج مختبر (بصيغة PDF كما يُسلَّم للمريض، ويُفضَّل مثال متعدد الصفحات)
- وصفة طبية مطبوعة أو إلكترونية
- تقرير أشعة أو ملخص خروج أو سجل تطعيمات

شاكرين تعاونكم،
[الاسم] · [اسم الشركة] · [البريد الإلكتروني] · [الهاتف]

---

## Email 3 — licence clarification (Kaggle / dataset owners)

**Subject:** Licence and usage terms for "[dataset name]"

### English

Hello [name],

Thank you for publishing "[dataset name]". We would like to use it to **evaluate** (not train) a commercial document-extraction product, keeping it internal and never redistributing it. Could you confirm:

1. the licence that applies to the images and annotations;
2. whether evaluation for a commercial product is permitted;
3. the country of origin and whether patient details were removed or consented.

Many thanks, [Name] · [Company]

### العربية

مرحبًا [الاسم]،

شكرًا لنشركم "[اسم مجموعة البيانات]". نرغب في استخدامها **للتقييم** فقط (لا للتدريب) لمنتج تجاري لاستخراج بيانات المستندات، مع إبقائها داخليًا وعدم إعادة توزيعها. هل يمكنكم تأكيد ما يلي:

1. الترخيص الذي يسري على الصور والتعليقات التوضيحية؛
2. هل يُسمح باستخدامها لتقييم منتج تجاري؛
3. بلد المصدر، وهل حُذفت بيانات المرضى أو أُخذت موافقتهم.

مع الشكر، [الاسم] · [اسم الشركة]

---

*Note: these emails describe intended safeguards. They do not state legal conclusions about PDPL. Have counsel review the data-use agreement before signing.*
