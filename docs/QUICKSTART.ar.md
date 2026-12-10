# البدء السريع مع API Forge وSQLite

يشرح هذا الدليل طريقة إنشاء قاعدة بيانات تجريبية محلية، وفحص بنيتها، وتوليد ملف OpenAPI، ثم التأكد من أن الخادم يعمل. تحتاج إلى Python 3.10 أو أحدث وبيئة Bash مع `curl`. نفّذ الأوامر من المجلد الرئيسي للمستودع؛ لا تحتاج إلى تثبيت الحزمة.

## ١. أنشئ قاعدة بيانات تجريبية

ينشئ `mktemp` مجلدًا جديدًا لكل تجربة. لا تستبدل هذا المسار بملف قاعدة بيانات حقيقي: يعيد أمر `init` إنشاء جدولي `authors` و`books` إذا كانا موجودين في الملف المحدد.

```bash
demo_dir=$(mktemp -d) &&
PYTHONPATH=src python3 -m api_forge init --db "$demo_dir/starter.db" &&
PYTHONPATH=src python3 -m api_forge scan --db "$demo_dir/starter.db" &&
PYTHONPATH=src python3 -m api_forge openapi --db "$demo_dir/starter.db" --out "$demo_dir/openapi.json"
```

يعرض `scan` وصفًا بصيغة JSON للجدولين، بما فيه علاقة `books.author_id` بجدول `authors`. يحتوي ملف `openapi.json` على وصف OpenAPI بالإصدار `3.1.0`، ومن مساراته `/api/authors` و`/api/books`.

## ٢. شغّل الخادم على جهازك فقط

في نافذة الطرفية نفسها، شغّل الخادم:

```bash
PYTHONPATH=src python3 -m api_forge serve --db "$demo_dir/starter.db" --host 127.0.0.1 --port 8000
```

اتركه يعمل وافتح نافذة طرفية ثانية:

```bash
curl --fail --silent --show-error http://127.0.0.1:8000/health
```

الاستجابة المتوقعة:

```json
{"status":"ok","connector":"sqlite"}
```

لإيقاف الخادم، اضغط `Ctrl+C` في النافذة الأولى. استخدم بيانات التجربة فقط وأبقِ الخادم على `127.0.0.1`: هذه النسخة لا توفّر مصادقة أو صلاحيات للمستخدمين ولا تصلح للنشر العام.

للمزيد، راجع [الدليل التطبيقي بالإنجليزية](PROOF.md).
