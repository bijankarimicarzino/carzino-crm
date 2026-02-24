from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models.customer import Customer
from app.models.service import Service
from app import db
from datetime import datetime
import jdatetime
import pandas as pd
from io import BytesIO
from flask import send_file
from app import role_required
import re
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from flask import current_app, session
import random
import string
import requests

bp = Blueprint('customer', __name__)


# تنظیمات توکن
def generate_token(mobile_one):
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    return serializer.dumps(mobile_one)

def verify_token(token, expiration=1800):  # 30 دقیقه
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    try:
        mobile_one = serializer.loads(token, max_age=expiration)
        return mobile_one
    except (BadSignature, SignatureExpired):
        return None

# تولید OTP
def generate_otp():
    return ''.join(random.choices(string.digits, k=6))

# ارسال پیامک OTP
def send_otp(mobile_one, otp):
    api_key = "OWY0NWQyOGUtY2FkMy00ZWNhLThjNzItMDViNGRkN2NkNzBjZjE5Yzg5ZDhmNjczZDFjNDQ4MTFjYmNjYjE2Njg3MTQ="
    url = "http://edge.ippanel.com/v1/api/send"
    headers = {"Authorization": api_key, "Content-Type": "application/json"}
    data = {
        "sending_type": "pattern",
        "from_number": "+9890002904",
        "code": "kwdquy86iefdwgd",
        "recipients": [mobile_one],
        "params": {"code": otp}
    }
    try:
        response = requests.post(url, json=data, headers=headers)
        current_app.logger.debug(f"SMS sent: Status={response.status_code}, Response={response.text}")
        if response.status_code == 200:
            flash("کد فعال‌سازی به شماره شما ارسال شد.", "success")
            return True
        else:
            current_app.logger.error(f"SMS failed: {response.text}")
            flash(f"خطا در ارسال پیامک: {response.text}", "danger")
            return False
    except Exception as e:
        current_app.logger.error(f"SMS error: {e}")
        flash(f"خطا در ارسال پیامک: {str(e)}", "danger")
        return False

@bp.route("/activate", methods=["GET", "POST"])
def activate():
    if request.method == "POST":
        mobile_one = request.form.get("mobile_one", "").strip()
        if not mobile_one:
            flash("شماره موبایل اجباری است.", "danger")
            return render_template("activate_login.html")
        if not re.match(r'^09\d{9}$', mobile_one):
            flash("شماره موبایل باید با 09 شروع شده و 11 رقم باشد.", "danger")
            return render_template("activate_login.html")
        customer = Customer.query.filter_by(mobile_one=mobile_one).first()
        if not customer:
            flash("شماره موبایل در سیستم ثبت نشده است.", "danger")
            return render_template("activate_login.html")
        otp = generate_otp()
        session['otp'] = otp
        session['mobile_one'] = mobile_one
        session['otp_sent'] = True
        if send_otp(mobile_one, otp):
            return render_template("activate_login.html")
        return render_template("activate_login.html")
    session.pop('otp_sent', None)  # ریست وضعیت برای GET
    return render_template("activate_login.html")

@bp.route("/verify_otp", methods=["POST"])
def verify_otp():
    otp = request.form.get("otp", "").strip()
    if not otp:
        flash("کد فعال‌سازی اجباری است.", "danger")
        return render_template("activate_login.html")
    if 'otp' not in session or 'mobile_one' not in session:
        flash("لطفاً دوباره شماره موبایل وارد کنید.", "danger")
        session.pop('otp_sent', None)
        return redirect(url_for("customer.activate"))
    if session['otp'] != otp or session['mobile_one'] != request.form.get("mobile_one", session['mobile_one']).strip():
        flash("کد فعال‌سازی نامعتبر است.", "danger")
        return render_template("activate_login.html")
    mobile_one = session['mobile_one']
    token = generate_token(mobile_one)
    session.pop('otp', None)
    session.pop('mobile_one', None)
    session.pop('otp_sent', None)
    return redirect(url_for("customer.activate_confirm", token=token))

@bp.route("/resend_otp", methods=["POST"])
def resend_otp():
    mobile_one = request.form.get("mobile_one", "").strip()
    if not mobile_one:
        flash("شماره موبایل اجباری است.", "danger")
        session.pop('otp_sent', None)
        return redirect(url_for("customer.activate"))
    if not re.match(r'^09\d{9}$', mobile_one):
        flash("شماره موبایل باید با 09 شروع شده و 11 رقم باشد.", "danger")
        session.pop('otp_sent', None)
        return redirect(url_for("customer.activate"))
    customer = Customer.query.filter_by(mobile_one=mobile_one).first()
    if not customer:
        flash("شماره موبایل در سیستم ثبت نشده است.", "danger")
        session.pop('otp_sent', None)
        return redirect(url_for("customer.activate"))
    otp = generate_otp()
    session['otp'] = otp
    session['mobile_one'] = mobile_one
    session['otp_sent'] = True
    send_otp(mobile_one, otp)
    return render_template("activate_login.html")

@bp.route("/activate/confirm/<token>", methods=["GET", "POST"])
def activate_confirm(token):
    mobile_one = verify_token(token)
    if not mobile_one:
        flash("لینک فعال‌سازی نامعتبر یا منقضی شده است.", "danger")
        return redirect(url_for("customer.activate"))
    
    customer = Customer.query.filter_by(mobile_one=mobile_one).first()
    if not customer:
        flash("مشتری یافت نشد.", "danger")
        return redirect(url_for("customer.activate"))
    
    # تبدیل تاریخ‌ها به شمسی - همیشه انجام بده
    customer.shamsi_issue = (
        jdatetime.datetime.fromgregorian(datetime=customer.subscription_issue_date).strftime('%Y/%m/%d')
        if customer.subscription_issue_date else "نامشخص"
    )
    customer.shamsi_expiry = (
        jdatetime.datetime.fromgregorian(datetime=customer.subscription_expiry_date).strftime('%Y/%m/%d')
        if customer.subscription_expiry_date else "نامشخص"
    )
    
    # بررسی اینکه آیا کاربر اطلاعات تکمیلی رو قبلاً وارد کرده یا نه
    # اگر هر کدام از فیلدهای تکمیلی مقدار داشته باشند، یعنی کاربر قبلاً فرم رو ثبت کرده
    customer_has_completed = bool(
        customer.car_model or 
        customer.car_color or 
        customer.car_plate or 
        customer.national_code or 
        customer.mobile_two
    )
    
    # اگر کاربر قبلاً اطلاعات تکمیلی رو وارد کرده، فقط نمایش بده
    if customer_has_completed:
        flash("اطلاعات شما قبلاً تکمیل و ثبت شده است.", "info")
        return render_template("activate_confirm.html", customer=customer, form_completed=True)
    
    # اگر درخواست POST باشه و کاربر اطلاعات تکمیلی رو نداده باشه
    if request.method == "POST":
        subscription_code_input = request.form.get("subscription_code", "").strip()
        
        if not subscription_code_input:
            flash("کد اشتراک اجباری است.", "danger")
            return render_template("activate_confirm.html", customer=customer, form_completed=False)
        
        # حذف شرط مقایسه کد اشتراک - کاربر می‌تواند هر کدی وارد کند
        # کد وارد شده توسط کاربر جایگزین کد قبلی می‌شود
        
        try:
            # به‌روزرسانی کد اشتراک با کد وارد شده توسط کاربر
            customer.subscription_code = subscription_code_input
            
            # ثبت اطلاعات تکمیلی
            customer.car_model = request.form.get("car_model", "").strip() or None
            customer.car_color = request.form.get("car_color", "").strip() or None
            customer.car_plate = request.form.get("car_plate", "").strip() or None
            customer.national_code = request.form.get("national_code", "").strip() or None
            customer.mobile_two = request.form.get("mobile_two", "").strip() or None
            customer.updated_at = datetime.now()
            
            # اعتبارسنجی کد ملی
            if customer.national_code and not re.match(r'^\d{10}$', customer.national_code):
                flash("کد ملی باید 10 رقم باشد.", "danger")
                return render_template("activate_confirm.html", customer=customer, form_completed=False)
            
            # اعتبارسنجی موبایل دوم
            if customer.mobile_two and not re.match(r'^09\d{9}$', customer.mobile_two):
                flash("شماره موبایل دوم باید با 09 شروع شده و 11 رقم باشد.", "danger")
                return render_template("activate_confirm.html", customer=customer, form_completed=False)
            
            db.session.commit()
            
            # تبدیل مجدد تاریخ‌ها بعد از ثبت
            customer.shamsi_issue = (
                jdatetime.datetime.fromgregorian(datetime=customer.subscription_issue_date).strftime('%Y/%m/%d')
                if customer.subscription_issue_date else "نامشخص"
            )
            customer.shamsi_expiry = (
                jdatetime.datetime.fromgregorian(datetime=customer.subscription_expiry_date).strftime('%Y/%m/%d')
                if customer.subscription_expiry_date else "نامشخص"
            )
            
            flash("اطلاعات تکمیلی با موفقیت ثبت شد.", "success")
            
            # بعد از ثبت موفق، همین صفحه رو با حالت تکمیل شده نمایش بده
            return render_template("activate_confirm.html", customer=customer, form_completed=True)
            
        except Exception as e:
            db.session.rollback()
            flash(f"خطا در ثبت اطلاعات: {str(e)}", "danger")
            return render_template("activate_confirm.html", customer=customer, form_completed=False)
    
    # برای GET request، صفحه فرم رو نمایش بده
    return render_template("activate_confirm.html", customer=customer, form_completed=False)

@bp.route("/add", methods=["GET", "POST"])
@login_required
@role_required(['admin', 'operator'])
def add_customer():
    if request.method == "POST":
        try:
            # دریافت و بررسی فیلدهای اجباری
            mobile_one = request.form.get("mobile_one", "").strip()
            issue_date = request.form.get("subscription_issue_date", "").strip()
            expiry_date = request.form.get("subscription_expiry_date", "").strip()
            created_at_jalali = request.form.get("created_at_jalali", "").strip()
            
            if not all([mobile_one, issue_date, expiry_date, created_at_jalali]):
                flash("شماره موبایل، تاریخ صدور، تاریخ انقضا و تاریخ ثبت اجباری هستند.", "danger")
                return redirect(url_for("customer.add_customer"))
            
            # بررسی فرمت شماره موبایل
            if not re.match(r'^09\d{9}$', mobile_one):
                flash("شماره موبایل باید با 09 شروع شده و 11 رقم باشد.", "danger")
                return redirect(url_for("customer.add_customer"))
            
            # بررسی کد ملی
            national_code = request.form.get("national_code", "").strip()
            if national_code and not re.match(r'^\d{10}$', national_code):
                flash("کد ملی باید 10 رقم باشد.", "danger")
                return redirect(url_for("customer.add_customer"))
            
            # بررسی کد اشتراک تکراری
            subscription_code = request.form.get("subscription_code", "").strip()
            if subscription_code:
                existing_customer = Customer.query.filter_by(subscription_code=subscription_code).first()
                if existing_customer:
                    flash("کد اشتراک تکراری است.", "danger")
                    return redirect(url_for("customer.add_customer"))
            
            # تبدیل تاریخ‌ها
            try:
                issue_date_obj = datetime.strptime(issue_date, "%Y-%m-%d")
                expiry_date_obj = datetime.strptime(expiry_date, "%Y-%m-%d")
                # تبدیل تاریخ شمسی به میلادی
                year, month, day = map(int, created_at_jalali.split("/"))
                created_at = jdatetime.datetime(year=year, month=month, day=day, hour=11, minute=0, second=0).togregorian()
            except ValueError:
                flash("فرمت تاریخ نادرست است. از فرمت 1404/06/31 برای تاریخ ثبت استفاده کنید.", "danger")
                return redirect(url_for("customer.add_customer"))
            
            # ایجاد مشتری جدید
            customer = Customer(
                agency_id=request.form.get("agency_id", "").strip(),
                subscription_code=subscription_code,
                marketer_name=request.form.get("marketer_name", "").strip(),
                first_name=request.form.get("first_name", "").strip(),
                last_name=request.form.get("last_name", "").strip(),
                car_plate=request.form.get("car_plate", "").strip(),
                car_type=request.form.get("car_type", "").strip(),
                car_color=request.form.get("car_color", "").strip(),
                car_model=request.form.get("car_model", "").strip(),
                phone_landline=request.form.get("phone_landline", "").strip(),
                mobile_one=mobile_one,
                mobile_two=request.form.get("mobile_two", "").strip(),
                province=request.form.get("province", "").strip(),
                city=request.form.get("city", "").strip(),
                address=request.form.get("address", "").strip(),
                subscription_issue_date=issue_date_obj,
                subscription_expiry_date=expiry_date_obj,
                subscription_amount=request.form.get("subscription_amount", "0"),
                national_code=national_code if national_code else None,
                subscription_status=request.form.get("subscription_status") == "active",
                blacklist=request.form.get("blacklist") == "yes",
                plan_type=request.form.get("plan_type", "").strip(),
                previous_subscription_code=request.form.get("previous_subscription_code", "").strip(),
                created_by=request.form.get("created_by", "").strip(),
                created_at=created_at,
                notes=request.form.get("notes", "").strip()
            )
            
            db.session.add(customer)
            db.session.commit()
            flash("مشتری با موفقیت ثبت شد!", "success")
            return redirect(url_for("customer.add_customer"))
            
        except Exception as e:
            db.session.rollback()
            flash(f"خطا در ثبت مشتری: {str(e)}", "danger")
            print(f"Error in add_customer: {str(e)}")
            return redirect(url_for("customer.add_customer"))
    
    return render_template("add_customer.html")

@bp.route("/delete/<int:id>", methods=["POST"])
@login_required
@role_required(['admin'])  # فقط ادمین
def delete_customer(id):
    try:
        customer = Customer.query.get_or_404(id)
        db.session.delete(customer)
        db.session.commit()
        flash("مشتری با موفقیت حذف شد!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"خطا در حذف مشتری: {str(e)}", "danger")
        print(f"Error in delete_customer: {str(e)}")
    
    return redirect(url_for("customer.manage_users"))

@bp.route("/manage", methods=["GET", "POST"])
@login_required
def manage_users():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = 10
        query = Customer.query.order_by(Customer.id.desc())
        
        # همیشه از request.args بگیر (برای GET و حفظ فیلترها)
        search_criteria = {
            "first_name": request.args.get("first_name", "").strip(),
            "last_name": request.args.get("last_name", "").strip(),
            "mobile_one": request.args.get("mobile_one", "").strip(),
            "mobile_two": request.args.get("mobile_two", "").strip(),
            "phone_landline": request.args.get("phone_landline", "").strip(),
            "city": request.args.get("city", "").strip()
        }
        
        # فقط در POST، فیلترها رو اعمال کن (جستجو)
        if request.method == "POST" and "export_excel" not in request.form:
            # مقادیر از فرم می‌آن
            search_criteria = {
                "first_name": request.form.get("first_name", "").strip(),
                "last_name": request.form.get("last_name", "").strip(),
                "mobile_one": request.form.get("mobile_one", "").strip(),
                "mobile_two": request.form.get("mobile_two", "").strip(),
                "phone_landline": request.form.get("phone_landline", "").strip(),
                "city": request.form.get("city", "").strip()
            }
        
        # اعمال فیلترها (همیشه، چه GET چه POST)
        for key, value in search_criteria.items():
            if value:
                query = query.filter(getattr(Customer, key).ilike(f"%{value}%"))
            
            # اکسپورت اکسل
            if "export_excel" in request.form:
                export_type = request.form.get("export_excel")  # full یا summary
                customers = query.all()
                export_data = []
                
                for c in customers:
                    # محاسبه تاریخ شمسی
                    shamsi_expiry = "نامشخص"
                    shamsi_issue = "نامشخص"
                    if c.subscription_expiry_date:
                        try:
                            shamsi_expiry = jdatetime.datetime.fromgregorian(
                                datetime=c.subscription_expiry_date
                            ).strftime('%Y/%m/%d')
                        except:
                            shamsi_expiry = "خطا در تبدیل"
                    if c.subscription_issue_date:
                        try:
                            shamsi_issue = jdatetime.datetime.fromgregorian(
                                datetime=c.subscription_issue_date
                            ).strftime('%Y/%m/%d')
                        except:
                            shamsi_issue = "خطا در تبدیل"
                    
                    # محاسبه تعداد سرویس‌ها
                    service_count = 0
                    if c.subscription_code:
                        service_count = Service.query.filter_by(
                            SubscriptionCode=c.subscription_code
                        ).count()
                    
                    if export_type == "full":
                        # خروجی کامل با تمام فیلدهای Customer
                        export_data.append([
                            c.agency_id or 'نامشخص',
                            c.subscription_code or '',
                            c.marketer_name or 'نامشخص',
                            c.first_name or '',
                            c.last_name or '',
                            c.car_plate or 'نامشخص',
                            c.car_type or 'نامشخص',
                            c.car_color or 'نامشخص',
                            c.car_model or 'نامشخص',
                            c.phone_landline or 'نامشخص',
                            c.mobile_one or '',
                            c.mobile_two or 'نامشخص',
                            c.province or 'نامشخص',
                            c.city or 'نامشخص',
                            c.address or 'نامشخص',
                            shamsi_issue,
                            shamsi_expiry,
                            c.subscription_amount or 0,
                            c.national_code or 'نامشخص',
                            'فعال' if c.subscription_status else 'غیرفعال',
                            'بله' if c.blacklist else 'خیر',
                            c.plan_type or 'نامشخص',
                            c.previous_subscription_code or 'نامشخص',
                            c.created_by or 'نامشخص',
                            c.notes or 'نامشخص',
                            service_count
                        ])
                    else:  # summary
                        # خروجی خلاصه (ستون‌های فعلی)
                        export_data.append([
                            c.subscription_code or '',
                            c.first_name or '',
                            c.last_name or '',
                            c.car_type or 'نامشخص',
                            c.marketer_name or 'نامشخص',
                            c.phone_landline or 'نامشخص',
                            c.mobile_one or '',
                            c.city or 'نامشخص',
                            c.address or 'نامشخص',
                            shamsi_expiry,
                            "اقساط" if c.plan_type == "اقساط" else "خیر",
                            service_count
                        ])
                
                # تعریف ستون‌ها
                if export_type == "full":
                    columns = [
                        'شناسه نمایندگی', 'کد اشتراک', 'نام بازاریاب', 'نام', 'نام خانوادگی',
                        'پلاک خودرو', 'نوع خودرو', 'رنگ خودرو', 'مدل خودرو', 'تلفن ثابت',
                        'موبایل 1', 'موبایل 2', 'استان', 'شهر', 'آدرس', 'تاریخ صدور اشتراک',
                        'تاریخ انقضا اشتراک', 'مبلغ اشتراک', 'کد ملی', 'وضعیت اشتراک',
                        'لیست سیاه', 'نوع طرح', 'کد اشتراک قبلی', 'ایجاد شده توسط', 'یادداشت',
                        'تعداد سرویس دریافتی'
                    ]
                else:  # summary
                    columns = [
                        'کد اشتراک', 'نام', 'نام خانوادگی', 'نوع خودرو', 'بازاریاب',
                        'تلفن ثابت', 'موبایل 1', 'شهر', 'آدرس', 'تاریخ انقضا اشتراک',
                        'اقساط', 'تعداد سرویس دریافتی'
                    ]
                
                df = pd.DataFrame(export_data, columns=columns)
                
                output = BytesIO()
                df.to_excel(output, index=False)
                output.seek(0)
                
                timestamp = jdatetime.datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"customers_full_{timestamp}.xlsx" if export_type == "full" else f"customers_summary_{timestamp}.xlsx"
                return send_file(
                    output,
                    download_name=filename,
                    as_attachment=True
                )
        
        # صفحه‌بندی و نمایش
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        customers = pagination.items
        
        # اضافه کردن اطلاعات اضافی
        for customer in customers:
            if customer.subscription_expiry_date:
                try:
                    customer.shamsi_expiry = jdatetime.datetime.fromgregorian(
                        datetime=customer.subscription_expiry_date
                    ).strftime('%Y/%m/%d')
                except:
                    customer.shamsi_expiry = "خطا در تبدیل"
            else:
                customer.shamsi_expiry = "نامشخص"
            
            if customer.subscription_code:
                customer.service_count = Service.query.filter_by(
                    SubscriptionCode=customer.subscription_code
                ).count()
            else:
                customer.service_count = 0
        
        return render_template(
            "manage_users.html",
            customers=customers,
            page=page,
            total_pages=pagination.pages,
            search_criteria=search_criteria
        )
    
    except Exception as e:
        flash(f"خطا در بارگذاری صفحه: {str(e)}", "danger")
        print(f"Error in manage_users: {str(e)}")
        return render_template("manage_users.html", customers=[], page=1, total_pages=1)

@bp.route("/edit/<int:id>", methods=["GET", "POST"])
@login_required
@role_required(['admin', 'operator'])
def edit_customer(id):
    try:
        customer = Customer.query.get_or_404(id)
        
        if request.method == "POST":
            # بررسی شماره موبایل
            mobile_one = request.form.get("mobile_one", "").strip()
            if mobile_one and not re.match(r'^09\d{9}$', mobile_one):
                flash("شماره موبایل باید با 09 شروع شده و 11 رقم باشد.", "danger")
                return redirect(url_for("customer.edit_customer", id=id))
            
            # بررسی کد ملی
            national_code = request.form.get("national_code", "").strip()
            if national_code and not re.match(r'^\d{10}$', national_code):
                flash("کد ملی باید 10 رقم باشد.", "danger")
                return redirect(url_for("customer.edit_customer", id=id))
            
            # بروزرسانی فیلدها
            customer.agency_id = request.form.get("agency_id", "").strip()
            customer.subscription_code = request.form.get("subscription_code", "").strip()
            customer.marketer_name = request.form.get("marketer_name", "").strip()
            customer.first_name = request.form.get("first_name", "").strip()
            customer.last_name = request.form.get("last_name", "").strip()
            customer.car_plate = request.form.get("car_plate", "").strip()
            customer.car_type = request.form.get("car_type", "").strip()
            customer.car_color = request.form.get("car_color", "").strip()
            customer.car_model = request.form.get("car_model", "").strip()
            customer.phone_landline = request.form.get("phone_landline", "").strip()
            customer.mobile_one = mobile_one
            customer.mobile_two = request.form.get("mobile_two", "").strip()
            customer.province = request.form.get("province", "").strip()
            customer.city = request.form.get("city", "").strip()
            customer.address = request.form.get("address", "").strip()
            customer.subscription_amount = request.form.get("subscription_amount", "0")
            customer.national_code = national_code if national_code else None
            customer.subscription_status = request.form.get("subscription_status") == "active"
            customer.blacklist = request.form.get("blacklist") == "yes"
            customer.plan_type = request.form.get("plan_type", "").strip()
            customer.previous_subscription_code = request.form.get("previous_subscription_code", "").strip()
            customer.created_by = request.form.get("created_by", "").strip()
            customer.notes = request.form.get("notes", "").strip()
            
            # بروزرسانی تاریخ انقضا
            expiry_date = request.form.get("subscription_expiry_date")
            if expiry_date:
                try:
                    customer.subscription_expiry_date = datetime.strptime(expiry_date, "%Y-%m-%d")
                except ValueError:
                    flash("فرمت تاریخ انقضا نادرست است.", "danger")
                    return redirect(url_for("customer.edit_customer", id=id))
            
            db.session.commit()
            flash("مشتری با موفقیت ویرایش شد!", "success")
            return redirect(url_for("customer.manage_users"))
    
        return render_template("edit_customer.html", customer=customer)
    
    except Exception as e:
        db.session.rollback()
        flash(f"خطا در ویرایش مشتری: {str(e)}", "danger")
        print(f"Error in edit_customer: {str(e)}")
        return redirect(url_for("customer.manage_users"))

@bp.route("/manage_installment", methods=["GET", "POST"])
@login_required
def manage_installment_customers():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = 10
        query = Customer.query.filter_by(plan_type="اقساط").order_by(Customer.id.desc())
        
        search_criteria = {
            "subscription_code": request.args.get("subscription_code", ""),
            "first_name": request.args.get("first_name", ""),
            "last_name": request.args.get("last_name", ""),
            "mobile_one": request.args.get("mobile_one", "")
        }
        
        if request.method == "POST" and "export_excel" not in request.form:
            # جستجو
            search_criteria = {
                "subscription_code": request.form.get("subscription_code", "").strip(),
                "first_name": request.form.get("first_name", "").strip(),
                "last_name": request.form.get("last_name", "").strip(),
                "mobile_one": request.form.get("mobile_one", "").strip()
            }
            
            for key, value in search_criteria.items():
                if value:
                    query = query.filter(getattr(Customer, key).ilike(f"%{value}%"))
        
        elif request.method == "POST" and "export_excel" in request.form:
            # اکسپورت اکسل
            customers = query.all()
            export_data = []
            
            for c in customers:
                shamsi_expiry = "نامشخص"
                if c.subscription_expiry_date:
                    try:
                        shamsi_expiry = jdatetime.datetime.fromgregorian(
                            datetime=c.subscription_expiry_date
                        ).strftime('%Y/%m/%d')
                    except:
                        shamsi_expiry = "خطا در تبدیل"
                
                export_data.append([
                    c.subscription_code or '',
                    c.first_name or '',
                    c.last_name or '',
                    c.mobile_one or '',
                    c.city or 'نامشخص',
                    c.address or 'نامشخص',
                    shamsi_expiry,
                    c.subscription_amount or 0,
                    c.marketer_name or 'نامشخص',
                    c.car_type or 'نامشخص',
                    c.phone_landline or 'نامشخص'
                ])
            
            df = pd.DataFrame(export_data, columns=[
                'کد اشتراک', 'نام', 'نام خانوادگی', 'موبایل 1', 'شهر',
                'آدرس', 'تاریخ انقضا اشتراک', 'مبلغ پرداختی',
                'نام بازاریاب', 'نوع خودرو', 'تلفن ثابت'
            ])
            
            output = BytesIO()
            df.to_excel(output, index=False)
            output.seek(0)
            
            timestamp = jdatetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            return send_file(
                output,
                download_name=f"installment_customers_{timestamp}.xlsx",
                as_attachment=True
            )
        
        # صفحه‌بندی
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        customers = pagination.items
        
        # اضافه کردن تاریخ شمسی
        for customer in customers:
            if customer.subscription_expiry_date:
                try:
                    customer.shamsi_expiry = jdatetime.datetime.fromgregorian(
                        datetime=customer.subscription_expiry_date
                    ).strftime('%Y/%m/%d')
                except:
                    customer.shamsi_expiry = "خطا در تبدیل"
            else:
                customer.shamsi_expiry = "نامشخص"
        
        return render_template(
            "manage_installment_customers.html",
            customers=customers,
            page=page,
            total_pages=pagination.pages,
            search_criteria=search_criteria
        )
    
    except Exception as e:
        flash(f"خطا در بارگذاری صفحه اقساط: {str(e)}", "danger")
        print(f"Error in manage_installment_customers: {str(e)}")
        return render_template("manage_installment_customers.html", customers=[], page=1, total_pages=1)

@bp.route("/import_excel", methods=["GET", "POST"])
@login_required
@role_required(['admin'])
def import_excel():
    if request.method != 'POST':
        return redirect(url_for('customer.manage_users'))
    
    try:
        if 'excel_file' not in request.files:
            flash('فایل اکسل یافت نشد.', 'danger')
            return redirect(url_for('customer.manage_users'))
        
        file = request.files['excel_file']
        
        if file.filename == '':
            flash('فایلی انتخاب نشده است.', 'danger')
            return redirect(url_for('customer.manage_users'))
        
        if not file.filename.endswith(('.xlsx', '.xls')):
            flash('فرمت فایل باید Excel باشد (.xlsx یا .xls)', 'danger')
            return redirect(url_for('customer.manage_users'))
        
        # خواندن فایل اکسل
        df = pd.read_excel(file)
        
        # بررسی ستون‌های مورد نیاز
        required_columns = ['subscription_code', 'first_name', 'last_name', 'mobile_one']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            flash(f'ستون‌های زیر در فایل اکسل موجود نیست: {", ".join(missing_columns)}', 'danger')
            return redirect(url_for('customer.manage_users'))
        
        added_count = 0
        updated_count = 0
        error_count = 0
        
        for index, row in df.iterrows():
            try:
                subscription_code = str(row.get('subscription_code', '')).strip()
                if not subscription_code:
                    error_count += 1
                    continue
                
                # تبدیل تاریخ‌ها
                subscription_issue_date = None
                subscription_expiry_date = None
                
                issue_date_str = str(row.get("subscription_issue_date", "")).strip()
                expiry_date_str = str(row.get("subscription_expiry_date", "")).strip()
                
                if issue_date_str and issue_date_str != 'nan':
                    try:
                        if '-' in issue_date_str:
                            issue_date = jdatetime.datetime.strptime(issue_date_str, "%d-%m-%Y").togregorian()
                            subscription_issue_date = datetime(issue_date.year, issue_date.month, issue_date.day)
                    except:
                        pass
                
                if expiry_date_str and expiry_date_str != 'nan':
                    try:
                        if '-' in expiry_date_str:
                            expiry_date = jdatetime.datetime.strptime(expiry_date_str, "%d-%m-%Y").togregorian()
                            subscription_expiry_date = datetime(expiry_date.year, expiry_date.month, expiry_date.day)
                    except:
                        pass
                
                # آماده‌سازی داده‌ها
                customer_data = {
                    'agency_id': str(row.get('agency_id', '')).strip() if pd.notna(row.get('agency_id')) else '',
                    'subscription_code': subscription_code,
                    'marketer_name': str(row.get('marketer_name', '')).strip() if pd.notna(row.get('marketer_name')) else '',
                    'first_name': str(row.get('first_name', '')).strip(),
                    'last_name': str(row.get('last_name', '')).strip(),
                    'car_plate': str(row.get('car_plate', '')).strip() if pd.notna(row.get('car_plate')) else '',
                    'car_type': str(row.get('car_type', '')).strip() if pd.notna(row.get('car_type')) else '',
                    'car_color': str(row.get('car_color', '')).strip() if pd.notna(row.get('car_color')) else '',
                    'car_model': str(row.get('car_model', '')).strip() if pd.notna(row.get('car_model')) else '',
                    'phone_landline': str(row.get('phone_landline', '')).strip() if pd.notna(row.get('phone_landline')) else '',
                    'mobile_one': str(row.get('mobile_one', '')).strip(),
                    'mobile_two': str(row.get('mobile_two', '')).strip() if pd.notna(row.get('mobile_two')) else '',
                    'province': str(row.get('province', '')).strip() if pd.notna(row.get('province')) else '',
                    'city': str(row.get('city', '')).strip() if pd.notna(row.get('city')) else '',
                    'address': str(row.get('address', '')).strip() if pd.notna(row.get('address')) else '',
                    'subscription_issue_date': subscription_issue_date,
                    'subscription_expiry_date': subscription_expiry_date,
                    'subscription_amount': str(row.get('subscription_amount', '0')) if pd.notna(row.get('subscription_amount')) else '0',
                    'national_code': str(row.get('national_code', '')).strip() if pd.notna(row.get('national_code')) else '',
                    'subscription_status': str(row.get('subscription_status', '')).lower() == 'active',
                    'blacklist': str(row.get('blacklist', '')).lower() == 'yes',
                    'plan_type': str(row.get('plan_type', '')).strip() if pd.notna(row.get('plan_type')) else '',
                    'previous_subscription_code': str(row.get('previous_subscription_code', '')).strip() if pd.notna(row.get('previous_subscription_code')) else '',
                    'created_by': str(row.get('created_by', '')).strip() if pd.notna(row.get('created_by')) else '',
                    'notes': str(row.get('notes', '')).strip() if pd.notna(row.get('notes')) else ''
                }
                
                # بررسی وجود مشتری
                existing_customer = Customer.query.filter_by(subscription_code=subscription_code).first()
                
                if existing_customer:
                    # بروزرسانی مشتری موجود
                    for key, value in customer_data.items():
                        if value or value is False:  # برای boolean ها
                            setattr(existing_customer, key, value)
                    updated_count += 1
                else:
                    # ایجاد مشتری جدید
                    new_customer = Customer(**customer_data)
                    db.session.add(new_customer)
                    added_count += 1
            
            except Exception as e:
                print(f"خطا در پردازش ردیف {index}: {str(e)}")
                error_count += 1
                continue
        
        # ذخیره تغییرات
        db.session.commit()
        
        flash(f'عملیات با موفقیت انجام شد. {added_count} مشتری جدید اضافه و {updated_count} مشتری بروزرسانی شد. {error_count} ردیف دارای خطا بود.', 'success')
    
    except Exception as e:
        db.session.rollback()
        flash(f'خطا در پردازش فایل: {str(e)}', 'danger')
        print(f"خطای کلی در import_excel: {str(e)}")
    
    return redirect(url_for('customer.manage_users'))
