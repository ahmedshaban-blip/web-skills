# تركيب السكيل في الـagents

السكيل عبارة عن فولدر فيه `SKILL.md`. أي agent بيقرا سكيلز بالشكل ده هيلاقيه
لما تحطه في مكانه الصح. والأهم إن `wp` يكون على الـPATH.

## Antigravity

```bash
cd web-skills/web-pilot
./wp-install.sh --antigravity
```

بيحط الفولدر في:

```
~/.gemini/config/skills/web-pilot/
├── SKILL.md
├── references/
├── scripts/
│   ├── web_pilot.py
│   └── wp_bridge.mjs
└── ...
```

وبيعمل symlink لـ`wp` في `~/.local/bin/wp`. بعدها اعمل restart للـIDE أو افتح
session جديدة، واكتب للـagent: «استخدم skill اسمه web-pilot».

## Claude Code

```bash
./wp-install.sh --claude
```

المكان: `~/.claude/skills/web-pilot/`.

## جوه مشروع معيّن بس

```bash
./wp-install.sh --project ~/code/my-app
```

المكان: `~/code/my-app/.agents/skills/web-pilot/` — أحسن اختيار لو عايز
السكيل يمشي مع الريبو.

## أي agent تاني

الفولدر هو السكيل: حطّه في المكان اللي الـagent بيقرا منه سكيلز، أو الصق
`SKILL.md` في الـsystem prompt. وبس.

## wp على الـPATH

```bash
./wp-install.sh              # ~/.local/bin/wp -> الفولدر ده
export PATH="$HOME/.local/bin:$PATH"   # لو مش على الـPATH
wp --help
```

على ويندوز: استخدم `wp.cmd` من نفس الفولدر (بيجرّب `py -3` وبعده `python`)،
أو ضيف الفولدر للـPATH.

## تأكد إن كل حاجة تمام

```bash
./wp-install.sh --check
```

بيقولك: نسخة Python، نسخة Node، مكان Playwright، وهل `wp` على الـPATH.
