from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db, role_required
from app.models.user import User
from app.models.customer import Customer
from app.models.service import Service
from datetime import datetime

bp = Blueprint('operator', __name__, url_prefix='/operator')

@bp.route('/manage', methods=['GET', 'POST'])
@login_required
@role_required(['admin', 'operator'])  # ادمین و اپراتور دسترسی دارن
def manage_users():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        if not all([username, password, role]):
            flash('نام کاربری، رمز عبور و نقش اجباری هستند.', 'danger')
            return redirect(url_for('operator.manage_users'))
        if User.query.filter_by(username=username).first():
            flash('این نام کاربری قبلاً وجود دارد.', 'danger')
            return redirect(url_for('operator.manage_users'))
        user = User(username=username)
        user.set_password(password)
        user.role = role
        try:
            db.session.add(user)
            db.session.commit()
            flash('کاربر با موفقیت ثبت شد!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'خطا در ثبت کاربر: {str(e)}', 'danger')
        return redirect(url_for('operator.manage_users'))
    users = User.query.all()
    return render_template('manage_operators.html', users=users)

@bp.route('/dashboard')
@login_required
@role_required(['operator'])  # فقط اپراتور دسترسی داره
def operator_dashboard():
    # تعداد کل مشتری‌ها
    total_customers = Customer.query.count()
    # تعداد کل سرویس‌ها
    total_services = Service.query.count()
    # تعداد کل مشتریان منقضی‌شده
    expired_customers = Customer.query.filter(Customer.subscription_expiry_date < datetime.now()).count()
    # تعداد کل مشتریان اقساط
    installment_customers = Customer.query.filter_by(plan_type="اقساط").count()
    return render_template("operator_dashboard.html",
                          total_customers=total_customers,
                          total_services=total_services,
                          expired_customers=expired_customers,
                          installment_customers=installment_customers)

@bp.route('/manage/edit/<int:user_id>', methods=['GET', 'POST'])
@login_required
@role_required(['admin', 'operator'])  # ادمین و اپراتور دسترسی دارن
def edit_user(user_id):
    user = User.query.get_or_404(user_id)
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        if username and username != user.username and User.query.filter_by(username=username).first():
            flash('این نام کاربری قبلاً وجود دارد.', 'danger')
            return redirect(url_for('operator.edit_user', user_id=user_id))
        user.username = username or user.username
        if password:
            user.set_password(password)
        user.role = role
        try:
            db.session.commit()
            flash('کاربر با موفقیت ویرایش شد!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'خطا در ویرایش کاربر: {str(e)}', 'danger')
        return redirect(url_for('operator.manage_users'))
    return render_template('edit_operator.html', user=user)

@bp.route('/manage/delete/<int:user_id>', methods=['GET', 'POST'])
@login_required
@role_required(['admin', 'operator'])  # ادمین و اپراتور دسترسی دارن
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.role == 'admin' and not role_required.is_admin(current_user):
        flash('حذف ادمین توسط اپراتور مجاز نیست.', 'danger')
        return redirect(url_for('operator.manage_users'))
    if request.method == 'POST':
        try:
            db.session.delete(user)
            db.session.commit()
            flash('کاربر با موفقیت حذف شد!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'خطا در حذف کاربر: {str(e)}', 'danger')
    return redirect(url_for('operator.manage_users'))