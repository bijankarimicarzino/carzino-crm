@bp.route("/")
@login_required
def index():
    # --- آمار کلی ---
    total_customers = Customer.query.count()
    total_services = Service.query.count()
    expired_customers = Customer.query.filter(Customer.subscription_expiry_date < datetime.now()).count()
    installment_customers = Customer.query.filter(Customer.plan_type == 'اقساط').count()

    # --- بیشترین کاربران بر اساس شهر (از جدول Customer) ---
    city_data = db.session.query(
        Customer.city,
        func.count(Customer.id).label('count')
    ).group_by(Customer.city)\
     .filter(Customer.city.isnot(None))\
     .order_by(func.count(Customer.id).desc())\
     .all()

    # --- بیشترین خرابی خودرو (اصلاح‌شده: از جدول Service.CarType) ---
    car_type_data = db.session.query(
        Service.CarType,
        func.count(Service.id).label('count')
    ).group_by(Service.CarType)\
     .filter(Service.CarType.isnot(None))\
     .order_by(func.count(Service.id).desc())\
     .all()

    # --- نوع خرابی (از جدول Service) ---
    service_type_data = db.session.query(
        Service.ServiceType,
        func.count(Service.id).label('count')
    ).group_by(Service.ServiceType)\
     .filter(Service.ServiceType.isnot(None))\
     .order_by(func.count(Service.id).desc())\
     .all()

    # --- بقیه دیتاها (فعلاً خالی - بعداً پر می‌کنیم) ---
    cost_data = []
    satisfaction_data = []
    service_count_data = []
    monthly_income_data = []
    monthly_customer_count_data = []
    marketer_count_data = []
    renewal_data = []

    return render_template(
        "dashboard/dashboard.html",
        total_customers=total_customers,
        total_services=total_services,
        expired_customers=expired_customers,
        installment_customers=installment_customers,
        city_data=city_data,
        car_type_data=car_type_data,           # حالا همه سرویس‌ها رو نشون می‌ده
        service_type_data=service_type_data,
        cost_data=cost_data,
        satisfaction_data=satisfaction_data,
        service_count_data=service_count_data,
        monthly_income_data=monthly_income_data,
        monthly_customer_count_data=monthly_customer_count_data,
        marketer_count_data=marketer_count_data,
        renewal_data=renewal_data
    )