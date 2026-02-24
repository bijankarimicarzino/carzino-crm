from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from app import db
from app.models import Rescuer, Garage
from datetime import datetime
import logging
import jdatetime
import pandas as pd
from io import BytesIO
from flask import send_file

bp = Blueprint('rescuer_garage', __name__, url_prefix='/rescuer-garage')

# تنظیم لاگ برای دیباگ
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

@bp.route('/rescuer/manage')
@login_required
def manage_rescuers():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = 10
        query = Rescuer.query.order_by(Rescuer.registration_date.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        rescuers = pagination.items
        for rescuer in rescuers:
            if rescuer.registration_date:
                rescuer.shamsi_date = jdatetime.date.fromgregorian(date=rescuer.registration_date).strftime('%Y/%m/%d')
            else:
                rescuer.shamsi_date = "نامشخص"
        logger.debug(f"کوئری نهایی: {query}")
        logger.debug(f"تعداد نتایج: {pagination.total}")
        return render_template('manage_rescuers.html', rescuers=rescuers, page=page, total_pages=pagination.pages)
    except Exception as e:
        logger.error(f"خطا در manage_rescuers: {str(e)}")
        raise

@bp.route('/rescuer/search', methods=['GET'])
@login_required
def search_rescuers():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = 10
        rescuer_code = request.args.get('rescuer_code', '').strip()
        first_name = request.args.get('first_name', '').strip()
        last_name = request.args.get('last_name', '').strip()
        mobile_one = request.args.get('mobile_one', '').strip()

        query = Rescuer.query
        if rescuer_code:
            query = query.filter(Rescuer.rescuer_code.ilike(f'%{rescuer_code}%'))
        if first_name:
            query = query.filter(Rescuer.first_name.ilike(f'%{first_name}%'))
        if last_name:
            query = query.filter(Rescuer.last_name.ilike(f'%{last_name}%'))
        if mobile_one:
            query = query.filter(Rescuer.mobile_one.ilike(f'%{mobile_one}%'))

        query = query.order_by(Rescuer.registration_date.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        rescuers = pagination.items
        for rescuer in rescuers:
            if rescuer.registration_date:
                rescuer.shamsi_date = jdatetime.date.fromgregorian(date=rescuer.registration_date).strftime('%Y/%m/%d')
            else:
                rescuer.shamsi_date = "نامشخص"
        return render_template('manage_rescuers.html', rescuers=rescuers, page=page, total_pages=pagination.pages)
    except Exception as e:
        logger.error(f"خطا در search_rescuers: {str(e)}")
        raise

@bp.route('/garage/search', methods=['GET'])
@login_required
def search_garages():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = 10
        garage_code = request.args.get('garage_code', '').strip()
        name = request.args.get('name', '').strip()
        last_name = request.args.get('last_name', '').strip()
        mobile_one = request.args.get('mobile_one', '').strip()

        query = Garage.query
        if garage_code:
            query = query.filter(Garage.garage_code.ilike(f'%{garage_code}%'))
        if name:
            query = query.filter(Garage.name.ilike(f'%{name}%'))
        if last_name:
            query = query.filter(Garage.last_name.ilike(f'%{last_name}%'))
        if mobile_one:
            query = query.filter(Garage.mobile_one.ilike(f'%{mobile_one}%'))

        query = query.order_by(Garage.registration_date.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        garages = pagination.items
        for garage in garages:
            if garage.registration_date:
                garage.shamsi_date = jdatetime.date.fromgregorian(date=garage.registration_date).strftime('%Y/%m/%d')
            else:
                garage.shamsi_date = "نامشخص"
        return render_template('manage_garages.html', garages=garages, page=page, total_pages=pagination.pages)
    except Exception as e:
        logger.error(f"خطا در search_garages: {str(e)}")
        raise

@bp.route('/rescuer/export', methods=['GET'])
@login_required
def export_rescuers():
    try:
        rescuers = Rescuer.query.all()
        data = [{
            'کد امدادگر': r.rescuer_code,
            'نام': r.first_name,
            'نام خانوادگی': r.last_name,
            'موبایل 1': r.mobile_one,
            'موبایل 2': r.mobile_two or 'نامشخص',
            'وسایل نقلیه': r.vehicle or 'نامشخص',
            'شهر': r.city or 'نامشخص',
            'آدرس': r.address or 'نامشخص',
            'تخصص': r.specialty or 'نامشخص',
            'تاریخ ثبت': jdatetime.date.fromgregorian(date=r.registration_date).strftime('%Y/%m/%d') if r.registration_date else 'نامشخص',
            'وضعیت': 'فعال' if r.status else 'غیرفعال'
        } for r in rescuers]
        
        df = pd.DataFrame(data)
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Rescuers')
        output.seek(0)
        
        return send_file(output, download_name='rescuers.xlsx', as_attachment=True)
    except Exception as e:
        logger.error(f"خطا در export_rescuers: {str(e)}")
        raise

@bp.route('/garage/export', methods=['GET'])
@login_required
def export_garages():
    try:
        garages = Garage.query.all()
        data = [{
            'کد تعمیرگاه': g.garage_code,
            'نام': g.name,
            'نام خانوادگی': g.last_name,
            'موبایل 1': g.mobile_one,
            'تلفن ثابت': g.phone_landline or 'نامشخص',
            'استان': g.province or 'نامشخص',
            'شهر': g.city or 'نامشخص',
            'آدرس': g.address or 'نامشخص',
            'تخصص': g.specialty or 'نامشخص',
            'تاریخ ثبت': jdatetime.date.fromgregorian(date=g.registration_date).strftime('%Y/%m/%d') if g.registration_date else 'نامشخص',
            'وضعیت': 'فعال' if g.status else 'غیرفعال'
        } for g in garages]
        
        df = pd.DataFrame(data)
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Garages')
        output.seek(0)
        
        return send_file(output, download_name='garages.xlsx', as_attachment=True)
    except Exception as e:
        logger.error(f"خطا در export_garages: {str(e)}")
        raise

@bp.route('/garage/manage')
@login_required
def manage_garages():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = 10
        query = Garage.query.order_by(Garage.registration_date.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        garages = pagination.items
        for garage in garages:
            if garage.registration_date:
                garage.shamsi_date = jdatetime.date.fromgregorian(date=garage.registration_date).strftime('%Y/%m/%d')
            else:
                garage.shamsi_date = "نامشخص"
        print(f"کوئری نهایی: {query}")
        print(f"تعداد نتایج: {pagination.total}")
        return render_template('manage_garages.html', garages=garages, page=page, total_pages=pagination.pages)
    except Exception as e:
        logger.error(f"خطا در manage_garages: {str(e)}")
        raise

@bp.route('/register', methods=['GET', 'POST'])
@login_required
def register():
    try:
        if request.method == 'POST':
            type_choice = request.form.get('type_choice')
            logger.debug(f'Received POST data: {request.form}')
            if type_choice == 'rescuer':
                logger.debug('Processing rescuer registration')
                rescuer_data = {
                    'rescuer_code': request.form.get('rescuer_code'),
                    'first_name': request.form.get('first_name'),
                    'last_name': request.form.get('last_name'),
                    'mobile_one': request.form.get('mobile_one'),
                    'mobile_two': request.form.get('mobile_two'),
                    'vehicle': request.form.get('vehicle'),
                    'city': request.form.get('city'),
                    'address': request.form.get('address'),
                    'specialty': request.form.get('specialty'),
                    'registration_date': datetime.strptime(request.form.get('registration_date'), '%Y-%m-%d').date(),
                    'status': request.form.get('status') == 'active'
                }
                logger.debug(f'Rescuer data: {rescuer_data}')
                if not all([rescuer_data['first_name'], rescuer_data['last_name'], rescuer_data['mobile_one'], rescuer_data['registration_date']]):
                    flash('نام، نام خانوادگی، موبایل 1 و تاریخ ثبت اجباری هستند.', 'danger')
                    return redirect(url_for('rescuer_garage.register'))
                rescuer = Rescuer(**rescuer_data)
                try:
                    db.session.add(rescuer)
                    db.session.commit()
                    flash('امدادگر با موفقیت ثبت شد!', 'success')
                except Exception as e:
                    db.session.rollback()
                    flash(f'خطا در ثبت امدادگر: {str(e)}', 'danger')
                    logger.error(f'Error registering rescuer: {str(e)}')
            elif type_choice == 'garage':
                logger.debug('Processing garage registration')
                garage = Garage(
                    garage_code=request.form.get('garage_code'),
                    name=request.form.get('name'),
                    last_name=request.form.get('last_name'),
                    mobile_one=request.form.get('mobile_one'),
                    phone_landline=request.form.get('phone_landline'),
                    province=request.form.get('province'),
                    city=request.form.get('city'),
                    address=request.form.get('address'),
                    specialty=request.form.get('specialty'),
                    registration_date=datetime.strptime(request.form.get('registration_date'), '%Y-%m-%d').date(),
                    status=request.form.get('status') == 'active'
                )
                try:
                    db.session.add(garage)
                    db.session.commit()
                    flash('تعمیرگاه با موفقیت ثبت شد!', 'success')
                except Exception as e:
                    db.session.rollback()
                    flash(f'خطا در ثبت تعمیرگاه: {str(e)}', 'danger')
            return redirect(url_for('rescuer_garage.register'))
        return render_template('register.html')
    except Exception as e:
        logger.error(f"خطا در register: {str(e)}")
        raise

@bp.route('/rescuer/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_rescuer(id):
    try:
        rescuer = Rescuer.query.get_or_404(id)
        if request.method == 'POST':
            rescuer.rescuer_code = request.form.get('rescuer_code')
            rescuer.first_name = request.form.get('first_name')
            rescuer.last_name = request.form.get('last_name')
            rescuer.mobile_one = request.form.get('mobile_one')
            rescuer.mobile_two = request.form.get('mobile_two')
            rescuer.vehicle = request.form.get('vehicle')
            rescuer.city = request.form.get('city')
            rescuer.address = request.form.get('address')
            rescuer.specialty = request.form.get('specialty')
            rescuer.registration_date = datetime.strptime(request.form.get('registration_date'), '%Y-%m-%d').date()
            rescuer.status = request.form.get('status') == 'active'
            try:
                db.session.commit()
                flash('امدادگر با موفقیت ویرایش شد!', 'success')
                return redirect(url_for('rescuer_garage.manage_rescuers'))
            except Exception as e:
                db.session.rollback()
                flash(f'خطا در ویرایش امدادگر: {str(e)}', 'danger')
        return render_template('edit_rescuer.html', rescuer=rescuer)
    except Exception as e:
        logger.error(f"خطا در edit_rescuer: {str(e)}")
        raise

@bp.route('/rescuer/delete/<int:id>', methods=['POST'])
@login_required
def delete_rescuer(id):
    try:
        rescuer = Rescuer.query.get_or_404(id)
        try:
            db.session.delete(rescuer)
            db.session.commit()
            flash('امدادگر با موفقیت حذف شد!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'خطا در حذف امدادگر: {str(e)}', 'danger')
        return redirect(url_for('rescuer_garage.manage_rescuers'))
    except Exception as e:
        logger.error(f"خطا در delete_rescuer: {str(e)}")
        raise

@bp.route('/garage/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_garage(id):
    try:
        garage = Garage.query.get_or_404(id)
        if request.method == 'POST':
            garage.garage_code = request.form.get('garage_code')
            garage.name = request.form.get('name')
            garage.last_name = request.form.get('last_name')
            garage.mobile_one = request.form.get('mobile_one')
            garage.phone_landline = request.form.get('phone_landline')
            garage.province = request.form.get('province')
            garage.city = request.form.get('city')
            garage.address = request.form.get('address')
            garage.specialty = request.form.get('specialty')
            garage.registration_date = datetime.strptime(request.form.get('registration_date'), '%Y-%m-%d').date()
            garage.status = request.form.get('status') == 'active'
            try:
                db.session.commit()
                flash('تعمیرگاه با موفقیت ویرایش شد!', 'success')
                return redirect(url_for('rescuer_garage.manage_garages'))
            except Exception as e:
                db.session.rollback()
                flash(f'خطا در ویرایش تعمیرگاه: {str(e)}', 'danger')
        return render_template('edit_garage.html', garage=garage)
    except Exception as e:
        logger.error(f"خطا در edit_garage: {str(e)}")
        raise

@bp.route('/garage/delete/<int:id>', methods=['POST'])
@login_required
def delete_garage(id):
    try:
        garage = Garage.query.get_or_404(id)
        try:
            db.session.delete(garage)
            db.session.commit()
            flash('تعمیرگاه با موفقیت حذف شد!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'خطا در حذف تعمیرگاه: {str(e)}', 'danger')
        return redirect(url_for('rescuer_garage.manage_garages'))
    except Exception as e:
        logger.error(f"خطا در delete_garage: {str(e)}")
        raise