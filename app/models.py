from datetime import date, datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    policies = db.relationship("Policy", backref="owner", lazy=True, cascade="all, delete-orphan")
    categories = db.relationship("Category", backref="owner", lazy=True, cascade="all, delete-orphan")

class Policy(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    policy_name = db.Column(db.String(180), nullable=False)
    policy_number = db.Column(db.String(120))
    category = db.Column(db.String(40), nullable=False)
    provider = db.Column(db.String(160))
    person_name = db.Column(db.String(160))
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    payment_frequency = db.Column(db.String(30), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    next_due_date = db.Column(db.Date, nullable=False, index=True)
    last_paid_date = db.Column(db.Date)
    status = db.Column(db.String(30), nullable=False, default="Paid")
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    payments = db.relationship("Payment", backref="policy", lazy=True, cascade="all, delete-orphan")
    skipped_payments = db.relationship("SkippedPayment", backref="policy", lazy=True, cascade="all, delete-orphan")

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    policy_id = db.Column(db.Integer, db.ForeignKey("policy.id"), nullable=False, index=True)
    due_date = db.Column(db.Date, nullable=False)
    payment_date = db.Column(db.Date, nullable=False)
    amount = db.Column(db.Numeric(12, 2))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class SkippedPayment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    policy_id = db.Column(db.Integer, db.ForeignKey("policy.id"), nullable=False, index=True)
    due_date = db.Column(db.Date, nullable=False)
    skipped_date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    name = db.Column(db.String(40), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class DisabledCategory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    name = db.Column(db.String(40), nullable=False)

class Reminder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    policy_id = db.Column(db.Integer, db.ForeignKey("policy.id"), nullable=False)
    reminder_date = db.Column(db.Date, nullable=False)
    days_before = db.Column(db.Integer, nullable=False)
    sent = db.Column(db.Boolean, default=False)
