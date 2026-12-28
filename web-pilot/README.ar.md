# web-pilot

سكيل بيخلي أي agent يشغّل تطبيق ويب شغّال (React، Next.js، أو HTML/CSS/JS عادي)
من التيرمنال: يشوف الصفحة، يضغط، يكتب في الحقول، يعمل scroll، يستنى لحد ما
الصفحة تستقر، ويصوّر — بأقل تكلفة توكنز. الأمر كله `wp`، وبيطبع الصفحة سطور
مرقّمة وبعد كل حركة اللي اتغيّر بس.

## التنصيب

تلات طرق. الأولى هي اللي تستخدمها.

**١. السكربت، من جوه الريبو بعد الـclone (المفضّلة).**

```bash
git clone https://github.com/ahmedshaban-blip/web-skills
cd web-skills/web-pilot
./wp-install.sh --antigravity      # أو --claude، أو --project ~/code/my-app
./wp-install.sh --check
```

بينقل السكيل كله وبيحط `wp` على الـPATH.

**٢. `gh skill install` (الطريقة العامة).**

```bash
gh skill install ahmedshaban-blip/web-skills web-pilot/SKILL.md --agent antigravity
```

يتطلب GitHub CLI 2.90.0 أو أحدث؛ و`gh skill` ما زال في المعاينة العامة.

**٣. يدوي.** انقل الفولدر ده لمكان السكيلز
(`~/.gemini/config/skills/web-pilot/` لـAntigravity، `~/.claude/skills/`
لـClaude Code، أو `.agents/skills/` جوه المشروع)، واتأكد إن `scripts/` موجود
معاه.

## المتطلبات

Python 3.9+ وNode.js 18+. وجوه مشروع الويب، مرة واحدة:

```bash
npm install -D playwright
npx playwright install chromium
```

## تجهيز التطبيق مرة واحدة

```bash
wp setup .                       # بيعرض أوامر التشغيل اللي لقاها ويسأل سؤالين
wp setup . --dev "npm run dev" --url http://localhost:3000
```

مبيخمّنش أمر التشغيل ولا الـURL: من غير إجابات بيطبع اللي لقاه في
`package.json` ويخرج بـ`3` عشان الـagent يسأل. ومبيغيّرش أي حاجة في المشروع.

## كل جلسة

```bash
npm run dev                      # الأمر اللي المستخدم قاله
wp use http://localhost:3000
wp snap
```

وبعدها `wp click #3`، `wp type #4 "a@b.io"`، `wp run "click #3; type #4 hi"`.
المتصفح بيفضل مفتوح بين الأوامر، فأي dialog فتحته بيفضل مفتوح في الأمر اللي
بعده. و`wp stop` بيقفله.

الصفحة اللي الـagent بيقراها هي `SKILL.md` (١٥٠ سطر).

## الاختبارات، لما يطلبها بس

```bash
wp test init                     # مرة لكل تطبيق: tests/ وplaywright.config.ts و.gitignore
wp test record login --success "Welcome"
wp test stop && wp test gen login && wp test run login
```

التفاصيل كلها في `references/playwright.md`: قواعد التسجيل، جدول تحويل
الـselector لـlocator، شكل الملف اللي بيتولّد، والأخطاء.

## التكلفة

على صفحة فيها ١٩ عنصر: الـlisting الخام ٤٦٧٤ حرف، و`wp snap` ٤٩٥، وكل حركة
بعده ١٩. الطريقة والجدول كله في `references/token-budget.md`.

## الملفات

- `SKILL.md` اللي الـagent بيقراه، و`START-HERE.ar.md` أول تشغيل،
  و`INSTALL-ANTIGRAVITY.ar.md` التركيب.
- `scripts/web_pilot.py` الأمر `wp` كله، Python 3 stdlib بس،
  و`scripts/wp_bridge.mjs` ناحية المتصفح: متصفح واحد وsocket محلي ومفيش حالة
  خاصة بيه. ومعاهم `wp` و`wp.cmd` و`wp-install.sh`.
- `references/` التجهيز، كل flag، تدفق الاختبار، الأخطاء، والأرقام المقاسة.
  و`assets/session-prompt.md` برومبت جاهز للـagent.
- `test/` ٧٢ تست، مفيش متصفح ولا dev server مطلوب.

مفيش حاجة هنا مربوطة بـframework معيّن: الصفحة بتتقرا من الـDOM ومن أسماء
الـaccessibility، فـReact وNext.js وVue وSvelte وHTML عادي كلهم شغالين بنفس
الطريقة.

## الحدود

- تابة واحدة، أصل واحد (origin واحد)، والصفحة الأساسية. الـiframes
  والـshadow DOM المقفول والـcanvas ونوافذ المتصفح الأصلية (اختيار ملف،
  طلب صلاحية) برّه الـsnapshot.
- الـsnapshot بيعرض اللي تقدر تعمل عليه حاجة، ومعاه العناوين ورسائل الحالة
  (`role=alert` و`role=status`). مبيقراش محتوى الصفحة: عشان كده استخدم
  `wp find` على جملة متوقعها، أو اقرا السورس.
