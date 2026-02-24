from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required
from app.models.customer import Customer
from app.models.service import Service
from datetime import datetime, timedelta
from sqlalchemy.sql import extract, func
import logging
from app import role_required
from jdatetime import datetime as jdatetime, timedelta as jtimedelta
from markupsafe import escape

bp = Blueprint("main", __name__)

# تنظیم لاگ برای دیباگ
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# تابع برای گرفتن بازه دقیق ماه شمسی با خروجی gregorian
def get_jalali_month_range(jalali_date):
    """
    محاسبه بازه زمانی ماه شمسی به میلادی.
    خروجی: gregorian_start (شروع ماه 00:00), gregorian_next_start (شروع ماه بعد 00:00) برای فیلتر < next
    """
    start_date = jalali_date.replace(day=1)
    next_month = start_date.replace(month=start_date.month % 12 + 1, day=1) if start_date.month < 12 else start_date.replace(year=start_date.year + 1, month=1, day=1)
    gregorian_start = start_date.togregorian().replace(hour=0, minute=0, second=0, microsecond=0)
    gregorian_next_start = next_month.togregorian().replace(hour=0, minute=0, second=0, microsecond=0)
    return gregorian_start, gregorian_next_start

# تابع برای تبدیل ماه میلادی به شمسی
def get_jalali_month_name(month, year):
    """
    برگرداندن نام ماه شمسی بر اساس شماره ماه.
    """
    month_names = {
        '01': 'فروردین', '02': 'اردیبهشت', '03': 'خرداد', '04': 'تیر',
        '05': 'مرداد', '06': 'شهریور', '07': 'مهر', '08': 'آبان',
        '09': 'آذر', '10': 'دی', '11': 'بهمن', '12': 'اسفند'
    }
    return f"{month_names.get(f'{month:02d}', 'نامشخص')} {year}"

@bp.route("/")
@login_required
@role_required(['admin'])
def index():
    logger.debug("Running updated version of main.py - 2025-10-02")
    
    # تعداد کل مشتری‌ها
    try:
        total_customers = Customer.query.count()
    except Exception as e:
        logger.error(f"Error fetching total customers: {e}")
        total_customers = 0

    # تعداد کل سرویس‌ها
    try:
        total_services = Service.query.count()
    except Exception as e:
        logger.error(f"Error fetching total services: {e}")
        total_services = 0

    # تعداد کل مشتریان منقضی‌شده
    try:
        expired_customers = Customer.query.filter(Customer.subscription_expiry_date < datetime.now()).count()
    except Exception as e:
        logger.error(f"Error fetching expired customers: {e}")
        expired_customers = 0

    # تعداد کل مشتریان اقساط
    try:
        installment_customers = Customer.query.filter_by(plan_type="اقساط").count()
    except Exception as e:
        logger.error(f"Error fetching installment customers: {e}")
        installment_customers = 0

    # داده‌ها برای کارت‌ها
    # 1. بیشترین کاربران بر اساس شهر
    try:
        city_customers = Customer.query.with_entities(
            Customer.city.label('city'),
            func.count().label('count')
        ).group_by(Customer.city).order_by(func.count().desc()).limit(10).all()
        city_data = [{"city": escape(row.city or "نامشخص"), "count": row.count} for row in city_customers]
        logger.debug(f"city_data: {city_data}")
    except Exception as e:
        logger.error(f"Error fetching city data: {e}")
        city_data = []

    # ماه جاری شمسی
    current_jalali_date = jdatetime.fromgregorian(datetime=datetime.now())

    # 2. هزینه امداد ماهانه (6 ماه اخیر) - بدون تغییر
    cost_data = []
    for i in range(6):
        jalali_month = current_jalali_date.replace(
            month=(current_jalali_date.month - i - 1) % 12 + 1,
            year=current_jalali_date.year - (1 if current_jalali_date.month - i <= 0 else 0)
        )
        gregorian_start, gregorian_next_start = get_jalali_month_range(jalali_month)
        try:
            cost = Service.query.with_entities(
                func.sum(Service.CompanyPayment + Service.UserPayment).label('total_cost')
            ).filter(
                Service.RequestDateTime >= gregorian_start,
                Service.RequestDateTime < gregorian_next_start
            ).first()
            cost_data.append({
                "month": jalali_month.month,
                "year": jalali_month.year,
                "total_cost": round(cost.total_cost or 0),
                "jalali_date": get_jalali_month_name(jalali_month.month, jalali_month.year)
            })
        except Exception as e:
            logger.error(f"Error fetching cost data for {jalali_month}: {e}")
            cost_data.append({
                "month": jalali_month.month,
                "year": jalali_month.year,
                "total_cost": 0,
                "jalali_date": get_jalali_month_name(jalali_month.month, jalali_month.year)
            })
    logger.debug(f"cost_data: {cost_data}")

    # 3. بیشترین خرابی خودرو - بدون تغییر
    try:
        car_types = Service.query.with_entities(
            Service.CarType.label('car_type'),
            func.count().label('count')
        ).group_by(Service.CarType).order_by(func.count().desc()).limit(10).all()
        car_type_data = [{"car_type": escape(row.car_type or "نامشخص"), "count": row.count} for row in car_types]
        logger.debug(f"car_type_data: {car_type_data}")
    except Exception as e:
        logger.error(f"Error fetching car type data: {e}")
        car_type_data = []

    # 4. نوع خرابی - بدون تغییر
    try:
        service_types = Service.query.with_entities(
            Service.ServiceType.label('service_type'),
            func.count().label('count')
        ).group_by(Service.ServiceType).order_by(func.count().desc()).limit(10).all()
        service_type_data = [{"service_type": escape(row.service_type or "نامشخص"), "count": row.count} for row in service_types]
        logger.debug(f"service_type_data: {service_type_data}")
    except Exception as e:
        logger.error(f"Error fetching service type data: {e}")
        service_type_data = []

    # 5. رضایت‌سنجی - بدون تغییر
    try:
        total_services = Service.query.count()
        satisfactions = Service.query.with_entities(
            Service.Satisfaction.label('satisfaction'),
            func.count().label('count')
        ).group_by(Service.Satisfaction).order_by(func.count().desc()).all()
        satisfaction_data = [
            {
                "satisfaction": escape(row.satisfaction or "نامشخص"),
                "percentage": round((row.count / total_services * 100) if total_services > 0 else 0, 2)
            } for row in satisfactions
        ]
        logger.debug(f"satisfaction_data: {satisfaction_data}")
    except Exception as e:
        logger.error(f"Error fetching satisfaction data: {e}")
        satisfaction_data = []

    # 6. تعداد سرویس ثبت‌شده (6 ماه اخیر) - بدون تغییر
    service_count_data = []
    for i in range(6):
        jalali_month = current_jalali_date.replace(
            month=(current_jalali_date.month - i - 1) % 12 + 1,
            year=current_jalali_date.year - (1 if current_jalali_date.month - i <= 0 else 0)
        )
        gregorian_start, gregorian_next_start = get_jalali_month_range(jalali_month)
        try:
            count = Service.query.filter(
                Service.RequestDateTime >= gregorian_start,
                Service.RequestDateTime < gregorian_next_start
            ).count()
            service_count_data.append({
                "month": jalali_month.month,
                "year": jalali_month.year,
                "count": count,
                "jalali_date": get_jalali_month_name(jalali_month.month, jalali_month.year)
            })
        except Exception as e:
            logger.error(f"Error fetching service count for {jalali_month}: {e}")
            service_count_data.append({
                "month": jalali_month.month,
                "year": jalali_month.year,
                "count": 0,
                "jalali_date": get_jalali_month_name(jalali_month.month, jalali_month.year)
            })
    logger.debug(f"service_count_data: {service_count_data}")

    # 7. درآمد ماهانه (6 ماه اخیر) - تغییر به subscription_issue_date
    monthly_income_data = []
    seen_months = set()
    for i in range(6):
        jalali_month = current_jalali_date.replace(
            month=(current_jalali_date.month - i - 1) % 12 + 1,
            year=current_jalali_date.year - (1 if current_jalali_date.month - i <= 0 else 0)
        )
        month_year_key = (jalali_month.month, jalali_month.year)
        if month_year_key in seen_months:
            continue
        seen_months.add(month_year_key)
        gregorian_start, gregorian_next_start = get_jalali_month_range(jalali_month)
        try:
            customers = Customer.query.filter(
                Customer.subscription_issue_date >= gregorian_start,
                Customer.subscription_issue_date < gregorian_next_start
            ).all()
            total_income = sum(customer.subscription_amount or 0 for customer in customers)
            monthly_income_data.append({
                "month": jalali_month.month,
                "year": jalali_month.year,
                "total": round(total_income),
                "jalali_date": get_jalali_month_name(jalali_month.month, jalali_month.year)
            })
        except Exception as e:
            logger.error(f"Error fetching monthly income for {jalali_month}: {e}")
            monthly_income_data.append({
                "month": jalali_month.month,
                "year": jalali_month.year,
                "total": 0,
                "jalali_date": get_jalali_month_name(jalali_month.month, jalali_month.year)
            })
    logger.debug(f"monthly_income_data: {monthly_income_data}")

    # 8. تعداد مشتریان ثبت‌شده در هر ماه (6 ماه اخیر) - تغییر به subscription_issue_date
    monthly_customer_count_data = []
    seen_months = set()
    for i in range(6):
        jalali_month = current_jalali_date.replace(
            month=(current_jalali_date.month - i - 1) % 12 + 1,
            year=current_jalali_date.year - (1 if current_jalali_date.month - i <= 0 else 0)
        )
        month_year_key = (jalali_month.month, jalali_month.year)
        if month_year_key in seen_months:
            continue
        seen_months.add(month_year_key)
        gregorian_start, gregorian_next_start = get_jalali_month_range(jalali_month)
        try:
            count = Customer.query.filter(
                Customer.subscription_issue_date >= gregorian_start,
                Customer.subscription_issue_date < gregorian_next_start
            ).count()
            monthly_customer_count_data.append({
                "month": jalali_month.month,
                "year": jalali_month.year,
                "count": count,
                "jalali_date": get_jalali_month_name(jalali_month.month, jalali_month.year)
            })
        except Exception as e:
            logger.error(f"Error fetching monthly customer count for {jalali_month}: {e}")
            monthly_customer_count_data.append({
                "month": jalali_month.month,
                "year": jalali_month.year,
                "count": 0,
                "jalali_date": get_jalali_month_name(jalali_month.month, jalali_month.year)
            })
    logger.debug(f"monthly_customer_count_data: {monthly_customer_count_data}")

    # 9. تعداد کار ثبت‌شده کارشناس فروش (ماه جاری) - تغییر به subscription_issue_date
    try:
        jalali_date_marketer = get_jalali_month_name(current_jalali_date.month, current_jalali_date.year)
        gregorian_start, gregorian_next_start = get_jalali_month_range(current_jalali_date)
        marketer_data = Customer.query.with_entities(
            Customer.marketer_name.label('marketer_name'),
            func.count().label('count')
        ).filter(
            Customer.subscription_issue_date >= gregorian_start,
            Customer.subscription_issue_date < gregorian_next_start
        ).group_by(Customer.marketer_name).all()
        total_marketer_count = sum(row.count for row in marketer_data)
        marketer_count_data = [
            {
                "marketer_name": escape(row.marketer_name or "نامشخص"),
                "count": row.count,
                "jalali_date": jalali_date_marketer,
                "total_count": total_marketer_count
            } for row in marketer_data
        ]
        logger.debug(f"marketer_count_data: {marketer_count_data}")
    except Exception as e:
        logger.error(f"Error fetching marketer count data: {e}")
        marketer_count_data = []

    # 10. نرخ تمدید اشتراک مشتریان (ماه جاری) - بدون تغییر (بر اساس expiry)
    try:
        jalali_date = get_jalali_month_name(current_jalali_date.month, current_jalali_date.year)
        gregorian_start, gregorian_next_start = get_jalali_month_range(current_jalali_date)
        expired_customers_count = Customer.query.filter(
            Customer.subscription_expiry_date >= gregorian_start,
            Customer.subscription_expiry_date < gregorian_next_start,
            Customer.subscription_expiry_date.isnot(None)
        ).count()
        renewed_customers_count = Customer.query.filter(
            Customer.subscription_expiry_date >= gregorian_start,
            Customer.subscription_expiry_date < gregorian_next_start,
            Customer.subscription_status == True
        ).count()
        remaining_count = expired_customers_count - renewed_customers_count
        total_expiring = expired_customers_count + renewed_customers_count
        renewal_rate = (renewed_customers_count / total_expiring * 100) if total_expiring > 0 else 0
        renewal_data = [{
            "renewal_rate": round(renewal_rate, 2),
            "expired_count": expired_customers_count,
            "renewed_count": renewed_customers_count,
            "remaining_count": remaining_count,
            "jalali_date": jalali_date
        }]
        logger.debug(f"renewal_data: {renewal_data}")
    except Exception as e:
        logger.error(f"Error fetching renewal data: {e}")
        renewal_data = []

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
                           monthly_customer_count_data=monthly_customer_count_data,
                           marketer_count_data=marketer_count_data,
                           renewal_data=renewal_data)