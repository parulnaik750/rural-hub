from flask import Blueprint, render_template, request, flash, redirect, url_for, abort
from flask_login import login_required, current_user
from app.models import BarterItem, BarterOffer
from app import db
from app.utils import upload_image
from app.services_helper import award_reward_points, create_notification

barter = Blueprint('barter', __name__)

@barter.route('/')
def index():
    query = request.args.get('q')
    category = request.args.get('category')
    
    base_q = BarterItem.query.filter_by(status='active')
    if query:
        base_q = base_q.filter(
            (BarterItem.title.ilike(f'%{query}%')) | 
            (BarterItem.desired_item.ilike(f'%{query}%'))
        )
    if category:
        base_q = base_q.filter(BarterItem.category.ilike(f'%{category}%'))
        
    items = base_q.order_by(BarterItem.created_at.desc()).all()
    return render_template('barter/index.html', items=items)

@barter.route('/<int:item_id>')
def details(item_id):
    item = BarterItem.query.get_or_404(item_id)
    # Get user's own active items if logged in for offering
    user_items = []
    if current_user.is_authenticated:
        user_items = BarterItem.query.filter_by(user_id=current_user.id, status='active').all()
    return render_template('barter/details.html', item=item, user_items=user_items)

# ==================== FEATURE 4: Smart Barter Matching ====================
@barter.route('/matches')
@login_required
def smart_matches():
    """
    Feature 4: Smart bidirectional barter matching algorithm.
    Finds compatible swaps where User A's offering matches User B's desire,
    and User B's offering matches User A's desire.
    """
    my_items = BarterItem.query.filter_by(user_id=current_user.id, status='active').all()
    other_items = BarterItem.query.filter(BarterItem.user_id != current_user.id, BarterItem.status == 'active').all()
    
    suggested_matches = []
    for mine in my_items:
        mine_wants = mine.desired_item.lower().split()
        mine_has = mine.title.lower().split()
        
        for other in other_items:
            other_wants = other.desired_item.lower().split()
            other_has = other.title.lower().split()
            
            # Compatibility score: does what they have match what I want?
            direct_match = any(w in other.title.lower() for w in mine_wants) or any(w in mine.desired_item.lower() for w in other_has)
            reverse_match = any(w in mine.title.lower() for w in other_wants) or any(w in other.desired_item.lower() for w in mine_has)
            
            if direct_match or reverse_match:
                compatibility = 95 if (direct_match and reverse_match) else 75
                suggested_matches.append({
                    'my_item': mine,
                    'other_item': other,
                    'compatibility': compatibility,
                    'reason': f"Your '{mine.title}' aligns with their request for '{other.desired_item}'"
                })
                
    return render_template('barter/matches.html', matches=suggested_matches)

@barter.route('/offer/<int:target_id>', methods=['POST'])
@login_required
def make_offer(target_id):
    target_item = BarterItem.query.get_or_404(target_id)
    offered_item_id = request.form.get('offered_item_id')
    
    if not offered_item_id:
        flash('Please select an item you wish to offer in exchange.', 'danger')
        return redirect(url_for('barter.details', item_id=target_id))
        
    offer = BarterOffer(
        target_item_id=target_item.id,
        offered_item_id=int(offered_item_id),
        proposer_id=current_user.id,
        status='pending'
    )
    db.session.add(offer)
    
    create_notification(
        target_item.user_id,
        'New Barter Exchange Proposal',
        f'{current_user.name} proposed an item exchange for your "{target_item.title}".',
        url_for('barter.details', item_id=target_item.id)
    )
    db.session.commit()
    
    flash('Exchange proposal sent to the owner!', 'success')
    return redirect(url_for('barter.details', item_id=target_id))

@barter.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        title = request.form.get('title')
        category = request.form.get('category', 'General')
        description = request.form.get('description')
        desired_item = request.form.get('desired_item')
        location = request.form.get('location')
        image = request.files.get('image')
        
        if not all([title, description, desired_item, location]):
            flash('All fields are required.', 'danger')
            return redirect(url_for('barter.add'))
            
        image_url = None
        if image and image.filename != '':
            image_url = upload_image(image)
            
        new_item = BarterItem(
            user_id=current_user.id,
            title=title,
            category=category,
            description=description,
            desired_item=desired_item,
            location=location,
            image_url=image_url
        )
        db.session.add(new_item)
        award_reward_points(current_user.id, 20, 'barter_listed', f'Listed item {title} for barter')
        db.session.commit()
        
        flash('Barter item listed successfully! (+20 Reward Points)', 'success')
        return redirect(url_for('barter.details', item_id=new_item.id))
        
    return render_template('barter/add.html')
