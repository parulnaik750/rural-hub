from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models import (
    ScrapItem, Bid, Service, ServiceBooking, BarterItem,
    EquipmentRental, Equipment, DonationItem, DonationClaim,
    JobListing, JobApplication, PickupRequest, User, Feedback
)
from app import db
from app.utils import role_required
from app.services_helper import award_reward_points, create_notification

dashboards = Blueprint('dashboards', __name__)

@dashboards.route('/')
@login_required
def index():
    if current_user.role == 'admin':
        return redirect(url_for('admin.index'))
    elif current_user.role == 'dealer':
        return render_template('dashboards/dealer.html')
    elif current_user.role == 'service_provider':
        return render_template('dashboards/provider.html')
    else:
        # Default user dashboard with 2.0 features
        scrap_listings = ScrapItem.query.filter_by(user_id=current_user.id).all()
        service_bookings = ServiceBooking.query.filter_by(customer_id=current_user.id).all()
        barter_listings = BarterItem.query.filter_by(user_id=current_user.id).all()
        equipment_rentals = EquipmentRental.query.filter_by(renter_id=current_user.id).all()
        my_equipment = Equipment.query.filter_by(owner_id=current_user.id).all()
        my_donations = DonationItem.query.filter_by(donor_id=current_user.id).all()
        job_apps = JobApplication.query.filter_by(worker_id=current_user.id).all()
        
        return render_template(
            'dashboards/user.html',
            scrap_listings=scrap_listings,
            service_bookings=service_bookings,
            barter_listings=barter_listings,
            equipment_rentals=equipment_rentals,
            my_equipment=my_equipment,
            my_donations=my_donations,
            job_apps=job_apps
        )

@dashboards.route('/dealer-data')
@login_required
@role_required(['dealer', 'admin'])
def dealer_data():
    my_bids = Bid.query.filter_by(dealer_id=current_user.id).all()
    won_bids = [bid for bid in my_bids if bid.status == 'accepted']
    pickups = PickupRequest.query.filter_by(dealer_id=current_user.id).all()
    return render_template('dashboards/partials/_dealer_bids.html', my_bids=my_bids, won_bids=won_bids, pickups=pickups)

@dashboards.route('/provider-data')
@login_required
@role_required(['service_provider', 'admin'])
def provider_data():
    my_services = Service.query.filter_by(provider_id=current_user.id).all()
    service_ids = [s.id for s in my_services]
    bookings = ServiceBooking.query.filter(ServiceBooking.service_id.in_(service_ids)).all() if service_ids else []
    return render_template('dashboards/partials/_provider_data.html', my_services=my_services, bookings=bookings)

@dashboards.route('/booking/<int:booking_id>/update', methods=['POST'])
@login_required
@role_required(['service_provider', 'admin'])
def update_booking(booking_id):
    booking = ServiceBooking.query.get_or_404(booking_id)
    if booking.service.provider_id != current_user.id and current_user.role != 'admin':
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('dashboards.index'))
        
    status = request.form.get('status')
    if status in ['accepted', 'rejected', 'completed', 'cancelled']:
        booking.status = status
        if status == 'completed':
            award_reward_points(booking.customer_id, 30, 'service_completed', 'Service booking completed successfully')
            award_reward_points(current_user.id, 40, 'service_fulfilled', 'Completed customer service booking')
            
        create_notification(
            booking.customer_id,
            f'Booking Status: {status.capitalize()}',
            f'Your booking for "{booking.service.service_name}" is now {status}.',
            url_for('dashboards.index')
        )
        db.session.commit()
        flash('Booking status updated.', 'success')
    else:
        flash('Invalid status.', 'danger')
        
    return redirect(url_for('dashboards.index'))

@dashboards.route('/rental/<int:rental_id>/update', methods=['POST'])
@login_required
def update_rental(rental_id):
    rental = EquipmentRental.query.get_or_404(rental_id)
    if rental.equipment.owner_id != current_user.id and current_user.role != 'admin':
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('dashboards.index'))
        
    status = request.form.get('status')
    if status in ['approved', 'rejected', 'in_use', 'completed', 'cancelled']:
        rental.status = status
        if status == 'completed':
            award_reward_points(rental.renter_id, 35, 'rental_completed', 'Equipment rental completed')
            award_reward_points(current_user.id, 35, 'equipment_provided', 'Equipment rental fulfilled')
            
        create_notification(
            rental.renter_id,
            f'Equipment Rental {status.capitalize()}',
            f'Your rental request for "{rental.equipment.name}" was marked as {status}.',
            url_for('dashboards.index')
        )
        db.session.commit()
        flash('Rental status updated.', 'success')
        
    return redirect(url_for('dashboards.index'))
