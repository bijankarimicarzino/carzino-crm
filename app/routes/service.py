from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required
from app.models.service import Service
from app import db
from datetime import datetime
import requests
import jdatetime
import pandas as pd
from io import BytesIO
from flask import send_file
from app import role_required
import uuid
import re

bp = Blueprint("service", __name__, url_prefix="/service")

@bp.route("/create", methods=["GET", "POST"])
@login_required
def add_service():
    subscription_code = request.args.get("subscription_code")
    first_name = request.args.get("first_name")
    last_name = request.args.get("last_name")
    car_type = request.args.get("car_type")
    mobile1 = request.args.get("mobile1")
    
    from app.models.rescuer import Rescuer
    rescuers = Rescuer.query.all()
    
    if request.method == "POST":
        try:
            # دریافت و بررسی فیلدهای اجباری
            subscription_code = request.form.get("subscription_code", "").strip()
            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            car_type = request.form.get("car_type", "").strip()
            mobile1 = request.form.get("mobile1", "").strip()
            rescuer_code = request.form.get("rescuer_code", "").strip()
            rescuer_name = request.form.get("rescuer_name", "").strip()
            
            if not all([subscription_code, first_name, last_name, car_type, mobile1, rescuer_code]):
                flash("کد اشتراک، نام، نام خانوادگی، نوع خودرو، موبایل و کد امدادگر اجباری هستند.", "danger")
                return redirect(url_for("service.add_service"))
            
            # بررسی فرمت شماره موبایل
            if not re.match(r'^09\d{9}$', mobile1):
                flash("شماره موبایل باید با 09 شروع شده و 11 رقم باشد.", "danger")
                return redirect(url_for("service.add_service"))
            
            # پردازش تاریخ‌ها
            request_datetime_str = request.form.get("request_datetime", "").strip()
            end_datetime_str = request.form.get("end_datetime", "").strip()
            
            request_datetime = None
            end_datetime = None
            
            try:
                if request_datetime_str:
                    request_datetime = datetime.strptime(request_datetime_str, "%Y-%m-%dT%H:%M")
                if end_datetime_str:
                    end_datetime = datetime.strptime(end_datetime_str, "%Y-%m-%dT%H:%M")
            except ValueError:
                flash("فرمت زمان درخواست یا پایان باید درست باشد (YYYY-MM-DDTHH:MM).", "danger")
                return redirect(url_for("service.add_service"))
            
            # تبدیل مقادیر رشته‌ای به float یا None برای CompanyPayment و UserPayment
            company_payment = request.form.get("company_payment", "").strip()
            user_payment = request.form.get("user_payment", "").strip()
            company_payment = float(company_payment) if company_payment else None
            user_payment = float(user_payment) if user_payment else None
            
            # ایجاد کد رهگیری یکتا با طول حداکثر 20 کاراکتر
            tracking_code = f"TRK-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:4]}"  # مثلاً TRK-20250827-1a2b
            
            # ایجاد سرویس جدید
            service = Service(
                TrackingCode=tracking_code,
                SubscriptionCode=subscription_code,
                FirstName=first_name,
                LastName=last_name,
                CarType=car_type,
                Mobile1=mobile1,
                ServiceType=request.form.get("service_type", "").strip() or None,
                RescueLocation=request.form.get("rescue_location", "").strip() or None,
                RequestDateTime=request_datetime,
                EndDateTime=end_datetime,
                Satisfaction=None,  # رضایت‌سنجی توسط مشتری ثبت می‌شود
                RescuerName=rescuer_name or None,
                CompanyPayment=company_payment,
                Description=request.form.get("description", "").strip() or None,
                OperatorName=request.form.get("operator_name", "").strip() or None,
                UserPayment=user_payment,
                rescuer_code=rescuer_code or None,
                CreatedAt=datetime.now(),
                UpdatedAt=datetime.now()
            )
            
            db.session.add(service)
            db.session.commit()
            
            # ارسال پیامک به امدادگر
            if rescuer_code:
                rescuer = Rescuer.query.filter_by(rescuer_code=rescuer_code).first()
                if rescuer and rescuer.mobile_one:
                    try:
                        api_key = "OWY0NWQyOGUtY2FkMy00ZWNhLThjNzItMDViNGRkN2NkNzBjZjE5Yzg5ZDhmNjczZDFjNDQ4MTFjYmNjYjE2Njg3MTQ="
                        url = "http://edge.ippanel.com/v1/api/send"
                        headers = {"Authorization": api_key, "Content-Type": "application/json"}
                        service_type = request.form.get("service_type", "").strip() or "خدمات نامشخص"
                        
                        data_rescuer = {
                            "sending_type": "pattern",
                            "from_number": "+9890002904",
                            "code": "7vp2q1ex3z4k08l",
                            "recipients": [rescuer.mobile_one],
                            "params": {
                                "customer_name": f"{first_name} {last_name}",
                                "customer_mobile": mobile1,
                                "service_type": service_type
                            }
                        }
                        
                        response_rescuer = requests.post(url, json=data_rescuer, headers=headers, timeout=10)
                        if response_rescuer.status_code == 200:
                            flash(f"پیامک با موفقیت برای امدادگر ارسال شد.", "success")
                            print(f"پیامک امدادگر - Status: {response_rescuer.status_code}, Response: {response_rescuer.text}")
                        else:
                            flash(f"خطا در ارسال پیامک به امدادگر: {response_rescuer.text}", "warning")
                            print(f"خطا در پیامک امدادگر - Status: {response_rescuer.status_code}, Response: {response_rescuer.text}")
                    except requests.RequestException as e:
                        flash(f"خطای شبکه در ارسال پیامک به امدادگر: {str(e)}", "danger")
                        print(f"خطای شبکه در پیامک امدادگر: {str(e)}")
            
            # ارسال پیامک به مشتری
            if request_datetime:
                try:
                    api_key = "OWY0NWQyOGUtY2FkMy00ZWNhLThjNzItMDViNGRkN2NkNzBjZjE5Yzg5ZDhmNjczZDFjNDQ4MTFjYmNjYjE2Njg3MTQ="
                    url = "http://edge.ippanel.com/v1/api/send"
                    headers = {"Authorization": api_key, "Content-Type": "application/json"}
                    
                    data_customer = {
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
                    
                    response_customer = requests.post(url, json=data_customer, headers=headers, timeout=10)
                    if response_customer.status_code == 200:
                        flash(f"پیامک با موفقیت برای مشتری ارسال شد.", "success")
                        print(f"پیامک مشتری - Status: {response_customer.status_code}, Response: {response_customer.text}")
                    else:
                        flash(f"خطا در ارسال پیامک به مشتری: {response_customer.text}", "warning")
                        print(f"خطا در پیامک مشتری - Status: {response_customer.status_code}, Response: {response_customer.text}")
                except requests.RequestException as e:
                    flash(f"خطای شبکه در ارسال پیامک به مشتری: {str(e)}", "danger")
                    print(f"خطای شبکه در پیامک مشتری: {str(e)}")
            
            flash("سرویس با موفقیت ثبت شد!", "success")
            return redirect(url_for("service.add_service"))
        
        except Exception as e:
            db.session.rollback()
            flash(f"خطا در ثبت سرویس: {str(e)}", "danger")
            print(f"Error in add_service: {str(e)}")
            return redirect(url_for("service.add_service"))
    
    return render_template(
        "add_service.html", 
        subscription_code=subscription_code, 
        first_name=first_name, 
        last_name=last_name, 
        car_type=car_type, 
        mobile1=mobile1, 
        rescuers=rescuers
    )

@bp.route("/edit/<int:service_id>", methods=["GET", "POST"])
@login_required
def edit_service(service_id):
    try:
        service = Service.query.get_or_404(service_id)
        old_satisfaction = service.Satisfaction
        old_end_datetime = service.EndDateTime
        
        if request.method == "POST":
            # بروزرسانی فیلدها
            service.SubscriptionCode = request.form.get("subscription_code", "").strip()
            service.FirstName = request.form.get("first_name", "").strip()
            service.LastName = request.form.get("last_name", "").strip()
            service.CarType = request.form.get("car_type", "").strip()
            service.Mobile1 = request.form.get("mobile1", "").strip()
            service.ServiceType = request.form.get("service_type", "").strip() or None
            service.RescueLocation = request.form.get("rescue_location", "").strip() or None
            service.RescuerName = request.form.get("rescuer_name", "").strip() or None
            service.CompanyPayment = float(request.form.get("company_payment", "").strip()) if request.form.get("company_payment", "").strip() else None
            service.Description = request.form.get("description", "").strip() or None
            service.OperatorName = request.form.get("operator_name", "").strip() or None
            service.UserPayment = float(request.form.get("user_payment", "").strip()) if request.form.get("user_payment", "").strip() else None
            service.rescuer_code = request.form.get("rescuer_code", "").strip() or None
            
            # پردازش تاریخ‌ها
            request_datetime_str = request.form.get("request_datetime", "").strip()
            end_datetime_str = request.form.get("end_datetime", "").strip()
            
            try:
                if request_datetime_str:
                    service.RequestDateTime = datetime.strptime(request_datetime_str, "%Y-%m-%dT%H:%M")
                else:
                    service.RequestDateTime = None
                
                if end_datetime_str:
                    service.EndDateTime = datetime.strptime(end_datetime_str, "%Y-%m-%dT%H:%M")
                else:
                    service.EndDateTime = None
            except ValueError:
                flash("فرمت زمان درخواست یا پایان باید درست باشد (YYYY-MM-DDTHH:MM).", "danger")
                return redirect(url_for("service.edit_service", service_id=service_id))
            
            db.session.commit()
            
            # ارسال پیامک رضایت‌سنجی فقط وقتی EndDateTime از None به مقدار تغییر کند
            if (not old_end_datetime and service.EndDateTime and not old_satisfaction):
                try:
                    api_key = "OWY0NWQyOGUtY2FkMy00ZWNhLThjNzItMDViNGRkN2NkNzBjZjE5Yzg5ZDhmNjczZDFjNDQ4MTFjYmNjYjE2Njg3MTQ="
                    url = "http://edge.ippanel.com/v1/api/send"
                    headers = {"Authorization": api_key, "Content-Type": "application/json"}
                    satisfaction_url = f"http://carzino-crm.ir/service/satisfaction/{service.TrackingCode}"
                    
                    data = {
                        "sending_type": "pattern",
                        "from_number": "+9890002904",
                        "code": "hbvlyoyd011zf93",
                        "recipients": [service.Mobile1],
                        "params": {
                            "name": f"{service.FirstName} {service.LastName}",
                            "service_type": service.ServiceType or "خدمات نامشخص",
                            "tracking_code": service.TrackingCode,
                            "satisfaction_url": satisfaction_url
                        }
                    }
                    
                    response = requests.post(url, json=data, headers=headers, timeout=10)
                    if response.status_code == 200:
                        flash(f"پیامک رضایت‌سنجی با موفقیت ارسال شد.", "success")
                        print(f"پیامک رضایت‌سنجی - Status: {response.status_code}, Response: {response.text}")
                    else:
                        flash(f"خطا در ارسال پیامک رضایت‌سنجی: {response.text}", "danger")
                        print(f"خطا در پیامک رضایت‌سنجی - Status: {response.status_code}, Response: {response.text}")
                except requests.RequestException as e:
                    flash(f"خطای شبکه در ارسال پیامک رضایت‌سنجی: {str(e)}", "danger")
                    print(f"خطای شبکه در پیامک رضایت‌سنجی: {str(e)}")
            
            flash("سرویس با موفقیت ویرایش شد!", "success")
            return redirect(url_for("service.manage_services"))
        
        return render_template("edit_service.html", service=service)
    
    except Exception as e:
        db.session.rollback()
        flash(f"خطا در ویرایش سرویس: {str(e)}", "danger")
        print(f"Error in edit_service: {str(e)}")
        return redirect(url_for("service.manage_services"))

@bp.route("/satisfaction/<tracking_code>", methods=["GET", "POST"])
def submit_satisfaction(tracking_code):
    try:
        service = Service.query.filter_by(TrackingCode=tracking_code).first()
        if not service:
            flash("سرویس با این کد رهگیری یافت نشد.", "danger")
            return render_template("satisfaction.html", service=None)
        
        if request.method == "POST":
            satisfaction = request.form.get("satisfaction", "").strip()
            if satisfaction not in ["1", "2", "3"]:
                flash("لطفاً یک گزینه معتبر برای رضایت انتخاب کنید.", "danger")
                return render_template("satisfaction.html", service=service)
            
            service.Satisfaction = satisfaction
            service.UpdatedAt = datetime.now()
            db.session.commit()
            
            flash("رضایت شما با موفقیت ثبت شد!", "success")
            return render_template("satisfaction.html", service=service)
        
        return render_template("satisfaction.html", service=service)
    
    except Exception as e:
        db.session.rollback()
        flash(f"خطا در ثبت رضایت: {str(e)}", "danger")
        print(f"Error in submit_satisfaction: {str(e)}")
        return render_template("satisfaction.html", service=service)

@bp.route("/delete/<int:service_id>", methods=["POST"])
@login_required
def delete_service(service_id):
    try:
        service = Service.query.get_or_404(service_id)
        db.session.delete(service)
        db.session.commit()
        flash("سرویس با موفقیت حذف شد!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"خطا در حذف سرویس: {str(e)}", "danger")
        print(f"Error in delete_service: {str(e)}")
    
    return redirect(url_for("service.manage_services"))

@bp.route("/manage", methods=["GET", "POST"])
@login_required
@role_required(['admin', 'operator'])
def manage_services():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = 10
        query = Service.query.order_by(Service.RequestDateTime.desc())
        
        search_criteria = {
            "SubscriptionCode": "",
            "FirstName": "",
            "LastName": "",
            "Mobile1": "",
            "RescuerName": ""
        }
        
        if request.method == "POST":
            if "export_excel" not in request.form:
                # جستجو
                search_criteria = {
                    "SubscriptionCode": request.form.get("subscription_code", "").strip(),
                    "FirstName": request.form.get("first_name", "").strip(),
                    "LastName": request.form.get("last_name", "").strip(),
                    "Mobile1": request.form.get("mobile_one", "").strip(),
                    "RescuerName": request.form.get("rescuer_name", "").strip()
                }
                
                for key, value in search_criteria.items():
                    if value:
                        query = query.filter(getattr(Service, key).ilike(f"%{value}%"))
                        print(f"فیلتر اعمال‌شده: {key} LIKE '%{value}%'")
            
            # اکسپورت اکسل
            if "export_excel" in request.form:
                services = query.all()
                export_data = []
                
                for s in services:
                    # محاسبه تاریخ شمسی درخواست
                    shamsi_request = "نامشخص"
                    if s.RequestDateTime:
                        try:
                            shamsi_request = jdatetime.datetime.fromgregorian(
                                datetime=s.RequestDateTime
                            ).strftime('%Y/%m/%d %H:%M')
                        except (ValueError, TypeError):
                            shamsi_request = s.RequestDateTime.strftime('%Y/%m/%d %H:%M') if s.RequestDateTime else "نامشخص"
                    
                    export_data.append([
                        s.SubscriptionCode or '',
                        s.FirstName or '',
                        s.LastName or '',
                        s.Mobile1 or '',
                        s.RescuerName or 'نامشخص',
                        s.CarType or '',
                        shamsi_request,
                        s.CompanyPayment or 0,
                        s.UserPayment or 0,
                        s.ServiceType or 'نامشخص',
                        s.Satisfaction or 'ثبت نشده'
                    ])
                
                df = pd.DataFrame(export_data, columns=[
                    'کد اشتراک', 'نام', 'نام خانوادگی', 'موبایل', 'نام ناجی',
                    'نوع خودرو', 'تاریخ درخواست امداد', 'مبلغ پرداختی شرکت',
                    'مبلغ پرداختی کاربر', 'نوع سرویس', 'رضایت‌سنجی'
                ])
                
                output = BytesIO()
                df.to_excel(output, index=False)
                output.seek(0)
                
                timestamp = jdatetime.datetime.now().strftime('%Y%m%d_%H%M%S')
                return send_file(
                    output,
                    download_name=f"services_{timestamp}.xlsx",
                    as_attachment=True,
                    mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
        
        # صفحه‌بندی و نمایش
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        services = pagination.items
        
        # اضافه کردن تاریخ شمسی
        for service in services:
            if service.RequestDateTime:
                try:
                    service.shamsi_request = jdatetime.datetime.fromgregorian(
                        datetime=service.RequestDateTime
                    ).strftime('%Y/%m/%d %H:%M')
                except (ValueError, TypeError):
                    service.shamsi_request = service.RequestDateTime.strftime('%Y/%m/%d %H:%M') if service.RequestDateTime else "نامشخص"
            else:
                service.shamsi_request = "نامشخص"
        
        print(f"کوئری نهایی: {query}")
        print(f"جستجو با معیارها: {search_criteria}, تعداد نتایج: {pagination.total}")
        
        return render_template(
            "manage_services.html",
            services=services,
            page=page,
            total_pages=pagination.pages,
            search_criteria=search_criteria
        )
    
    except Exception as e:
        flash(f"خطا در بارگذاری صفحه سرویس‌ها: {str(e)}", "danger")
        print(f"Error in manage_services: {str(e)}")
        return render_template("manage_services.html", services=[], page=1, total_pages=1)