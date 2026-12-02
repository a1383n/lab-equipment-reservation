# رزرو تجهیزات آزمایشگاه

پروژهٔ پایانی آزمایشگاه مهندسی نرم‌افزار، مسیر **Backend Development**. سامانه ثبت رزرو دستگاه، جلوگیری از هم‌پوشانی، نمایش تاریخچهٔ شخصی و لغو نوبت پیش از شروع را از طریق API انجام می‌دهد.

## اجرا در PowerShell

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m flask --app src.app run
```

سرور روی `http://127.0.0.1:5000` اجرا می‌شود و داده‌ها را در `instance/lab.sqlite` نگه می‌دارد. توکن‌های آزمایشی `student-a-demo` و `student-b-demo` برای نمایش محلی‌اند. همهٔ عملیات زیر سرآیند `Authorization: Bearer <token>` می‌خواهند.

| عملیات | مسیر | پاسخ موفق |
|---|---|---|
| دریافت تجهیزات | `GET /equipment` | `200` با نام و شناسهٔ دستگاه‌ها |
| ایجاد رزرو | `POST /reservations` | `201` با رکورد رزرو |
| دیدن رزروهای خود | `GET /reservations` | `200` با فهرست شخصی |
| لغو رزرو آینده | `POST /reservations/<id>/cancel` | `200` با وضعیت `cancelled` |

درخواست ایجاد رزرو باید JSON با سه فیلد `equipment_id`، `starts_at` و `ends_at` باشد. زمان‌ها با ISO 8601 و اختلاف زمانی یا نشانگر Z وارد می‌شوند. نمونهٔ ساخت درخواست با تاریخ فردا:

```powershell
$headers = @{ Authorization = 'Bearer student-a-demo' }
$start = [DateTimeOffset]::UtcNow.AddDays(1)
$body = @{ equipment_id = 1; starts_at = $start.ToString('yyyy-MM-ddTHH:mm:ssK'); ends_at = $start.AddHours(1).ToString('yyyy-MM-ddTHH:mm:ssK') } | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:5000/reservations -Method Post -Headers $headers -ContentType 'application/json' -Body $body
```

## دمو و آزمون

```powershell
.venv/Scripts/python demo.py
.venv/Scripts/python -m unittest discover -s tests -v
```

دمو یک سرور موقت روی پورت آزاد بالا می‌آورد و توالی ثبت، تداخل، بررسی فهرست، لغو و ثبت مجدد را با درخواست واقعی HTTP نمایش می‌دهد. هر اجرا پایگاه موقت تازه دارد.

## فناوری و مستندات

- Python و Flask برای HTTP و JSON، SQLite برای ذخیره‌سازی، unittest برای آزمون‌ها و Mermaid برای نمودارها.
- [سند نیازمندی‌ها (PDF)](docs/SRS.pdf) و [نسخهٔ قابل‌ویرایش HTML](docs/SRS.html)
- [نمودارهای تحلیل و طراحی](docs/Diagrams/README.md)
- [معماری بک‌اند و توضیح کد](docs/Design/Architecture.md)
- [راهنمای ارائهٔ نهایی](docs/Presentation.md)
- [کد منبع](src/) و [آزمون‌ها](tests/)
