import secrets
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from app.models import TransactionVerification, RewardTransaction, User, Notification
from app import db
from app.services_helper import award_reward_points

verification = Blueprint('verification', __name__)

# ==================== FEATURE 17: QR Verification System ====================
@verification.route('/generate-qr/<tx_type>/<int:ref_id>')
@login_required
def generate_qr(tx_type, ref_id):
    """
    Generates a secure QR token verification entry.
    """
    token = secrets.token_hex(16)
    v_record = TransactionVerification(
        token=token,
        transaction_type=tx_type,
        reference_id=ref_id,
        initiator_id=current_user.id,
        status='verified'
    )
    db.session.add(v_record)
    db.session.commit()
    
    verify_url = url_for('verification.verify_token', token=token, _external=True)
    # Simple, high-reliability SVG/PNG QR image via standard public CDN or renderable matrix
    qr_img_api = f"https://api.qrserver.com/v1/create-qr-code/?size=250x250&data={verify_url}"
    
    return render_template('verification/qr_display.html', token=token, verify_url=verify_url, qr_img_api=qr_img_api, tx_type=tx_type, ref_id=ref_id)

@verification.route('/verify/<token>')
def verify_token(token):
    v = TransactionVerification.query.filter_by(token=token).first()
    if not v:
        return render_template('verification/verify_result.html', success=False, message='Invalid or expired transaction token.')
    
    initiator = User.query.get(v.initiator_id)
    return render_template('verification/verify_result.html', success=True, record=v, initiator=initiator)

# ==================== FEATURE 7: Digital Reward Points ====================
@verification.route('/rewards')
@login_required
def rewards():
    txs = RewardTransaction.query.filter_by(user_id=current_user.id).order_by(RewardTransaction.created_at.desc()).all()
    coupons = [
        {'id': 1, 'title': '₹100 Diesel / Mandi Voucher', 'cost': 150, 'code': 'RURAL-DIESEL-100', 'desc': 'Get ₹100 off on machinery fuel or mandi transit.'},
        {'id': 2, 'title': '10% Off Tractor Spare Parts', 'cost': 100, 'code': 'TRACTOR-PARTS-10', 'desc': 'Valid at participating village repair centers.'},
        {'id': 3, 'title': 'Free Soil Testing Kit', 'cost': 200, 'code': 'SOIL-TEST-FREE', 'desc': 'Comprehensive NPK soil nutrient diagnostic pack.'},
        {'id': 4, 'title': '₹50 Mobile Recharge Coupon', 'cost': 80, 'code': 'AIRTEL-JIO-50', 'desc': 'Instant cashback voucher on talktime recharge.'}
    ]
    return render_template('verification/rewards.html', transactions=txs, coupons=coupons)

@verification.route('/rewards/redeem/<int:coupon_id>', methods=['POST'])
@login_required
def redeem_coupon(coupon_id):
    cost_map = {1: 150, 2: 100, 3: 200, 4: 80}
    cost = cost_map.get(coupon_id, 100)
    
    if (current_user.reward_points or 0) < cost:
        flash(f'Insufficient reward points. You need {cost} points to redeem this voucher.', 'danger')
        return redirect(url_for('verification.rewards'))
        
    award_reward_points(current_user.id, -cost, 'coupon_redemption', f'Redeemed Reward Voucher #{coupon_id}')
    db.session.commit()
    flash('Coupon redeemed successfully! Your discount code is active in your dashboard.', 'success')
    return redirect(url_for('verification.rewards'))

# ==================== FEATURE 13: Notifications Center ====================
@verification.route('/notifications')
@login_required
def notifications():
    user_notifs = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    # Mark all read
    for n in user_notifs:
        n.is_read = True
    db.session.commit()
    return render_template('verification/notifications.html', notifications=user_notifs)
