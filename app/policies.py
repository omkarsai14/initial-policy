from datetime import date
from decimal import Decimal, InvalidOperation
import calendar

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from sqlalchemy import or_

from .models import db, Policy, Payment, SkippedPayment, Category, DisabledCategory

policies_bp = Blueprint("policies", __name__)

FREQUENCIES = {
    "Monthly": 1,
    "Quarterly": 3,
    "Half-Yearly": 6,
    "Yearly": 12,
}
CATEGORIES = ["LIC", "SBI", "Vehicle", "Other"]

def add_months(d, months):
    total = d.year * 12 + (d.month - 1) + months
    year, month0 = divmod(total, 12)
    month = month0 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)

def calculate_next_due(last_paid, start_date, frequency):
    interval = FREQUENCIES[frequency]
    anchor = last_paid or start_date
    next_month = add_months(anchor, interval)
    day = min(start_date.day, calendar.monthrange(next_month.year, next_month.month)[1])
    return date(next_month.year, next_month.month, day)

def status_for(due):
    today = date.today()
    days = (due - today).days
    if days < 0:
        return "Overdue"
    if days <= 30:
        return "Due Soon"
    return "Paid"

def parse_date(value):
    return date.fromisoformat(value) if value else None

def owned_policy(policy_id):
    return Policy.query.filter_by(id=policy_id, user_id=current_user.id).first_or_404()

def available_categories():
    disabled = {item.name for item in DisabledCategory.query.filter_by(user_id=current_user.id).all()}
    existing = {category.name for category in Category.query.filter_by(user_id=current_user.id).all()}
    missing_defaults = [name for name in CATEGORIES if name not in existing and name not in disabled]
    if missing_defaults:
        db.session.add_all(Category(user_id=current_user.id, name=name) for name in missing_defaults)
        db.session.commit()
    return [category.name for category in Category.query.filter_by(user_id=current_user.id).order_by(Category.name).all()]

def save_policy_from_form(policy=None):
    form = request.form
    name = form.get("policy_name", "").strip()
    frequency = form.get("payment_frequency", "")
    category = form.get("category", "")
    try:
        amount = Decimal(form.get("amount", "0"))
    except InvalidOperation:
        amount = Decimal("0")

    start = parse_date(form.get("start_date"))
    last_paid = parse_date(form.get("last_paid_date"))

    if not name:
        raise ValueError("Policy name is required.")
    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")
    if frequency not in FREQUENCIES:
        raise ValueError("Invalid payment frequency.")
    if category not in available_categories():
        raise ValueError("Invalid category.")
    if not start:
        raise ValueError("Start date is required.")
    if start > date.today():
        raise ValueError("Start date cannot be in the future.")
    if last_paid and last_paid > date.today():
        raise ValueError("Last paid date cannot be in the future.")

    if policy is None:
        policy = Policy(user_id=current_user.id)

    policy.policy_name = name
    policy.policy_number = form.get("policy_number", "").strip()
    policy.category = category
    policy.provider = None
    policy.person_name = form.get("person_name", "").strip()
    policy.amount = amount
    policy.payment_frequency = frequency
    policy.start_date = start
    policy.last_paid_date = last_paid
    policy.next_due_date = calculate_next_due(last_paid, start, frequency)
    policy.status = status_for(policy.next_due_date)
    policy.notes = form.get("notes", "").strip()
    return policy

@policies_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("policies.dashboard"))
    return render_template("index.html")

@policies_bp.route("/dashboard")
@login_required
def dashboard():
    policies = Policy.query.filter_by(user_id=current_user.id).order_by(Policy.next_due_date.asc()).all()
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "All")
    status = request.args.get("status", "All")
    sort = request.args.get("sort", "due")

    query = Policy.query.filter_by(user_id=current_user.id)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(
            Policy.policy_name.ilike(like),
            Policy.policy_number.ilike(like),
            Policy.provider.ilike(like),
            Policy.person_name.ilike(like),
            Policy.category.ilike(like),
        ))
    if category != "All":
        query = query.filter_by(category=category)
    if status != "All":
        query = query.filter_by(status=status)

    if sort == "name":
        query = query.order_by(Policy.policy_name.asc())
    elif sort == "amount":
        query = query.order_by(Policy.amount.desc())
    elif sort == "status":
        query = query.order_by(Policy.status.asc(), Policy.next_due_date.asc())
    else:
        query = query.order_by(Policy.next_due_date.asc())

    policies = query.all()
    for p in policies:
        p.status = status_for(p.next_due_date)
    db.session.commit()

    total = Policy.query.filter_by(user_id=current_user.id).count()
    due_soon = Policy.query.filter_by(user_id=current_user.id, status="Due Soon").count()
    overdue = Policy.query.filter_by(user_id=current_user.id, status="Overdue").count()
    upcoming = Policy.query.filter_by(user_id=current_user.id).filter(Policy.next_due_date >= date.today()).count()

    return render_template(
        "dashboard.html",
        policies=policies,
        total=total,
        due_soon=due_soon,
        overdue=overdue,
        upcoming=upcoming,
        q=q, category=category, status=status, sort=sort,
        categories=available_categories(),
    )

@policies_bp.route("/policy/new", methods=["GET", "POST"])
@login_required
def new_policy():
    if request.method == "POST":
        try:
            policy = save_policy_from_form()
            db.session.add(policy)
            db.session.commit()
            flash("Policy added successfully.", "success")
            return redirect(url_for("policies.dashboard"))
        except ValueError as e:
            flash(str(e), "error")
    return render_template("policy_form.html", policy=None, categories=available_categories(), frequencies=list(FREQUENCIES), today=date.today())

@policies_bp.route("/policy/<int:policy_id>")
@login_required
def detail(policy_id):
    policy = owned_policy(policy_id)
    policy.status = status_for(policy.next_due_date)
    db.session.commit()
    return render_template("policy_detail.html", policy=policy, today=date.today(), skipped_payments=SkippedPayment.query.filter_by(policy_id=policy.id).order_by(SkippedPayment.due_date.desc()).all())

@policies_bp.route("/policy/<int:policy_id>/edit", methods=["GET", "POST"])
@login_required
def edit_policy(policy_id):
    policy = owned_policy(policy_id)
    if request.method == "POST":
        try:
            save_policy_from_form(policy)
            db.session.commit()
            flash("Policy updated.", "success")
            return redirect(url_for("policies.detail", policy_id=policy.id))
        except ValueError as e:
            flash(str(e), "error")
    return render_template("policy_form.html", policy=policy, categories=available_categories(), frequencies=list(FREQUENCIES), today=date.today())

@policies_bp.route("/policy/<int:policy_id>/delete", methods=["POST"])
@login_required
def delete_policy(policy_id):
    policy = owned_policy(policy_id)
    db.session.delete(policy)
    db.session.commit()
    flash("Policy deleted.", "success")
    return redirect(url_for("policies.dashboard"))

@policies_bp.route("/policy/<int:policy_id>/payment", methods=["POST"])
@login_required
def payment(policy_id):
    policy = owned_policy(policy_id)
    paid = parse_date(request.form.get("payment_date"))
    if not paid:
        flash("Please select a valid payment date.", "error")
        return redirect(url_for("policies.detail", policy_id=policy.id))
    if paid > date.today():
        flash("Payment date cannot be in the future.", "error")
        return redirect(url_for("policies.detail", policy_id=policy.id))

    old_due = policy.next_due_date
    policy.last_paid_date = paid
    policy.next_due_date = calculate_next_due(paid, policy.start_date, policy.payment_frequency)
    policy.status = status_for(policy.next_due_date)

    db.session.add(Payment(
        policy_id=policy.id,
        due_date=old_due,
        payment_date=paid,
        amount=policy.amount,
    ))
    db.session.commit()
    flash(f"Payment saved. Next due date is {policy.next_due_date.strftime('%d-%m-%Y')}.", "success")
    return redirect(url_for("policies.detail", policy_id=policy.id))

@policies_bp.route("/policy/<int:policy_id>/skip", methods=["POST"])
@login_required
def skip_payment(policy_id):
    policy = owned_policy(policy_id)
    skipped = parse_date(request.form.get("skipped_date")) or date.today()
    old_due = policy.next_due_date
    policy.next_due_date = add_months(old_due, FREQUENCIES[policy.payment_frequency])
    policy.status = status_for(policy.next_due_date)
    db.session.add(SkippedPayment(policy_id=policy.id, due_date=old_due, skipped_date=skipped))
    db.session.commit()
    flash(f"Payment skipped. Next due date is {policy.next_due_date.strftime('%d-%m-%Y')}.", "success")
    return redirect(url_for("policies.detail", policy_id=policy.id))

@policies_bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        name = request.form.get("category_name", "").strip()
        if not name:
            flash("Enter a category name.", "error")
        elif name in CATEGORIES or Category.query.filter_by(user_id=current_user.id, name=name).first():
            flash("That category already exists.", "error")
        else:
            db.session.add(Category(user_id=current_user.id, name=name))
            db.session.commit()
            flash("Category added.", "success")
            return redirect(url_for("policies.settings"))
    available_categories()
    return render_template("settings.html", managed_categories=Category.query.filter_by(user_id=current_user.id).order_by(Category.name).all())

@policies_bp.route("/settings/category/<int:category_id>/delete", methods=["POST"])
@login_required
def delete_category(category_id):
    category = Category.query.filter_by(id=category_id, user_id=current_user.id).first_or_404()
    affected_policies = Policy.query.filter_by(user_id=current_user.id, category=category.name).all()
    for policy in affected_policies:
        db.session.delete(policy)
    if category.name in CATEGORIES:
        db.session.add(DisabledCategory(user_id=current_user.id, name=category.name))
    db.session.delete(category)
    db.session.commit()
    flash(f"Category removed along with {len(affected_policies)} related polic{'y' if len(affected_policies) == 1 else 'ies'}.", "success")
    return redirect(url_for("policies.settings"))

@policies_bp.route("/settings/category/<int:category_id>/edit", methods=["POST"])
@login_required
def edit_category(category_id):
    category = Category.query.filter_by(id=category_id, user_id=current_user.id).first_or_404()
    name = request.form.get("category_name", "").strip()
    if not name:
        flash("Enter a category name.", "error")
    elif name in CATEGORIES or Category.query.filter(Category.user_id == current_user.id, Category.name == name, Category.id != category.id).first():
        flash("That category already exists.", "error")
    else:
        Policy.query.filter_by(user_id=current_user.id, category=category.name).update({"category": name})
        if category.name in CATEGORIES:
            db.session.add(DisabledCategory(user_id=current_user.id, name=category.name))
        category.name = name
        db.session.commit()
        flash("Category updated.", "success")
    return redirect(url_for("policies.settings"))

@policies_bp.route("/api/policies/<int:policy_id>/payment", methods=["POST"])
@login_required
def api_payment(policy_id):
    policy = owned_policy(policy_id)
    data = request.get_json(silent=True) or {}
    paid = parse_date(data.get("payment_date"))
    if not paid:
        return jsonify({"error": "Invalid payment date"}), 400
    if paid > date.today():
        return jsonify({"error": "Payment date cannot be in the future"}), 400

    old_due = policy.next_due_date
    policy.last_paid_date = paid
    policy.next_due_date = calculate_next_due(paid, policy.start_date, policy.payment_frequency)
    policy.status = status_for(policy.next_due_date)
    db.session.add(Payment(policy_id=policy.id, due_date=old_due, payment_date=paid, amount=policy.amount))
    db.session.commit()
    return jsonify({
        "ok": True,
        "last_paid_date": policy.last_paid_date.isoformat(),
        "next_due_date": policy.next_due_date.isoformat(),
        "status": policy.status,
    })
