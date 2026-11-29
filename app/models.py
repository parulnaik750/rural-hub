from datetime import datetime, timezone
import secrets
from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    mobile = db.Column(db.String(20), nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user') # user, dealer, service_provider, admin
    
    # Verification & Profile (Feature 9)
    is_verified = db.Column(db.Boolean, default=False)
    verification_badge = db.Column(db.String(50), nullable=True) # 'Govt ID Verified', 'Dealer Verified', etc.
    village = db.Column(db.String(100), nullable=True)
    district = db.Column(db.String(100), nullable=True)
    pincode = db.Column(db.String(10), nullable=True)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    rating = db.Column(db.Float, default=5.0)
    total_reviews = db.Column(db.Integer, default=0)
    
    # Rewards System (Feature 7)
    reward_points = db.Column(db.Integer, default=50) # 50 welcome points
    
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    scrap_items = db.relationship('ScrapItem', backref='owner', lazy=True, cascade="all, delete-orphan")
    bids = db.relationship('Bid', backref='bidder', lazy=True, cascade="all, delete-orphan")
    services = db.relationship('Service', backref='provider', lazy=True, cascade="all, delete-orphan")
    bookings = db.relationship('ServiceBooking', backref='customer', lazy=True, cascade="all, delete-orphan")
    barter_items = db.relationship('BarterItem', backref='owner', lazy=True, cascade="all, delete-orphan")
    
    # New relationships for 2.0 features
    rentals = db.relationship('EquipmentRental', backref='renter', lazy=True, cascade="all, delete-orphan")
    equipment_listings = db.relationship('Equipment', backref='owner', lazy=True, cascade="all, delete-orphan")
    donations = db.relationship('DonationItem', backref='donor', lazy=True, cascade="all, delete-orphan")
    donation_claims = db.relationship('DonationClaim', backref='recipient', lazy=True, cascade="all, delete-orphan")
    reward_transactions = db.relationship('RewardTransaction', backref='user', lazy=True, cascade="all, delete-orphan")
    notifications = db.relationship('Notification', backref='user', lazy=True, cascade="all, delete-orphan")
    job_listings = db.relationship('JobListing', backref='employer', lazy=True, cascade="all, delete-orphan")
    job_applications = db.relationship('JobApplication', backref='worker', lazy=True, cascade="all, delete-orphan")
    worker_profile = db.relationship('WorkerProfile', backref='user', uselist=False, cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class ScrapItem(db.Model):
    __tablename__ = 'scrap_items'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False) # Iron, Plastic, Aluminium, Copper, Paper, Cardboard, E-Waste
    description = db.Column(db.Text, nullable=False)
    quantity = db.Column(db.String(50), nullable=False) # e.g. "50 kg"
    weight_kg = db.Column(db.Float, default=1.0) # Numerical for AI estimator
    estimated_price = db.Column(db.Numeric(10, 2), nullable=True) # AI estimate
    location = db.Column(db.String(150), nullable=False)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    image_url = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(20), default='active') # active, sold, closed
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    bids = db.relationship('Bid', backref='scrap_item', lazy=True, cascade="all, delete-orphan")
    pickups = db.relationship('PickupRequest', backref='scrap_item', lazy=True, cascade="all, delete-orphan")


class Bid(db.Model):
    __tablename__ = 'bids'
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('scrap_items.id'), nullable=False, index=True)
    dealer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    bid_amount = db.Column(db.Numeric(10, 2), nullable=False)
    note = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(20), default='pending') # pending, accepted, rejected
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class Service(db.Model):
    __tablename__ = 'services'
    id = db.Column(db.Integer, primary_key=True)
    provider_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    service_name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), default='General') # Tractor Repair, Plumbing, Electrical, Carpentry
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    location = db.Column(db.String(150), nullable=False)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    availability = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), default='active')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    bookings = db.relationship('ServiceBooking', backref='service', lazy=True, cascade="all, delete-orphan")


class ServiceBooking(db.Model):
    __tablename__ = 'service_bookings'
    id = db.Column(db.Integer, primary_key=True)
    service_id = db.Column(db.Integer, db.ForeignKey('services.id'), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    booking_date = db.Column(db.DateTime, nullable=False)
    notes = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='pending') # pending, accepted, rejected, completed, cancelled
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class BarterItem(db.Model):
    __tablename__ = 'barter_items'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), default='General') # Tools, Seeds, Equipment, Household
    description = db.Column(db.Text, nullable=False)
    desired_item = db.Column(db.String(150), nullable=False)
    location = db.Column(db.String(150), nullable=False)
    image_url = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(20), default='active') # active, completed, closed
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    offers_received = db.relationship('BarterOffer', foreign_keys='BarterOffer.target_item_id', backref='target_item', lazy=True, cascade="all, delete-orphan")
    offers_made = db.relationship('BarterOffer', foreign_keys='BarterOffer.offered_item_id', backref='offered_item', lazy=True, cascade="all, delete-orphan")


class BarterOffer(db.Model):
    __tablename__ = 'barter_offers'
    id = db.Column(db.Integer, primary_key=True)
    target_item_id = db.Column(db.Integer, db.ForeignKey('barter_items.id'), nullable=False, index=True)
    offered_item_id = db.Column(db.Integer, db.ForeignKey('barter_items.id'), nullable=False, index=True)
    proposer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    status = db.Column(db.String(20), default='pending') # pending, accepted, rejected, completed
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class Equipment(db.Model):
    __tablename__ = 'equipment'
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False) # e.g. Mahindra 575 DI Tractor
    category = db.Column(db.String(50), nullable=False) # Tractor, Rotavator, Water Pump, Harvester, Cultivator, Sprayer
    description = db.Column(db.Text, nullable=False)
    rental_rate = db.Column(db.Numeric(10, 2), nullable=False) # e.g. 500
    rate_unit = db.Column(db.String(20), default='hour') # hour, day, acre
    location = db.Column(db.String(150), nullable=False)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    image_url = db.Column(db.String(255), nullable=True)
    is_available = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    rentals = db.relationship('EquipmentRental', backref='equipment', lazy=True, cascade="all, delete-orphan")


class EquipmentRental(db.Model):
    __tablename__ = 'equipment_rentals'
    id = db.Column(db.Integer, primary_key=True)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'), nullable=False, index=True)
    renter_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    start_date = db.Column(db.DateTime, nullable=False)
    end_date = db.Column(db.DateTime, nullable=False)
    total_hours_or_days = db.Column(db.Float, default=1.0)
    estimated_amount = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(20), default='pending') # pending, approved, rejected, in_use, completed, cancelled
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class WorkerProfile(db.Model):
    __tablename__ = 'worker_profiles'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    skill_category = db.Column(db.String(100), nullable=False) # Electrician, Plumber, Carpenter, Driver, Farm Worker, Painter
    experience_years = db.Column(db.Integer, default=1)
    daily_wage = db.Column(db.Numeric(10, 2), nullable=True)
    location = db.Column(db.String(150), nullable=False)
    bio = db.Column(db.Text, nullable=True)
    is_available = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class JobListing(db.Model):
    __tablename__ = 'job_listings'
    id = db.Column(db.Integer, primary_key=True)
    employer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    wage = db.Column(db.Numeric(10, 2), nullable=False)
    wage_type = db.Column(db.String(20), default='day') # day, job, month
    location = db.Column(db.String(150), nullable=False)
    contact_phone = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), default='open') # open, filled, closed
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    applications = db.relationship('JobApplication', backref='job', lazy=True, cascade="all, delete-orphan")


class JobApplication(db.Model):
    __tablename__ = 'job_applications'
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey('job_listings.id'), nullable=False, index=True)
    worker_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    message = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='applied') # applied, shortlisted, accepted, rejected
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class DonationItem(db.Model):
    __tablename__ = 'donation_items'
    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False) # Clothes, Books, Furniture, Farming Tools, Electronics
    condition = db.Column(db.String(50), default='Good') # Like New, Good, Usable
    description = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(150), nullable=False)
    image_url = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(20), default='available') # available, claimed, completed
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    claims = db.relationship('DonationClaim', backref='donation', lazy=True, cascade="all, delete-orphan")


class DonationClaim(db.Model):
    __tablename__ = 'donation_claims'
    id = db.Column(db.Integer, primary_key=True)
    donation_id = db.Column(db.Integer, db.ForeignKey('donation_items.id'), nullable=False, index=True)
    recipient_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    reason = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='requested') # requested, approved, delivered, rejected
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class PickupRequest(db.Model):
    __tablename__ = 'pickup_requests'
    id = db.Column(db.Integer, primary_key=True)
    scrap_item_id = db.Column(db.Integer, db.ForeignKey('scrap_items.id'), nullable=False, index=True)
    dealer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    scheduled_date = db.Column(db.DateTime, nullable=False)
    pickup_address = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(30), default='Requested') # Requested, Accepted, Pickup Scheduled, Picked Up, Completed, Cancelled
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    dealer = db.relationship('User', foreign_keys=[dealer_id])
    customer = db.relationship('User', foreign_keys=[customer_id])


class RewardTransaction(db.Model):
    __tablename__ = 'reward_transactions'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    points = db.Column(db.Integer, nullable=False) # +20, -50
    transaction_type = db.Column(db.String(50), nullable=False) # scrap_sold, barter_completed, service_booking, coupon_redemption, welcome_bonus
    description = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class Notification(db.Model):
    __tablename__ = 'notifications'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    message = db.Column(db.Text, nullable=False)
    link = db.Column(db.String(200), nullable=True)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class TransactionVerification(db.Model):
    __tablename__ = 'transaction_verifications'
    id = db.Column(db.Integer, primary_key=True)
    token = db.Column(db.String(64), unique=True, nullable=False, default=lambda: secrets.token_hex(16), index=True)
    transaction_type = db.Column(db.String(50), nullable=False) # scrap_deal, rental, service, donation, barter
    reference_id = db.Column(db.Integer, nullable=False)
    initiator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    counterparty_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    status = db.Column(db.String(20), default='verified') # generated, verified, expired
    verified_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class Feedback(db.Model):
    __tablename__ = 'feedback'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    target_type = db.Column(db.String(50), nullable=False) # 'service', 'user', 'scrap', 'dealer'
    target_id = db.Column(db.Integer, nullable=False)
    rating = db.Column(db.Integer, nullable=False) # 1 to 5
    comment = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    user = db.relationship('User', foreign_keys=[user_id])
