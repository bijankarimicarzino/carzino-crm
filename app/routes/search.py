from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from app.models.customer import Customer
from app.models.service import Service
from app import db
import jdatetime
from app import role_required

bp = Blueprint("search", __name__, url_prefix="/search")

@bp.route("/customer", methods=["GET", "POST"])
@login_required
@role_required(['admin', 'operator'])  # ادمین و اپراتور دسترسی دارن
def search_customer():
    customers = []
    warning = None
    if request.method == "POST":
        search_criteria = {
            "subscription_code": request.form.get("subscription_code"),
            "first_name": request.form.get("first_name"),
            "last_name": request.form.get("last_name"),
            "phone_landline": request.form.get("phone_landline"),
            "mobile_one": request.form.get("mobile_one"),
            "mobile_two": request.form.get("mobile_two")
        }
        query = Customer.query
        for key, value in search_criteria.items():
            if value:
                query = query.filter(getattr(Customer, key).ilike(f"%{value}%"))
        customers = query.all()
        if customers:
            for customer in customers:
                if customer.blacklist or customer.plan_type == "اقساط":
                    warning = "این مشتری در لیست سیاه یا طرح اقساطی است."
                # تبدیل تاریخ انقضا به شمسی
                if customer.subscription_expiry_date:
                    customer.shamsi_expiry = jdatetime.datetime.fromgregorian(datetime=customer.subscription_expiry_date).strftime('%Y/%m/%d')
                else:
                    customer.shamsi_expiry = "نامشخص"
                # گرفتن خدمات مرتبط
                customer.services = Service.query.filter_by(SubscriptionCode=customer.subscription_code).all()
                for service in customer.services:
                    if service.RequestDateTime:
                        service.shamsi_request = jdatetime.datetime.fromgregorian(datetime=service.RequestDateTime).strftime('%Y/%m/%d %H:%M')
                    else:
                        service.shamsi_request = "نامشخص"
                    if service.EndDateTime:
                        service.shamsi_end = jdatetime.datetime.fromgregorian(datetime=service.EndDateTime).strftime('%Y/%m/%d %H:%M')
                    else:
                        service.shamsi_end = "نامشخص"
    return render_template("search_customer.html", customers=customers, warning=warning)