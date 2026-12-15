> للنسخة النهائية وخطوات التسليم دون لمس تثبيتك القديم، ابدأ بملف SUBMIT_AR.md.

# تشغيل PHARMA GUARDIAN

هذا مشروع يعمل محليًا: واجهة، خادم FastAPI، خدمات مخزون وطلب وإشعارات مستقلة، قاعدة بيانات مصطنعة، ووكيل يتوقف لموافقة الصيدلي.

بعد تنزيل ZIP إلى Downloads:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip unzip
mkdir -p ~/Projects/guardian-v2
unzip -n ~/Downloads/PHARMA_GUARDIAN_BELMO_PHASE2_2.0.0.zip -d ~/Projects/guardian-v2
cd ~/Projects/guardian-v2/pharma-guardian
chmod +x scripts/*.sh
./scripts/setup.sh
code .
./scripts/start.sh
```

افتح `http://127.0.0.1:8000` واترك الطرفية تعمل. لا تحتاج كرت الشاشة أو مفتاح ذكاء اصطناعي مدفوع.

في طرفية ثانية:

```bash
cd ~/Projects/guardian-v2/pharma-guardian
./.venv/bin/python -m guardian.reviewer_key
```

انسخ المفتاح الناتج إلى **Unlock reviewer** داخل الصفحة. لا تصوّر المفتاح ولا ترفعه إلى GitHub.

1. اختر **Stock imbalance / PG-001** ثم **Investigate & prepare review**.
2. راجع سجل الأدوات وبطاقة **TRANSFER** والأدلة.
3. اضغط **Approve administrative order**، واكتب السبب، وحدد مربع التأكيد ثم أكّد.
4. افتح **Orders & inbox**: سترى أمرًا محفوظًا وإشعارًا حقيقيًا في صندوق الاختبار المحلي. الكمية الفعلية للمخزون لا تُخصم.
5. جرّب **14-day shortage / PG-002** وارفض الاقتراح؛ عدد الأوامر لن يزيد.

إذا ظهر أن الاقتراح قديم بعد اعتماد أمر آخر، شغّل مهمة جديدة؛ هذه حماية متعمدة من العمل على بيانات قديمة.

للاختبارات:

```bash
./scripts/test.sh
```

لإعادة البداية: أوقف التشغيل بـ Ctrl+C، ثم:

```bash
./scripts/reset_demo.sh --confirm --as-of 2026-12-02
./scripts/start.sh
```

التسجيل الموجود دليل اختبار فعلي بنقرات آلية وموسوم بذلك. فيديو التسليم النهائي يجب أن تسجّله أنت مع قرار موافقة بشري ظاهر؛ السيناريو موجود في `docs/DEMO_SCRIPT.md`.

لم يُنشر مستودع ولم يُرفع شيء للمسابقة. يلزم تجربة جهازك، ومراجعة الصيدلة، وفيديوك النهائي، ورابط مستودع متاح للجنة. الموعد: **15 ديسمبر 2026، الساعة 11:59 مساءً بتوقيت عمّان**.
