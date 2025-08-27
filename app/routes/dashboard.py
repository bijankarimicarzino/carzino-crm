from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from app.models.customer import Customer
from app.models.service import Service
from app import db

bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")

@bp.route("/")
@login_required
def index():
    customers = Customer.query.all()
    return render_template("dashboard.html", customers=customers)

@bp.route("/add_customer", methods=["GET", "POST"])
@login_required
def add_customer():
    if request.method == "POST":
        mobile_one = request.form.get("mobile_one")
        issue_date = request.form.get("subscription_issue_date")
        expiry_date = request.form.get("subscription_expiry_date")
        if not mobile_one or not issue_date or not expiry_date:
            flash("شماره موبایل، تاریخ صدور و تاریخ انقضا اجباری هستند.", "danger")
            return redirect(url_for("dashboard.add_customer"))
        import re
        if not re.match(r'09\d{9}$', mobile_one):
            flash("شماره موبایل باید با 09 شروع شده و 11 رقم باشد.", "danger")
            return redirect(url_for("dashboard.add_customer"))
        national_code = request.form.get("national_code")
        if national_code and not re.match(r'^\d{10}$', national_code):
            flash("کد ملی باید 10 رقم باشد.", "danger")
            return redirect(url_for("dashboard.add_customer"))
        customer = Customer(
            agency_id=request.form.get("agency_id"),
            subscription_code=request.form.get("subscription_code"),
            marketer_name=request.form.get("marketer_name"),
            first_name=request.form.get("first_name"),
            last_name=request.form.get("last_name"),
            car_plate=request.form.get("car_plate"),
            car_type=request.form.get("car_type"),
            car_color=request.form.get("car_color"),
            car_model=request.form.get("car_model"),
            phone_landline=request.form.get("phone_landline"),
            mobile_one=mobile_one,
            mobile_two=request.form.get("mobile_two"),
            province=request.form.get("province"),
            city=request.form.get("city"),
            address=request.form.get("address"),
            subscription_issue_date=request.form.get("subscription_issue_date"),
            subscription_expiry_date=request.form.get("subscription_expiry_date"),
            subscription_amount=request.form.get("subscription_amount"),
            national_code=national_code,
            subscription_status=request.form.get("subscription_status") == "active",
            blacklist=request.form.get("blacklist") == "yes",
            plan_type=request.form.get("plan_type"),
            previous_subscription_code=request.form.get("previous_subscription_code"),
            created_by=request.form.get("created_by"),
            notes=request.form.get("notes")
        )
        db.session.add(customer)
        db.session.commit()
        flash("مشتری با موفقیت ثبت شد!", "success")
        return redirect(url_for("dashboard.add_customer"))
    return render_template("add_customer.html")

@bp.route("/add_service", methods=["GET", "POST"])
@login_required
def add_service():
    if request.method == "POST":
        subscription_code = request.form.get("subscription_code")
        first_name = request.form.get("first_name")
        last_name = request.form.get("last_name")
        car_type = request.form.get("car_type")
        mobile1 = request.form.get("mobile1")
        if not all([subscription_code, first_name, last_name, car_type, mobile1]):
            flash("کد اشتراک، نام، نام خانوادگی، نوع خودرو و موبایل اجباری هستند.", "danger")
            return redirect(url_for("dashboard.add_service"))
        import re
        if not re.match(r'09\d{9}$', mobile1):
            flash("شماره موبایل باید با 09 شروع شده و 11 رقم باشد.", "danger")
            return redirect(url_for("dashboard.add_service"))
        from datetime import datetime
        request_datetime = request.form.get("request_datetime")
        end_datetime = request.form.get("end_datetime")
        try:
            if request_datetime:
                request_datetime = datetime.strptime(request_datetime, "%Y-%m-%dT%H:%M")
            if end_datetime:
                end_datetime = datetime.strptime(end_datetime, "%Y-%m-%dT%H:%M")
        except ValueError:
            flash("فرمت زمان درخواست یا پایان باید درست باشد (YYYY-MM-DDTHH:MM).", "danger")
            return redirect(url_for("dashboard.add_service"))
        service = Service(
            SubscriptionCode=subscription_code,
            FirstName=first_name,
            LastName=last_name,
            CarType=car_type,
            Mobile1=mobile1,
            ServiceType=request.form.get("service_type"),
            RescueLocation=request.form.get("rescue_location"),
            RequestDateTime=request_datetime,
            EndDateTime=end_datetime,
            Satisfaction=request.form.get("satisfaction"),
            RescuerName=request.form.get("rescuer_name"),
            CompanyPayment=request.form.get("company_payment"),
            Description=request.form.get("description"),
            OperatorName=request.form.get("operator_name"),
            UserPayment=request.form.get("user_payment")
        )
        try:
            db.session.add(service)
            db.session.commit()
            # ارسال پیامک اگر زمان درخواست پر شده باشه
            if request_datetime:
                import requests
                api_key = "OWY0NWQyOGUtY2FkMy00ZWNhLThjNzItMDViNGRkN2NkNzBjZjE5Yzg5ZDhmNjczZDFjNDQ4MTFjYmNjYjE2Njg3MTQ="
                url = "http://edge.ippanel.com/v1/api/send"
                headers = {"Authorization": api_key, "Content-Type": "application/json"}
                data = {
                    "sending_type": "pattern",
                    "from_number": "+9890002904",
                    "code": "e914v1yaydxaq3p",
                    "recipients": [mobile1],
                    "params": {
                        "name": f"{first_name} {last_name}",
                        "service_type": service.ServiceType or "خدمات نامشخص",
                        "tracking_code": service.TrackingCode
                    }
                }
                response = requests.post(url, json=data, headers=headers)
                if response.status_code == 200:
                    print(f"پیامک با موفقیت ارسال شد. Status: {response.status_code}, Response: {response.text}")
                else:
                    print(f"خطا در ارسال پیامک. Status: {response.status_code}, Response: {response.text}")
            flash("سرویس با موفقیت ثبت شد!", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"خطا در ثبت سرویس: {str(e)}", "danger")
        return redirect(url_for("dashboard.add_service"))
    return render_template("add_service.html")