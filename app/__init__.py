from flask import Flask, abort, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user
from flask_bcrypt import Bcrypt
from functools import wraps  # اضافه کردن wraps
from flask_migrate import Migrate

db = SQLAlchemy()
login_manager = LoginManager()
bcrypt = Bcrypt()

# دکوراتور سفارشی برای کنترل دسترسی
def role_required(allowed_roles):
    def decorator(f):
        @wraps(f)  # اضافه کردن wraps برای حفظ اسم و مستندات تابع اصلی
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('auth.login'))
            if current_user.role not in allowed_roles:
                abort(403)  # ارور 403 برای دسترسی ممنوع
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def create_app():
    app = Flask(__name__)
    
    app.config.from_object("app.config.Config")
    
    db.init_app(app)
    migrate = Migrate(app, db)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    bcrypt.init_app(app)
    
    @login_manager.user_loader
    def load_user(user_id):
        from app.models.user import User
        return User.query.get(int(user_id))
    
    from app.routes import main, auth, customer, service, search, operator, rescuer_garage
    app.register_blueprint(main.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(customer.bp, url_prefix='/customer')
    app.register_blueprint(service.bp)
    app.register_blueprint(search.bp)
    app.register_blueprint(operator.bp)
    app.register_blueprint(rescuer_garage.bp)
    
    with app.app_context():
        db.create_all()
    
    return app
