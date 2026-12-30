# Steel Preflight

**Find steel parts that overlap and survey points that disagree.** Steel Preflight is a read-only [Codex](https://developers.openai.com/codex/) skill for reviewing exported IFC models and survey DXFs. It gives engineers part IDs, measurements and a list of checks that still need a person.

[دليل الاستخدام بالعربية](#arabic) · [Try the sample](#install) · [Review scope](#scope)

<a id="install"></a>
## 1. Install and try it

Open **Codex on your computer** in a workspace that allows local commands. Copy this prompt into the chat. The practice file is included, so you can test the setup without any client files.

```text
$skill-installer Install https://github.com/Ammata-Growl/steel-preflight/tree/main/skills/steel-preflight for my user account. Set up uv if needed. Run the installed skill on its bundled examples/survey.dxf and tell me what you find.
```

**What to expect**

The [practice survey](skills/steel-preflight/examples/survey.dxf) contains four synthetic observations. Point **P-02** appears twice. Its second position is 5 mm away horizontally and 12 mm higher. Check whether the surveyor measured the same surface twice before deciding which record to use.

| Record | Point | X (mm) | Y (mm) | Elevation (mm) |
| --- | --- | ---: | ---: | ---: |
| 2 | P-02 | 3,000 | 0 | 1,000 |
| 4 | P-02 | 3,003 | 4 | 1,012 |

## 2. Review your files

Start a fresh Codex chat. Attach an IFC, DXF, ZIP or RAR file or give Codex its local path. Paste this prompt.

```text
$steel-preflight Review the attached files. Show the part IDs or survey points I should check first, the measurements, and what you could not verify. Keep the originals unchanged and link the full report.
```

Open the flagged parts in the original model and compare them with the intended connection details. For survey points, confirm the units, point labels and datum with the surveyor.

<a id="arabic"></a>
## دليل الاستخدام بالعربية

**أول مرة**

افتح تطبيق Codex على الكمبيوتر، ثم انسخ الرسالة التالية. يمكنك تجربة الفحص دون مشاركة أي ملفات من مشاريعك.

```text
$skill-installer ثبّت هذه المهارة لحسابي من https://github.com/Ammata-Growl/steel-preflight/tree/main/skills/steel-preflight وجهّز uv إذا لزم الأمر. شغّل الفحص على الملف التجريبي المرفق بالمهارة examples/survey.dxf واشرح لي النتيجة بالعربي.
```

إذا نجحت التجربة، ستظهر النقطة P-02 مرتين بفارق أفقي قدره ٥ مم وفرق ارتفاع قدره ١٢ مم. تأكد من أن القراءتين تخصّان السطح نفسه قبل اعتبار الفرق خطأً.

**لفحص مشروعك**

افتح محادثة جديدة في Codex، وأرفق ملفات المشروع أو اكتب مسارها على الكمبيوتر، ثم أرسل الرسالة التالية.

```text
$steel-preflight افحص الملفات المرفقة واشرح لي النتائج بالعربي. ابدأ بأرقام القطع أو نقاط المساحة التي تحتاج مراجعة، واذكر القياسات وما تعذّر فحصه. اترك الملفات الأصلية كما هي وأعطني رابط التقرير الكامل.
```

الفحص مبدئي ويحتاج إلى مراجعة المهندس المسؤول قبل اعتماد التصميم أو التصنيع. استخدم بيئة عمل معتمدة من شركتك، ولا ترفع ملفات المشروع أو التقارير إلى مستودع GitHub العام.

<a id="scope"></a>
## Review scope

| Input | What the skill checks | What still needs review |
| --- | --- | --- |
| IFC | Possible intersections among beams, columns and plates within each model. Reports element IDs, references and approximate shared volume where available. | Intentional joints, project tolerances, bolts, welds, structural capacity and code compliance. |
| DXF | Repeated point labels, identical coordinates, differences in horizontal position and elevation, and selected malformed headers. | Point identity, drawing units, control points and alignment with the model. |
| ZIP or RAR | Supported IFC and DXF entries, each reviewed separately. | Other file types, nested archives and comparisons across files. |

The default 1 mm geometry setting filters candidates. Only the responsible engineer can determine whether a finding violates project requirements or affects fabrication.

## Setup and privacy

- No Tekla installation is required for exports. The first run may download [uv](https://docs.astral.sh/uv/), Python 3.12 and the libraries declared in [review.py](skills/steel-preflight/scripts/review.py). If RAR extraction fails, use UnRAR or provide a ZIP or loose files.
- The helper reads the files locally and writes a new JSON report. The agent may process findings through its configured provider. Use an approved workspace and keep project files and reports out of public GitHub issues.
- For a manual smoke test from the repository root, run the command below. Choose an unused output filename each time.

```sh
uv run --no-project --script skills/steel-preflight/scripts/review.py --out sample-report.json skills/steel-preflight/examples/survey.dxf
```
