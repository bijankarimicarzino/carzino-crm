# Carzino CRM

یک سیستم مدیریت ارتباط با مشتری (CRM) تحت وب برای شرکت کارزینو.

## نصب
1. نصب Python 3.10+: دانلود از python.org
2. نصب pipenv: `pip install pipenv`
3. نصب وابستگی‌ها: `pipenv install`
4. تنظیم SQL Server Express و ایجاد دیتابیس `carzino-crm`
5. اجرای پروژه: `pipenv run python run.py`

## ساختار پروژه
- `app/`: ماژول اصلی برنامه
  - `routes/`: مسیرهای برنامه (ریشه، داشبورد، احراز هویت)
  - `models/`: مدل‌های دیتابیس (User, Customer)
  - `templates/`: قالب‌های HTML
  - `static/`: فایل‌های استاتیک (CSS، JS، تصاویر، فونت‌ها)
- `tests/`: تست‌های خودکار
- `docs/`: مستندات

## نکات
- مسیر ریشه (`/`) به `/auth/login` هدایت می‌شود.
- فایل `favicon.ico` در `app/static/images` قرار دارد.
- احراز هویت با Flask-Login و Flask-Bcrypt پیاده‌سازی شده.
- جدول `users` برای کاربران و `customers` برای مشتریان.
- سایدبار راست‌چین با تم تیره، لوگوی دایره‌ای، نام شرکت، تاریخ/ساعت آنلاین و دکمه جمع/باز کردن.

## توسعه‌دهندگان
- ساخته شده با Python، Flask، SQL Server Express و Bootstrap 5