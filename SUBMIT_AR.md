# خطوات تسليم PHARMA GUARDIAN — فريق BELMO

هذه حزمة النسخة 1.0.1 المدموجة مع إصلاح مفتاح الصيدلي. الملفات جاهزة للمراجعة؛ التسليم الرسمي والفيديو البشري ورابط المستودع لم تُنجز تلقائيًا.

## افتح النسخة الجديدة دون لمس النسخة السابقة

أوقف تشغيل النسخة القديمة بـ Ctrl+C أولًا حتى تكون المنافذ متاحة. ثم، بعد تنزيل الملف إلى Downloads:

```bash
mkdir -p ~/Projects/pharma-guardian-submission-1.0.1
unzip -n ~/Downloads/PHARMA_GUARDIAN_BELMO_PHASE2_1.0.1.zip -d ~/Projects/pharma-guardian-submission-1.0.1
cd ~/Projects/pharma-guardian-submission-1.0.1/pharma-guardian
chmod +x scripts/*.sh
./scripts/setup.sh
code .
./scripts/start.sh
```

افتح http://127.0.0.1:8000. هذه نسخة مستقلة ببيانات ومفتاح جديدين؛ طلبات النسخة السابقة تظل في مجلدها القديم. في طرفية ثانية:

```bash
cd ~/Projects/pharma-guardian-submission-1.0.1/pharma-guardian
./.venv/bin/python -m guardian.auth_check
./.venv/bin/python -m guardian.reviewer_key
```

ضع المفتاح كاملًا في Unlock reviewer. انتظر عبارة Reviewer verified by the server. لا تصوّر الطرفية التي تعرض المفتاح.

## ما الذي ترفعه؟

| متطلب اللجنة | الملف أو الإجراء |
|---|---|
| النموذج المحلي العامل | PHARMA_GUARDIAN_BELMO_PHASE2_1.0.1.zip |
| الكود | مستودع GitHub كامل تتيح قراءته للجنة؛ الكود موجود داخل الحزمة |
| تعليمات التشغيل | README.md |
| الوصف التقني، صفحتان كحد أقصى | docs/PHASE2_TECHNICAL_SUMMARY.pdf |
| بيان البيانات المصطنعة | data/DATA_SOURCE_STATEMENT.pdf أو ملف Markdown المقابل |
| فيديو لا يتجاوز 10 دقائق | تسجّله أنت من التطبيق؛ اتبع VIDEO_SCRIPT_AR.md |

نصوص الحقول الإنجليزية جاهزة في docs/SUBMISSION_TEXT.md، ودليل الأدلة في docs/JUDGE_EVIDENCE.md. لا تكتب رابطًا افتراضيًا ولا تعتبر اللقطات الآلية فيديو الموافقة البشرية النهائي.

## تحضير المستودع محليًا

نفّذ داخل مجلد النسخة الجديدة، بعد مراجعة الملفات:

```bash
git init
git add README.md START_HERE_AR.md SUBMIT_AR.md VIDEO_SCRIPT_AR.md requirements.txt requirements-dev.txt requirements.lock.txt pyproject.toml .gitignore .env.example guardian frontend scripts tests docs data evidence MANIFEST.sha256
git status --short
git commit -m "Prepare PHARMA GUARDIAN 1.0.1 Phase 2 submission"
```

هذه الأوامر لا تنشر شيئًا. أنشئ المستودع بحسابك واختر الصلاحيات، ثم اربطه وارفعه. لا ترفع runtime أو ملفات المفاتيح. افحص الرابط بحساب آخر؛ إذا كان خاصًا، أعطِ اللجنة صلاحية الاطلاع المطلوبة.

## قبل الضغط على التسليم

- شغّل الحالة الكاملة، وافحص النتيجة في Orders & inbox وAudit trail.
- اختبر مدة 14 ثم 45 يومًا، وSKU مختلفًا، وفرعًا غير موجود.
- اعمل مراجعة حقيقية لافتراضات الصيدلة. النموذج المقترح في docs/DOMAIN_REVIEW.md لم يُوقَّع ولم تُدَّعَ مراجعته.
- شاهد الفيديو كاملًا: الصوت واضح، القرار البشري ظاهر، ولا تظهر بيانات الدخول أو تبويبات شخصية.
- افحص روابط النموذج والكود والفيديو وتعليمات التشغيل.
- أرسل المكوّنات الستة واحتفظ بتأكيد التسليم.

الموعد النهائي: 15 ديسمبر 2026 الساعة 11:59 مساءً بتوقيت عمّان. جهّز التسليم مبكرًا. لا نضمن التأهل؛ الذي نقدر ندافع عنه هو السلوك المقاس والحدود المعلنة.
