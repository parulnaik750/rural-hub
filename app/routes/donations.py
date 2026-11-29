from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models import DonationItem, DonationClaim
from app import db
from app.utils import upload_image
from app.services_helper import award_reward_points, create_notification

donations = Blueprint('donations', __name__)

@donations.route('/')
def index():
    category = request.args.get('category')
    query = DonationItem.query.filter_by(status='available')
    if category:
        query = query.filter(DonationItem.category.ilike(f'%{category}%'))
    items = query.order_by(DonationItem.created_at.desc()).all()
    return render_template('donations/index.html', donations=items)

@donations.route('/<int:item_id>')
def details(item_id):
    item = DonationItem.query.get_or_404(item_id)
    return render_template('donations/details.html', item=item)

@donations.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        title = request.form.get('title')
        category = request.form.get('category')
        condition = request.form.get('condition', 'Good')
        description = request.form.get('description')
        location = request.form.get('location')
        image = request.files.get('image')
        
        if not all([title, category, description, location]):
            flash('All fields are required.', 'danger')
            return redirect(url_for('donations.add'))
            
        image_url = None
        if image and image.filename != '':
            image_url = upload_image(image)
            
        new_donation = DonationItem(
            donor_id=current_user.id,
            title=title,
            category=category,
            condition=condition,
            description=description,
            location=location,
            image_url=image_url
        )
        db.session.add(new_donation)
        award_reward_points(current_user.id, 40, 'donation_listed', f'Pledged donation of {title}')
        db.session.commit()
        
        flash('Donation listed! Thank you for supporting the community (+40 Reward Points)', 'success')
        return redirect(url_for('donations.details', item_id=new_donation.id))
        
    return render_template('donations/add.html')

@donations.route('/<int:item_id>/claim', methods=['POST'])
@login_required
def claim(item_id):
    item = DonationItem.query.get_or_404(item_id)
    if item.donor_id == current_user.id:
        flash('You cannot claim your own donation.', 'danger')
        return redirect(url_for('donations.details', item_id=item_id))
        
    reason = request.form.get('reason', 'I am in need of this item.')
    claim_req = DonationClaim(
        donation_id=item.id,
        recipient_id=current_user.id,
        reason=reason
    )
    db.session.add(claim_req)
    
    create_notification(
        item.donor_id,
        'Donation Request Received',
        f'{current_user.name} submitted a request for your donated item "{item.title}".',
        url_for('dashboards.index')
    )
    db.session.commit()
    
    flash('Claim request submitted to the donor. They will contact you shortly.', 'success')
    return redirect(url_for('donations.details', item_id=item_id))
