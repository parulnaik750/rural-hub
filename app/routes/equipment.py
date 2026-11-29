from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models import Equipment, EquipmentRental
from app import db
from app.utils import upload_image
from app.services_helper import award_reward_points, create_notification
from datetime import datetime

equipment = Blueprint('equipment', __name__)

@equipment.route('/')
def index():
    category = request.args.get('category')
    location = request.args.get('location')
    
    query = Equipment.query.filter_by(is_available=True)
    if category:
        query = query.filter(Equipment.category.ilike(f'%{category}%'))
    if location:
        query = query.filter(Equipment.location.ilike(f'%{location}%'))
        
    items = query.order_by(Equipment.created_at.desc()).all()
    return render_template('equipment/index.html', equipment_list=items)

@equipment.route('/<int:item_id>')
def details(item_id):
    item = Equipment.query.get_or_404(item_id)
    return render_template('equipment/details.html', item=item)

@equipment.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        name = request.form.get('name')
        category = request.form.get('category')
        description = request.form.get('description')
        rental_rate = request.form.get('rental_rate')
        rate_unit = request.form.get('rate_unit', 'hour')
        location = request.form.get('location')
        image = request.files.get('image')
        
        if not all([name, category, description, rental_rate, location]):
            flash('Please complete all required fields.', 'danger')
            return redirect(url_for('equipment.add'))
            
        try:
            rate = float(rental_rate)
            if rate <= 0:
                raise ValueError
        except ValueError:
            flash('Invalid rental rate.', 'danger')
            return redirect(url_for('equipment.add'))
            
        image_url = None
        if image and image.filename != '':
            image_url = upload_image(image)
            
        new_equip = Equipment(
            owner_id=current_user.id,
            name=name,
            category=category,
            description=description,
            rental_rate=rate,
            rate_unit=rate_unit,
            location=location,
            image_url=image_url
        )
        db.session.add(new_equip)
        
        # Reward points for listing equipment
        award_reward_points(current_user.id, 20, 'equipment_listed', f'Listed equipment {name}')
        db.session.commit()
        
        flash('Agricultural equipment listed for rental successfully! (+20 Reward Points)', 'success')
        return redirect(url_for('equipment.details', item_id=new_equip.id))
        
    return render_template('equipment/add.html')

@equipment.route('/<int:item_id>/book', methods=['POST'])
@login_required
def book(item_id):
    item = Equipment.query.get_or_404(item_id)
    if item.owner_id == current_user.id:
        flash('You cannot rent your own machinery.', 'danger')
        return redirect(url_for('equipment.details', item_id=item_id))
        
    start_date_str = request.form.get('start_date')
    end_date_str = request.form.get('end_date')
    duration = float(request.form.get('duration', 1.0))
    
    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
    except (ValueError, TypeError):
        flash('Please select valid booking dates.', 'danger')
        return redirect(url_for('equipment.details', item_id=item_id))
        
    estimated_amount = float(item.rental_rate) * duration
    
    rental = EquipmentRental(
        equipment_id=item.id,
        renter_id=current_user.id,
        start_date=start_date,
        end_date=end_date,
        total_hours_or_days=duration,
        estimated_amount=estimated_amount,
        status='pending'
    )
    db.session.add(rental)
    
    # Notify owner
    create_notification(
        item.owner_id,
        'New Rental Booking Request',
        f'{current_user.name} requested to rent your {item.name} starting {start_date.strftime("%d %b %Y")}.',
        url_for('dashboards.index')
    )
    db.session.commit()
    
    flash('Rental booking submitted! Waiting for owner confirmation.', 'success')
    return redirect(url_for('dashboards.index'))
