from app import create_app, db, bcrypt
from app.models.user import User

app = create_app()  # فراخوانی تابع برای ساخت app
with app.app_context():
    try:
        new_user = User(username='admin', password='')
        new_user.set_password('admin123')  # رمز دلخواه
        db.session.add(new_user)
        db.session.commit()
        print("کاربر با نام کاربری 'admin' و رمز 'admin123' با موفقیت اضافه شد.")
    except Exception as e:
        print(f"خطا در افزودن کاربر: {str(e)}")