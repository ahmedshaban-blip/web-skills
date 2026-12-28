# ابدأ من هنا

## 1. نزّل المتطلبات

```bash
python3 -V      # 3.9 أو أحدث
node -v         # 18 أو أحدث
```

وجوه مشروع الويب، مرة واحدة:

```bash
npm install -D playwright
npx playwright install chromium
```

## 2. عرّف الـwp على المشروع وأمر التشغيل

```bash
wp setup .
```

هيطبع حاجة زي:

```
setup: /home/me/my-app
  candidate dev server: npm run dev   (vite)
ask the user, then run:
  wp setup . --dev "npm run dev" --url http://localhost:3000
question 1: which command starts the dev server?
question 2: which URL does it serve?
```

اسأل المستخدم السؤالين، وبعدها:

```bash
wp setup . --dev "npm run dev" --url http://localhost:3000
```

بيطبع `ok url=...` و`ok dev=...` وسطر الـPlaywright. عايز تشوف من غير ما
يتخزّن حاجة؟ `wp setup . --dev "npm run dev" --url http://localhost:3000 --dry-run`.

## 3. شغّل التطبيق ووصّل الـwp

```bash
npm run dev                      # الأمر اللي المستخدم قاله
wp use http://localhost:3000
wp snap
```

شوفت سطور مرقّمة؟ خلصت. لو الصفحة فاضية أو ناقصة عناصر كتير، يا إما الصفحة
محتواها نص بس، يا إما العناصر جوه iframe أو shadow DOM — `references/setup.md`.

## 4. أول حركة

```bash
wp click #3
```

بيطبع:

```
ok #3 testid=save
+ #9 status "Saved"
```

`+` ظهر، `-` اختفى، `~` اتغيّر، و`=` معناها مفيش حاجة اتغيرت. لو الصفحة
اتغيّرت كلها بيطبع `full 12` وبعدها الصفحة الجديدة.

عايز تعرف الـselector اللي استخدمه؟ `wp click #3 --verbose`.

## 5. خطوات كتير مرة واحدة

```bash
wp run "click #3; type #4 ahmed@x.io; key enter"
```

بيطبع `ok` لكل خطوة وبعدهم diff واحد للصفحة اللي بدأت منها. ولو محتاج تقرا
الصفحة الجديدة في النص: `wp run "click #3; snap; click #12"`.

## 6. القواعد اللي بتخلّيه رخيص

1. حركة واحدة في كل أمر، وبعدها متعملش `snap` تاني — الأمر رجّع التغيير.
2. عارف تسلسل الخطوات؟ `wp run`.
3. `snap` في الأول، وبعد كده بس لو شفت `full` أو رفض ref.
4. متستخدمش `--raw` غير لو في سطر غريب.
5. متطبعش الصفحة للـuser؛ قول عملت إيه في سطر.

## 7. لو طلب منك test

```bash
wp test init                     # مرة واحدة لكل تطبيق
wp test record login --success "Welcome"
wp snap
wp click #4
wp type #5 "ahmed@x.io"
wp test stop
wp test gen login
wp test run login                # pass login (3s)  أو  fail login (4s): <السبب>
```

`wp test init` بيقولك `ok` لكل حاجة موجودة صح، و`added` لكل حاجة ضافها،
و`warn` لأي حاجة محتاجة إيدك — ومبيغيّرش إعدادات اختبار موجودة.

متشغّلش أي حاجة من دي من نفسك: هو بس اللي بيطلب الـtest.

## 8. للـagent

افتح `assets/session-prompt.md` وخد البرومبت الجاهز، غيّر فيه الـURL والهدف،
وابعته في أول الجلسة.
