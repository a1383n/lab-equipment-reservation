# نمودارهای تحلیل و طراحی

نمودارها با Mermaid ساخته شده‌اند و در GitHub قابل مشاهده‌اند. در نمودارهای توالی، مرورگر به نمایندگی از دانشجو پیام‌های HTTP را می‌فرستد. انتخاب سارا یا علی تنها حساب آزمایشی را عوض می‌کند و نقش تازه‌ای ایجاد نمی‌کند. [نمودار معماری](../Design/Architecture.md) جایگاه مرورگر را نشان می‌دهد.

## Use Case

دانشجو با توکن آزمایشی به چهار قابلیت دسترسی دارد. بررسی هویت پیش‌شرط همهٔ درخواست‌هاست.

```mermaid
flowchart LR
    Student["دانشجو"]
    subgraph System["سامانهٔ رزرو تجهیزات"]
        direction TB
        Catalog(["مشاهدهٔ تجهیزات"])
        Book(["ثبت رزرو"])
        Mine(["مشاهدهٔ رزروهای شخصی"])
        Cancel(["لغو رزرو آینده"])
    end
    Student --- Catalog & Book & Mine & Cancel
```

## Activity 1 · ثبت رزرو

اعتبار داده، وجود دستگاه و تداخل به ترتیب بررسی می‌شوند. تصمیم مربوط به تداخل و ثبت در یک تراکنش انجام می‌گیرد.

```mermaid
flowchart TD
    Start((شروع)) --> Input["دریافت درخواست از دانشجوی احرازشده"]
    Input --> Valid{"ورودی و بازه معتبر است؟"}
    Valid -->|خیر| Bad["400 · ورودی نامعتبر"]
    Valid -->|بله| Exists{"دستگاه وجود دارد؟"}
    Exists -->|خیر| Missing["404 · دستگاه یافت نشد"]
    Exists -->|بله| Overlap{"رزرو تأییدشدهٔ هم‌پوشان هست؟"}
    Overlap -->|بله| Conflict["409 · تداخل"]
    Overlap -->|خیر| Save["ثبت رزرو و تأیید تراکنش"]
    Save --> Created["201 · رزرو تأیید شد"]
    Bad & Missing & Conflict & Created --> Stop((پایان))
```

## Activity 2 · لغو رزرو

سامانه بعد از احراز هویت، رزرو را در محدودهٔ مالک جست‌وجو می‌کند. لغو تکراری همان نتیجه را برمی‌گرداند.

```mermaid
flowchart TD
    Start((شروع)) --> Find["جست‌وجوی رزرو با شناسه و مالک"]
    Find --> Found{"رزرو یافت شد؟"}
    Found -->|خیر| Missing["404 · یافت نشد"]
    Found -->|بله| WasCancelled{"قبلاً لغو شده؟"}
    WasCancelled -->|بله| OK["200 · وضعیت لغوشده"]
    WasCancelled -->|خیر| HasStarted{"زمان شروع رسیده؟"}
    HasStarted -->|بله| Conflict["409 · شروع شده"]
    HasStarted -->|خیر| Save["ثبت وضعیت لغوشده"]
    Save --> OK
    Missing & Conflict & OK --> Stop((پایان))
```

## Class Diagram

مدل تجهیزات و رزرو از منطق کاربردی مستقل است. مالک در نسخهٔ اولیه شناسهٔ متنی است و موجودیت جداگانه‌ای در پایگاه ندارد.

```mermaid
classDiagram
    class BookingService {
        +list_equipment()
        +list_reservations(owner)
        +book(owner, payload) Reservation
        +cancel(owner, reservation_id) Reservation
    }
    class ReservationRepository {
        +list_equipment()
        +equipment_exists(equipment_id)
        +overlaps(equipment_id, start, end)
        +insert(equipment_id, owner, start, end) Reservation
        +get_for_owner(reservation_id, owner) Reservation
        +list_for_owner(owner)
        +cancel(reservation_id)
    }
    class Equipment {
        +int id
        +str name
    }
    class Reservation {
        +int id
        +int equipment_id
        +str owner
        +str starts_at
        +str ends_at
        +str status
    }
    BookingService ..> ReservationRepository : uses
    ReservationRepository ..> Equipment : reads
    ReservationRepository ..> Reservation : reads and writes
    Equipment "1" <-- "0..*" Reservation : equipment_id
```

## Sequence 1 · ثبت رزرو

برای دانشجوی احرازشده و ورودی معتبر، سرویس کنترل تداخل و درج را در یک تراکنش انجام می‌دهد.

```mermaid
sequenceDiagram
    actor Student as مرورگر دانشجو
    participant HTTP as Flask Controller
    participant Service as BookingService
    participant Repo as ReservationRepository
    participant DB as SQLite
    Student->>HTTP: POST /reservations
    HTTP->>Service: book(owner, payload)
    Service->>DB: BEGIN IMMEDIATE
    Service->>Repo: equipment_exists(id)
    Repo->>DB: SELECT equipment
    DB-->>Repo: موجود
    Repo-->>Service: True
    Service->>Repo: overlaps(equipment, start, end)
    Repo->>DB: SELECT confirmed overlaps
    DB-->>Repo: نتیجهٔ جست‌وجو
    Repo-->>Service: وضعیت تداخل
    alt تداخل
        Service->>DB: ROLLBACK
        Service-->>HTTP: time_conflict
        HTTP-->>Student: 409 Conflict
    else بازه آزاد
        Service->>Repo: insert(...)
        Repo->>DB: INSERT reservation
        Repo-->>Service: Reservation
        Service->>DB: COMMIT
        Service-->>HTTP: Reservation
        HTTP-->>Student: 201 Created
    end
```

## Sequence 2 · لغو رزرو

در سناریوی لغوِ نوبت آینده، واکشی به مالک محدود است. رزرو پس از ثبت وضعیت جدید دیگر در بررسی تداخل لحاظ نمی‌شود.

```mermaid
sequenceDiagram
    actor Student as مرورگر دانشجو
    participant HTTP as Flask Controller
    participant Service as BookingService
    participant Repo as ReservationRepository
    participant DB as SQLite
    Student->>HTTP: POST /reservations/id/cancel
    HTTP->>Service: cancel(owner, id)
    Service->>DB: BEGIN IMMEDIATE
    Service->>Repo: get_for_owner(id, owner)
    Repo->>DB: SELECT by id and owner
    DB-->>Repo: رکورد یا نتیجهٔ خالی
    Repo-->>Service: Reservation or None
    alt رزرو متعلق به کاربر یافت نشد
        Service->>DB: ROLLBACK
        Service-->>HTTP: reservation_not_found
        HTTP-->>Student: 404 Not Found
    else رزرو آینده و تأییدشده است
        Service->>Repo: cancel(id)
        Repo->>DB: UPDATE status
        Service->>DB: COMMIT
        Service-->>HTTP: cancelled Reservation
        HTTP-->>Student: 200 OK
    end
```

## State Diagram

درخواست نامعتبر رکوردی ایجاد نمی‌کند. گذشت زمان وضعیت ذخیره‌شده را تغییر نمی‌دهد، اما پس از شروع امکان لغو از بین می‌رود. پاسخ لغو تکراری وضعیت رکورد را تغییر نمی‌دهد.

```mermaid
stateDiagram-v2
    state "تأییدشده · confirmed" as Confirmed
    state "لغوشده · cancelled" as Cancelled
    [*] --> Confirmed : ثبت موفق
    Confirmed --> Cancelled : لغو توسط مالک پیش از شروع
    Cancelled --> Cancelled : تکرار لغو توسط مالک
```
