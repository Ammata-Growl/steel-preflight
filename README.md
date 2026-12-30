# Tekla Design Review

A Codex skill for preliminary reviews of steel IFC exports and survey DXFs. It also reads ZIP and RAR packages. You can review exported files without installing Tekla.

## Install once in Codex

Paste this into a local Codex chat with permission to run commands.

```text
$skill-installer Install https://github.com/Ammata-Growl/tekla-design-review/tree/main/skills/tekla-design-review for my user account. Check for uv and install it for my user if needed. Run the installed skill’s review.py with uv run --no-project --script and --help to verify setup. Tell me if I need UnRAR for .rar files.
```

The first run may download [uv](https://docs.astral.sh/uv/), Python 3.12 and the Python libraries declared in the script. For RAR packages, install UnRAR or provide a ZIP or loose IFC and DXF files instead.

## Review a project

Start a new Codex chat, attach the files or provide their local paths, then paste this prompt.

```text
$tekla-design-review Review the attached IFC, DXF, ZIP or RAR files. Show possible clashes by part ID, repeated survey points and any missing data. Give me the measurements, what to verify in Tekla, what you couldn't check and a link to the full report. Keep the originals unchanged.
```

### بالعربية

بعد التثبيت، افتح محادثة جديدة في Codex وأرفق ملفات المشروع أو اذكر مساراتها المحلية، ثم أرسل النص التالي.

```text
$tekla-design-review افحص ملفات المشروع المرفقة. اعرض التداخلات المحتملة مع أرقام القطع ونقاط المساحة المكررة والبيانات الناقصة. اذكر القياسات وما ينبغي مراجعته في Tekla وما تعذر فحصه. أعطني رابط التقرير الكامل واترك الملفات الأصلية دون تعديل.
```

## What the results mean

- The helper screens beams, columns and plates within each IFC. It uses a 1 mm screening setting by default. The project engineer determines acceptable tolerances and whether a connection is intentional.
- The DXF check uses survey point records and their labels. Verify units, point identity and elevations with the surveyor. The helper does not align survey and model coordinates.
- The skill produces a local JSON report. It does not verify bolt or weld design, structural capacity, code compliance or fabrication readiness. The responsible engineer reviews the findings.
- The helper runs locally. Your agent may process project information through its configured provider. Use an approved workspace and keep project files and reports out of the public repository.
