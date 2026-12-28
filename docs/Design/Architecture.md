# معماری سامانهٔ رزرو

نسخهٔ اولیه با Python، فریم‌ورک Flask و ماژول sqlite3 ساخته شده است. کلاینت درخواست HTTP می‌فرستد و پاسخ JSON می‌گیرد.

```mermaid
flowchart LR
    Client["مرورگر دانشجو"] --> Controller["Flask Controller"]
    Controller --> Service["BookingService"]
    Service --> Repo["ReservationRepository"]
    Repo --> DB[("SQLite")]
    Repo -.-> Models["Equipment / Reservation"]
```

| لایه | فایل | مسئولیت |
|---|---|---|
| رابط کاربر | [صفحه](../../src/templates/index.html)، [رفتار](../../src/static/app.js)، [ظاهر](../../src/static/style.css) | انتخاب حساب، ثبت و لغو نوبت و نمایش نتیجه به فارسی |
| Controller | [app.py](../../src/app.py) | دریافت درخواست، تشخیص هویت آزمایشی، مسیردهی و تبدیل نتیجه یا خطا به پاسخ HTTP |
| Service | [service.py](../../src/service.py) | اعتبارسنجی، یکسان‌سازی زمان، قواعد تداخل و لغو، تعیین مرز تراکنش |
| Repository | [repository.py](../../src/repository.py) | اجرای SQL پارامتری، مدیریت اتصال و تبدیل سطرها به مدل |
| Models | [models.py](../../src/models.py) | نمایش دادهٔ دستگاه و رزرو با کلاس‌های دادهٔ تغییرناپذیر |
| Storage | [schema.sql](../../src/schema.sql) | تعریف جدول‌ها، کلید خارجی و شاخص جست‌وجوی رزروهای هم‌پوشان |

## ارتباط مرورگر با سرویس

Flask صفحهٔ `/` و فایل‌های `/static/` را بدون توکن می‌فرستد. صفحه با انتخاب حساب سارا یا علی توکن آزمایشی متناظر را به درخواست‌های API اضافه می‌کند. این انتخاب برای شبیه‌سازی دو دانشجو است. هر دو توکن برای کاربر مرورگر قابل مشاهده‌اند.

مرورگر زمان محلی یک روز را به UTC تبدیل می‌کند. سرویس دوباره ورودی، وجود دستگاه و تداخل را بررسی می‌کند. پاسخ ۲۰۱ به نمایش نوبت تأییدشده و خطای `time_conflict` به پیام تداخل می‌انجامد. پس از تغییر حساب، ثبت یا لغو، صفحه فهرست همان حساب را از سرور می‌خواند. دکمهٔ به‌روزرسانی تغییرات پنجره‌های دیگر را دریافت می‌کند.

## دلیل انتخاب معماری

یک برنامهٔ لایه‌ای تک‌واحدی برای دامنهٔ کوچک، اجرای محلی را ساده می‌کند و اجازه می‌دهد قانون تداخل در سرویس متمرکز بماند. Controller به جزئیات SQL وابسته نیست. SQLite به سرور جداگانه نیاز ندارد و برای این نمونه تراکنش‌های نوشتن را به‌ترتیب اجرا می‌کند. مستندات رسمی [Flask و SQLite](https://flask.palletsprojects.com/en/stable/tutorial/database/) جزئیات این ساختار را توضیح می‌دهند.

## توضیح کد قابلیت اصلی

این قطعه از متد `book` در سرویس برداشته شده است. قبل از آن، تراکنش با `BEGIN IMMEDIATE` آغاز و زمان‌ها اعتبارسنجی و به UTC تبدیل شده‌اند.

```python
repository = ReservationRepository(connection)
if not repository.equipment_exists(equipment_id):
    raise BookingError(404, "equipment_not_found")
if repository.overlaps(equipment_id, start_text, end_text):
    raise BookingError(409, "time_conflict")
return repository.insert(equipment_id, owner, start_text, end_text)
```

پرس‌وجو شرط `starts_at < new_end AND ends_at > new_start` را تنها روی رزروهای تأییدشدهٔ همان دستگاه اعمال می‌کند. قفل نوشتن پیش از خواندن گرفته می‌شود، بنابراین درخواست دوم پس از پایان تراکنش اول نتیجهٔ جدید را می‌بیند. مدیر زمینهٔ اتصال در خروج موفق تراکنش را تأیید می‌کند و در صورت خطا آن را برمی‌گرداند.

لغو نیز در یک تراکنش انجام می‌شود. جست‌وجو شامل هر دو فیلد شناسهٔ رزرو و مالک است. رزرو لغوشده در تاریخچه می‌ماند و بازه برای درخواست جدید آزاد می‌شود.
