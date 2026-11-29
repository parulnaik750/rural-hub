from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models import (
    User, ScrapItem, Bid, Service, ServiceBooking, BarterItem,
    Equipment, EquipmentRental, DonationItem, JobListing, PickupRequest
)
from app import db
from app.utils import role_required

admin = Blueprint('admin', __name__)

@admin.route('/')
@login_required
@role_required('admin')
def index():
    stats = {
        'total_users': User.query.count(),
        'total_dealers': User.query.filter_by(role='dealer').count(),
        'total_providers': User.query.filter_by(role='service_provider').count(),
        'active_scrap': ScrapItem.query.filter_by(status='active').count(),
        'total_bids': Bid.query.count(),
        'total_services': Service.query.count(),
        'total_bookings': ServiceBooking.query.count(),
        'active_barter': BarterItem.query.filter_by(status='active').count(),
        'total_equipment': Equipment.query.count(),
        'equipment_rentals': EquipmentRental.query.count(),
        'total_donations': DonationItem.query.count(),
        'total_jobs': JobListing.query.count(),
        'total_pickups': PickupRequest.query.count()
    }
    
    recent_users = User.query.order_by(User.created_at.desc()).limit(8).all()
    unverified_dealers = User.query.filter_by(role='dealer', is_verified=False).all()
    
    return render_template('dashboards/admin.html', stats=stats, recent_users=recent_users, unverified_dealers=unverified_dealers)

@admin.route('/verify-user/<int:user_id>', methods=['POST'])
@login_required
@role_required('admin')
def verify_user(user_id):
    user = User.query.get_or_404(user_id)
    badge = request.form.get('badge', 'Verified Partner')
    user.is_verified = True
    user.verification_badge = badge
    db.session.commit()
    flash(f'User {user.name} has been verified successfully with badge: {badge}', 'success')
    return redirect(url_for('admin.index'))
