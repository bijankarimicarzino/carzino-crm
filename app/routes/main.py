from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required
from app.models.customer import Customer
from app.models.service import Service
from datetime import datetime, timedelta
from sqlalchemy.sql import extract, func
import logging
from app import role_required
from jdatetime import datetime as jdatetime  # برای تاریخ شمسی

bp = Blueprint("main", __name__)

# تنظیم لاگ برای دیباگ
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

@bp.route("/")
@login_required
@role_required(['admin'])  # فقط ادمین دسترسی داشته باشه
def index():
    # تعداد کل مشتری‌ها
    total_customers = Customer.query.count()
    # تعداد کل سرویس‌ها
    total_services = Service.query.count()
    # تعداد کل مشتریان منقضی‌شده
    expired_customers = Customer.query.filter(Customer.subscription_expiry_date < datetime.now()).count()
    # تعداد کل مشتریان اقساط
    installment_customers = Customer.query.filter_by(plan_type="اقساط").count()

    # داده‌ها برای کارت‌ها
    # 1. بیشترین کاربران بر اساس شهر
    city_customers = Customer.query.with_entities(
        Customer.city.label('city'),
        func.count().label('count')
    ).group_by(Customer.city).order_by(func.count().desc()).limit(10).all()
    city_data = [{"city": row.city or "نامشخص", "count": row.count} for row in city_customers]
    logger.debug(f"city_data: {city_data}")

    # 2. هزینه امداد ماهانه (6 ماه اخیر)
    six_months_ago = datetime.now() - timedelta(days=180)
    monthly_costs = Service.query.with_entities(
        func.extract('month', Service.RequestDateTime).label('month'),
        func.extract('year', Service.RequestDateTime).label('year'),
        func.sum(Service.CompanyPayment + Service.UserPayment).label('total_cost')
    ).filter(Service.RequestDateTime >= six_months_ago).group_by(
        func.extract('month', Service.RequestDateTime),
        func.extract('year', Service.RequestDateTime)
    ).order_by(func.extract('year', Service.RequestDateTime), func.extract('month', Service.RequestDateTime)).all()
    cost_data = [
        {
            "month": int(row.month),
            "year": int(row.year),
            "total_cost": row.total_cost or 0,
            "jalali_date": jdatetime.fromgregorian(year=int(row.year), month=int(row.month), day=1).strftime('%m').replace(
                '01', 'فروردین').replace('02', 'اردیبهشت').replace('03', 'خرداد').replace('04', 'تیر').replace('05', 'مرداد').replace(
                '06', 'شهریور').replace('07', 'مهر').replace('08', 'آبان').replace('09', 'آذر').replace('10', 'دی').replace(
                '11', 'بهمن').replace('12', 'اسفند') + " " + str(jdatetime.fromgregorian(year=int(row.year), month=int(row.month), day=1).year)
        }
        for row in monthly_costs
    ]
    logger.debug(f"cost_data: {cost_data}")

    # 3. بیشترین خرابی خودرو
    car_types = Service.query.with_entities(
        Service.CarType.label('car_type'),
        func.count().label('count')
    ).group_by(Service.CarType).order_by(func.count().desc()).limit(10).all()
    car_type_data = [{"car_type": row.car_type or "نامشخص", "count": row.count} for row in car_types]
    logger.debug(f"car_type_data: {car_type_data}")

    # 4. نوع خرابی
    service_types = Service.query.with_entities(
        Service.ServiceType.label('service_type'),
        func.count().label('count')
    ).group_by(Service.ServiceType).order_by(func.count().desc()).limit(10).all()
    service_type_data = [{"service_type": row.service_type or "نامشخص", "count": row.count} for row in service_types]
    logger.debug(f"service_type_data: {service_type_data}")

    # 5. رضایت‌سنجی
    satisfactions = Service.query.with_entities(
        Service.Satisfaction.label('satisfaction'),
        func.count().label('count')
    ).group_by(Service.Satisfaction).order_by(func.count().desc()).all()
    satisfaction_data = [{"satisfaction": row.satisfaction or "نامشخص", "count": row.count} for row in satisfactions]
    logger.debug(f"satisfaction_data: {satisfaction_data}")

    # 6. تعداد سرویس ثبت‌شده (6 ماه اخیر)
    monthly_services = Service.query.with_entities(
        func.extract('month', Service.RequestDateTime).label('month'),
        func.extract('year', Service.RequestDateTime).label('year'),
        func.count().label('count')
    ).filter(Service.RequestDateTime >= six_months_ago).group_by(
        func.extract('month', Service.RequestDateTime),
        func.extract('year', Service.RequestDateTime)
    ).order_by(func.extract('year', Service.RequestDateTime), func.extract('month', Service.RequestDateTime)).all()
    service_count_data = [
        {
            "month": int(row.month),
            "year": int(row.year),
            "count": row.count,
            "jalali_date": jdatetime.fromgregorian(year=int(row.year), month=int(row.month), day=1).strftime('%m').replace(
                '01', 'فروردین').replace('02', 'اردیبهشت').replace('03', 'خرداد').replace('04', 'تیر').replace('05', 'مرداد').replace(
                '06', 'شهریور').replace('07', 'مهر').replace('08', 'آبان').replace('09', 'آذر').replace('10', 'دی').replace(
                '11', 'بهمن').replace('12', 'اسفند') + " " + str(jdatetime.fromgregorian(year=int(row.year), month=int(row.month), day=1).year)
        }
        for row in monthly_services
    ]
    logger.debug(f"service_count_data: {service_count_data}")

    # 7. درآمد ماهانه (6 ماه اخیر) از subscription_amount
    monthly_income_data = []
    for i in range(6):
        month_ago = datetime.now() - timedelta(days=30 * i)
        income = Customer.query.with_entities(func.sum(Customer.subscription_amount).label('total')).filter(
            extract('month', Customer.created_at) == month_ago.month,
            extract('year', Customer.created_at) == month_ago.year
        ).first()
        jalali_date = jdatetime.fromgregorian(year=month_ago.year, month=month_ago.month, day=1).strftime('%m').replace(
            '01', 'فروردین').replace('02', 'اردیبهشت').replace('03', 'خرداد').replace('04', 'تیر').replace('05', 'مرداد').replace(
            '06', 'شهریور').replace('07', 'مهر').replace('08', 'آبان').replace('09', 'آذر').replace('10', 'دی').replace(
            '11', 'بهمن').replace('12', 'اسفند') + " " + str(jdatetime.fromgregorian(year=month_ago.year, month=month_ago.month, day=1).year)
        monthly_income_data.append({
            "month": month_ago.month,
            "year": month_ago.year,
            "total": income.total or 0,
            "jalali_date": jalali_date
        })

    # 8. نسبت درآمد به هزینه (6 ماه اخیر)
    income_to_cost_ratio_data = []
    for i in range(6):
        month_ago = datetime.now() - timedelta(days=30 * i)
        income = Customer.query.with_entities(func.sum(Customer.subscription_amount).label('total')).filter(
            extract('month', Customer.created_at) == month_ago.month,
            extract('year', Customer.created_at) == month_ago.year
        ).first()
        cost = Service.query.with_entities(func.sum(Service.CompanyPayment + Service.UserPayment).label('total_cost')).filter(
            extract('month', Service.RequestDateTime) == month_ago.month,
            extract('year', Service.RequestDateTime) == month_ago.year
        ).first()
        ratio = (income.total or 0) / (cost.total_cost or 1) * 100 if cost.total_cost else 0  # جلوگیری از تقسیم بر صفر
        jalali_date = jdatetime.fromgregorian(year=month_ago.year, month=month_ago.month, day=1).strftime('%m').replace(
            '01', 'فروردین').replace('02', 'اردیبهشت').replace('03', 'خرداد').replace('04', 'تیر').replace('05', 'مرداد').replace(
            '06', 'شهریور').replace('07', 'مهر').replace('08', 'آبان').replace('09', 'آذر').replace('10', 'دی').replace(
            '11', 'بهمن').replace('12', 'اسفند') + " " + str(jdatetime.fromgregorian(year=month_ago.year, month=month_ago.month, day=1).year)
        income_to_cost_ratio_data.append({
            "month": month_ago.month,
            "year": month_ago.year,
            "ratio": round(ratio, 2) if ratio else 0,
            "jalali_date": jalali_date
        })

    return render_template("dashboard.html",
                         total_customers=total_customers,
                         total_services=total_services,
                         expired_customers=expired_customers,
                         installment_customers=installment_customers,
                         city_data=city_data,
                         cost_data=cost_data,
                         car_type_data=car_type_data,
                         service_type_data=service_type_data,
                         satisfaction_data=satisfaction_data,
                         service_count_data=service_count_data,
                         monthly_income_data=monthly_income_data,
                         income_to_cost_ratio_data=income_to_cost_ratio_data)