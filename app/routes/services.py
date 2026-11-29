from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models import Service, ServiceBooking, Feedback
from app import db
from app.utils import role_required
from app.services_helper import award_reward_points, create_notification
from datetime import datetime

services = Blueprint('services', __name__)

@services.route('/')
def index():
    category = request.args.get('category')
    location = request.args.get('location')
    
    query = Service.query.filter_by(status='active')
    if category:
        query = query.filter((Service.service_name.ilike(f'%{category}%')) | (Service.category.ilike(f'%{category}%')))
    if location:
        query = query.filter(Service.location.ilike(f'%{location}%'))
        
    items = query.order_by(Service.created_at.desc()).all()
    return render_template('services/index.html', services=items)

@services.route('/<int:service_id>')
def details(service_id):
    service = Service.query.get_or_404(service_id)
    reviews = Feedback.query.filter_by(target_type='service', target_id=service_id).order_by(Feedback.created_at.desc()).all()
    return render_template('services/details.html', service=service, reviews=reviews)

@services.route('/add', methods=['GET', 'POST'])
@login_required
@role_required(['service_provider', 'admin'])
def add():
    if request.method == 'POST':
        service_name = request.form.get('service_name')
        category = request.form.get('category', 'General')
        description = request.form.get('description')
        price = request.form.get('price')
        location = request.form.get('location')
        availability = request.form.get('availability')
        
        if not all([service_name, description, price, location, availability]):
            flash('All fields are required.', 'danger')
            return redirect(url_for('services.add'))
            
        try:
            price = float(price)
            if price < 0:
                raise ValueError
        except (TypeError, ValueError):
            flash('Invalid price.', 'danger')
            return redirect(url_for('services.add'))
            
        new_service = Service(
            provider_id=current_user.id,
            service_name=service_name,
            category=category,
            description=description,
            price=price,
            location=location,
            availability=availability
        )
        db.session.add(new_service)
        award_reward_points(current_user.id, 25, 'service_listed', f'Listed service {service_name}')
        db.session.commit()
        
        flash('Service listed successfully! (+25 Reward Points)', 'success')
        return redirect(url_for('services.details', service_id=new_service.id))
        
    return render_template('services/add.html')

@services.route('/<int:service_id>/book', methods=['POST'])
@login_required
def book(service_id):
    service = Service.query.get_or_404(service_id)
    
    if service.provider_id == current_user.id:
        flash('You cannot book your own service.', 'danger')
        return redirect(url_for('services.details', service_id=service_id))
        
    booking_date_str = request.form.get('booking_date')
    notes = request.form.get('notes', '')
    if not booking_date_str:
        flash('Booking date is required.', 'danger')
        return redirect(url_for('services.details', service_id=service_id))
        
    try:
        booking_date = datetime.strptime(booking_date_str, '%Y-%m-%d')
    except ValueError:
        flash('Invalid date format.', 'danger')
        return redirect(url_for('services.details', service_id=service_id))
        
    new_booking = ServiceBooking(
        service_id=service.id,
        customer_id=current_user.id,
        booking_date=booking_date,
        notes=notes
    )
    db.session.add(new_booking)
    
    create_notification(
        service.provider_id,
        'New Service Appointment Booked',
        f'{current_user.name} booked "{service.service_name}" for {booking_date.strftime("%d %b %Y")}.',
        url_for('dashboards.index')
    )
    db.session.commit()
    
    flash('Service booked successfully! Waiting for provider approval.', 'success')
    return redirect(url_for('dashboards.index'))
