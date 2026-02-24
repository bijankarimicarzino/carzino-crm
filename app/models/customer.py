from app import db

class Customer(db.Model):
    __tablename__ = 'customers'
    id = db.Column(db.Integer, primary_key=True)
    agency_id = db.Column(db.String(50), nullable=True)
    subscription_code = db.Column(db.String(50), unique=True, nullable=False)
    marketer_name = db.Column(db.String(100), nullable=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    car_plate = db.Column(db.String(50), nullable=True)  # افزایش به 50
    car_type = db.Column(db.String(50), nullable=True)
    car_color = db.Column(db.String(30), nullable=True)
    car_model = db.Column(db.String(50), nullable=True)
    phone_landline = db.Column(db.String(20), nullable=True)
    mobile_one = db.Column(db.String(20), nullable=True)
    mobile_two = db.Column(db.String(20), nullable=True)
    province = db.Column(db.String(50), nullable=True)
    city = db.Column(db.String(50), nullable=True)
    address = db.Column(db.Text, nullable=True)
    subscription_issue_date = db.Column(db.DateTime, nullable=True)
    subscription_expiry_date = db.Column(db.DateTime, nullable=True)
    subscription_amount = db.Column(db.Float, nullable=True)
    national_code = db.Column(db.String(15), nullable=True)  # افزایش به 15
    subscription_status = db.Column(db.Boolean, default=False, nullable=True)
    blacklist = db.Column(db.Boolean, default=False, nullable=True)
    plan_type = db.Column(db.String(50), nullable=True)
    previous_subscription_code = db.Column(db.String(50), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=db.func.now())
    updated_at = db.Column(db.DateTime, nullable=True, onupdate=db.func.now())
    created_by = db.Column(db.String(100), nullable=True)
    notes = db.Column(db.Text, nullable=True)