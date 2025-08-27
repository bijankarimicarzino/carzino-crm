# routes/pagination.py
from flask import Blueprint, render_template, request
from flask_login import login_required
from flask import current_app as app  # استفاده از current_app به جای وارد کردن مستقیم db
import jdatetime

bp = Blueprint("pagination", __name__, url_prefix="/pagination")

@bp.route("/manage_paginated", methods=["GET", "POST"])
@login_required
def manage_paginated():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    Customer = app.model_customer  # فرض می‌کنیم مدل Customer رو تو __init__.py ثبت کردیم
    query = Customer.query
    customers = query.paginate(page=page, per_page=per_page, error_out=False).items
    
    for customer in customers:
        if customer.subscription_expiry_date:
            customer.shamsi_expiry = jdatetime.datetime.fromgregorian(datetime=customer.subscription_expiry_date).strftime('%Y/%m/%d')
        else:
            customer.shamsi_expiry = "نامشخص"
        customer.service_count = app.db.session.query(app.db.func.count()).filter_by(SubscriptionCode=customer.subscription_code).scalar()
    
    total_pages = query.paginate(page=page, per_page=per_page, error_out=False).pages
    return render_template("manage_users.html", customers=customers, page=page, total_pages=total_pages)