from app import create_app, db, bcrypt
from app.models.user import User

app = create_app()
with app.app_context():
    try:
        # اگر قبلاً کاربر admin بود، پاکش کن
        existing = User.query.filter_by(username='admin').first()
        if existing:
            db.session.delete(existing)
            db.session.commit()

        # ساخت کاربر admin با رمز عبور هش شده
        new_user = User(username='admin', role='admin')
        new_user.set_password('admin123')  # هش رمز عبور
        db.session.add(new_user)
        db.session.commit()

        print("کاربر با نام کاربری 'admin' و رمز 'admin123' با موفقیت اضافه شد.")
    except Exception as e:
        print(f"خطا در افزودن کاربر: {str(e)}")

