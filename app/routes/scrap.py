from flask import Blueprint, render_template, request, flash, redirect, url_for, abort
from flask_login import login_required, current_user
from app.models import ScrapItem, Bid, PickupRequest
from app import db
from app.utils import upload_image, role_required
from app.services_helper import estimate_scrap_price, award_reward_points, create_notification
from datetime import datetime

scrap = Blueprint('scrap', __name__)

@scrap.route('/')
def index():
    category = request.args.get('category')
    location = request.args.get('location')
    
    query = ScrapItem.query.filter_by(status='active')
    if category:
        query = query.filter(ScrapItem.category.ilike(f'%{category}%'))
    if location:
        query = query.filter(ScrapItem.location.ilike(f'%{location}%'))
        
    items = query.order_by(ScrapItem.created_at.desc()).all()
    return render_template('scrap/index.html', items=items)

@scrap.route('/<int:item_id>')
def details(item_id):
    item = ScrapItem.query.get_or_404(item_id)
    bids = Bid.query.filter_by(item_id=item_id).order_by(Bid.bid_amount.desc()).all()
    highest_bid = bids[0] if bids else None
    
    # Feature 1 comparison: AI estimated range
    estimation = estimate_scrap_price(item.category, item.weight_kg or 10.0)
    
    # Active pickup if existing
    active_pickup = PickupRequest.query.filter_by(scrap_item_id=item_id).first()
    
    return render_template('scrap/details.html', item=item, bids=bids, highest_bid=highest_bid, estimation=estimation, active_pickup=active_pickup)

@scrap.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        title = request.form.get('title')
        category = request.form.get('category')
        description = request.form.get('description')
        quantity = request.form.get('quantity')
        weight_kg = float(request.form.get('weight_kg', 1.0))
        location = request.form.get('location')
        image = request.files.get('image')
        
        if not title or not category or not quantity or not location:
            flash('Required fields are missing.', 'danger')
            return redirect(url_for('scrap.add'))
            
        image_url = None
        if image and image.filename != '':
            image_url = upload_image(image)
            
        estimation = estimate_scrap_price(category, weight_kg)
        
        new_item = ScrapItem(
            user_id=current_user.id,
            title=title,
            category=category,
            description=description,
            quantity=quantity,
            weight_kg=weight_kg,
            estimated_price=estimation['estimated_price'],
            location=location,
            image_url=image_url
        )
        db.session.add(new_item)
        
        award_reward_points(current_user.id, 15, 'scrap_listed', f'Listed scrap item {title}')
        db.session.commit()
        
        flash('Scrap item listed successfully! (+15 Reward Points)', 'success')
        return redirect(url_for('scrap.details', item_id=new_item.id))
        
    return render_template('scrap/add.html')

@scrap.route('/<int:item_id>/bid', methods=['POST'])
@login_required
@role_required(['dealer', 'admin'])
def place_bid(item_id):
    item = ScrapItem.query.get_or_404(item_id)
    if item.status != 'active':
        flash('This scrap item is no longer accepting bids.', 'danger')
        return redirect(url_for('scrap.details', item_id=item_id))
        
    bid_amount = request.form.get('bid_amount')
    note = request.form.get('note', '')
    
    try:
        bid_val = float(bid_amount)
        if bid_val <= 0:
            raise ValueError
    except (ValueError, TypeError):
        flash('Please enter a valid bid amount.', 'danger')
        return redirect(url_for('scrap.details', item_id=item_id))
        
    new_bid = Bid(
        item_id=item.id,
        dealer_id=current_user.id,
        bid_amount=bid_val,
        note=note,
        status='pending'
    )
    db.session.add(new_bid)
    
    # Notify scrap owner
    create_notification(
        item.user_id,
        'New Bid on Your Scrap Item',
        f'Dealer {current_user.name} placed a bid of ₹{bid_val} on your item "{item.title}".',
        url_for('scrap.details', item_id=item.id)
    )
    db.session.commit()
    
    flash('Your bid has been placed successfully!', 'success')
    return redirect(url_for('scrap.details', item_id=item_id))

@scrap.route('/bid/<int:bid_id>/accept', methods=['POST'])
@login_required
def accept_bid(bid_id):
    bid = Bid.query.get_or_404(bid_id)
    item = bid.scrap_item
    
    if item.user_id != current_user.id and current_user.role != 'admin':
        abort(403)
        
    bid.status = 'accepted'
    item.status = 'sold'
    
    # Reject other pending bids
    other_bids = Bid.query.filter(Bid.item_id == item.id, Bid.id != bid.id).all()
    for ob in other_bids:
        ob.status = 'rejected'
        
    # Award points to seller and dealer
    award_reward_points(current_user.id, 50, 'scrap_sold', f'Sold scrap item {item.title}')
    award_reward_points(bid.dealer_id, 30, 'scrap_purchased', f'Won scrap auction for {item.title}')
    
    create_notification(
        bid.dealer_id,
        'Congratulations! Bid Accepted',
        f'Your bid of ₹{bid.bid_amount} for "{item.title}" was accepted by the seller.',
        url_for('scrap.details', item_id=item.id)
    )
    db.session.commit()
    
    flash('Bid accepted! You can now arrange pickup with the dealer.', 'success')
    return redirect(url_for('scrap.details', item_id=item.id))

# ==================== FEATURE 11: Pickup and Delivery Management ====================
@scrap.route('/<int:item_id>/schedule-pickup', methods=['POST'])
@login_required
def schedule_pickup(item_id):
    item = ScrapItem.query.get_or_404(item_id)
    date_str = request.form.get('scheduled_date')
    address = request.form.get('pickup_address') or item.location
    notes = request.form.get('notes', '')
    
    accepted_bid = Bid.query.filter_by(item_id=item.id, status='accepted').first()
    dealer_id = accepted_bid.dealer_id if accepted_bid else (current_user.id if current_user.role == 'dealer' else None)
    
    if not dealer_id:
        flash('An accepted bid is required before scheduling pickup.', 'warning')
        return redirect(url_for('scrap.details', item_id=item_id))
        
    try:
        scheduled_date = datetime.strptime(date_str, '%Y-%m-%d')
    except (ValueError, TypeError):
        scheduled_date = datetime.now()
        
    pickup = PickupRequest(
        scrap_item_id=item.id,
        dealer_id=dealer_id,
        customer_id=item.user_id,
        scheduled_date=scheduled_date,
        pickup_address=address,
        notes=notes,
        status='Pickup Scheduled'
    )
    db.session.add(pickup)
    
    create_notification(
        dealer_id if current_user.id == item.user_id else item.user_id,
        'Pickup Scheduled',
        f'Scrap pickup scheduled for {scheduled_date.strftime("%d %b %Y")} at {address}.',
        url_for('scrap.details', item_id=item.id)
    )
    db.session.commit()
    
    flash('Pickup scheduled successfully!', 'success')
    return redirect(url_for('scrap.details', item_id=item.id))

@scrap.route('/<int:item_id>/delete', methods=['POST'])
@login_required
def delete_item(item_id):
    item = ScrapItem.query.get_or_404(item_id)
    if item.user_id != current_user.id and current_user.role != 'admin':
        abort(403)
        
    # Delete related pickup requests and bids
    PickupRequest.query.filter_by(scrap_item_id=item.id).delete()
    Bid.query.filter_by(item_id=item.id).delete()
    
    db.session.delete(item)
    db.session.commit()
    flash('Scrap item deleted successfully.', 'success')
    return redirect(request.referrer or url_for('scrap.index'))

@scrap.route('/pickup/<int:pickup_id>/update-status', methods=['POST'])
@login_required
def update_pickup_status(pickup_id):
    pickup = PickupRequest.query.get_or_404(pickup_id)
    new_status = request.form.get('status')
    
    if current_user.id not in [pickup.dealer_id, pickup.customer_id] and current_user.role != 'admin':
        abort(403)
        
    if new_status in ['Accepted', 'Pickup Scheduled', 'Picked Up', 'Completed', 'Cancelled']:
        pickup.status = new_status
        if new_status == 'Completed':
            award_reward_points(pickup.customer_id, 25, 'pickup_completed', 'Completed scrap doorstep recycling pickup')
        db.session.commit()
        flash(f'Pickup status updated to: {new_status}', 'success')
        
    return redirect(url_for('scrap.details', item_id=pickup.scrap_item_id))
