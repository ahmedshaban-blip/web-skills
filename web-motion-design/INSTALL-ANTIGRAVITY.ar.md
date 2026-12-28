# التثبيت على Antigravity

Antigravity بيقرا قواعد الشغل من `.agent/rules/` جوه المشروع، فالطريقة إنك تحط الـ skill جوه المشروع وتضيف قاعدة بتشاور عليه.

## 1) انسخ الـ skill جوه المشروع

```bash
mkdir -p .agent/rules
cp -r web-motion-design .agent/
```

الشكل النهائي:

```
project/
├── .agent/
│   ├── rules/
│   │   └── web-motion-design.md
│   └── web-motion-design/
│       ├── SKILL.md
│       └── references/
└── src/
```

## 2) اعمل ملف القاعدة

`.agent/rules/web-motion-design.md`:

```markdown
# Web screen design
قبل تصميم أو تعديل أو تحريك أي صفحة، اقرأ
`.agent/web-motion-design/SKILL.md` وكل ملفات المرجع اللي هو بيشاور عليها، واتبعها.
```

## 3) جرّبه

اطلب في Antigravity:

> استخدم `web-motion-design` على صفحة التسجيل، ووضع الحركة متوسط.

لو رد بإنه هيقرا التوكنز الأول ويسألك 5 أسئلة بالكتير، يبقى شايفه صح.

## 4) لو Antigravity عندك بيقرا القواعد من مسار تاني

حط نفس السطر في المكان اللي قواعده بتتقرا منه. الـ skill نفسه مش فارق معاه فين مكانه، المهم إن `SKILL.md` والـ `references/` جنب بعض.

## 5) حاجات تخص الويب

- خلي الـ agent يشغّل سيرفر التطوير بتاعك (`npm run dev` أو `next dev`) ويصوّر الصفحة قبل وبعد.
- لو المشروع فيه Tailwind، قول له يستخدم `motion-safe:` و `motion-reduce:` بدل ما يكتب كلاس تاني.
- الـ audit شغّله في التيرمينال: `python3 scripts/motion_audit.py src app --strict`.
- أي حركة لازم تكون متقيّدة بـ `prefers-reduced-motion`؛ ده مش اختياري حتى لو التصميم طالب عكسه.
