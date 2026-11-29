from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for, session
from flask_login import login_required, current_user
from app.models import User, ScrapItem, Service, BarterItem, Equipment, DonationItem, JobListing
from app.services_helper import (
    estimate_scrap_price, 
    detect_scrap_category_from_image, 
    compute_environmental_impact,
    calculate_distance_km
)
from app.translations import get_text
import re

main = Blueprint('main', __name__)

@main.route('/set-language/<lang>')
def set_language(lang):
    if lang in ['en', 'hi']:
        session['lang'] = lang
    return redirect(request.referrer or url_for('main.index'))

@main.route('/')
def index():
    recent_scraps = ScrapItem.query.filter_by(status='active').order_by(ScrapItem.created_at.desc()).limit(3).all()
    recent_equipment = Equipment.query.filter_by(is_available=True).order_by(Equipment.created_at.desc()).limit(3).all()
    recent_services = Service.query.filter_by(status='active').order_by(Service.created_at.desc()).limit(3).all()
    impact = compute_environmental_impact()
    return render_template(
        'main/index.html',
        recent_scraps=recent_scraps,
        recent_equipment=recent_equipment,
        recent_services=recent_services,
        impact=impact
    )

@main.route('/about')
def about():
    return render_template('main/about.html')

@main.route('/mandi')
def mandi():
    prices = [
        {'crop': 'Wheat (गेहूं)', 'variety': 'Lokwan', 'min_price': 2180, 'max_price': 2450, 'modal': 2320, 'market': 'Indore'},
        {'crop': 'Soyabean (सोयाबीन)', 'variety': 'Yellow', 'min_price': 4600, 'max_price': 4950, 'modal': 4780, 'market': 'Ujjain'},
        {'crop': 'Gram (चना)', 'variety': 'Desi', 'min_price': 5800, 'max_price': 6300, 'modal': 6100, 'market': 'Bhopal'},
        {'crop': 'Maize (मक्का)', 'variety': 'Hybrid', 'min_price': 1850, 'max_price': 2150, 'modal': 2020, 'market': 'Chhindwara'},
        {'crop': 'Mustard (सरसों)', 'variety': 'Black', 'min_price': 5300, 'max_price': 5700, 'modal': 5480, 'market': 'Morena'},
        {'crop': 'Cotton (कपास)', 'variety': 'Medium Staple', 'min_price': 6900, 'max_price': 7400, 'modal': 7150, 'market': 'Khargone'},
        {'crop': 'Onion (प्याज)', 'variety': 'Nasik Red', 'min_price': 1600, 'max_price': 2300, 'modal': 1950, 'market': 'Khandwa'}
    ]
    return render_template('main/mandi.html', prices=prices)

@main.route('/weather')
def weather():
    forecast = [
        {'day': 'Today (आज)', 'temp_max': 31, 'temp_min': 21, 'condition': 'Sunny & Clear', 'icon': '☀️', 'humidity': '48%', 'wind': '12 km/h'},
        {'day': 'Tomorrow (कल)', 'temp_max': 32, 'temp_min': 22, 'condition': 'Partly Cloudy', 'icon': '⛅', 'humidity': '52%', 'wind': '14 km/h'},
        {'day': 'Wednesday', 'temp_max': 29, 'temp_min': 20, 'condition': 'Light Showers', 'icon': '🌦️', 'humidity': '70%', 'wind': '18 km/h'},
        {'day': 'Thursday', 'temp_max': 28, 'temp_min': 19, 'condition': 'Thunderstorms', 'icon': '⛈️', 'humidity': '78%', 'wind': '22 km/h'},
        {'day': 'Friday', 'temp_max': 30, 'temp_min': 19, 'condition': 'Pleasant Breeze', 'icon': '🌤️', 'humidity': '55%', 'wind': '10 km/h'}
    ]
    return render_template('main/weather.html', forecast=forecast)

@main.route('/forum')
def forum():
    posts = [
        {'title': 'Best solar water pump subsidy in MP/UP for 2026', 'author': 'Ramesh Patidar', 'replies': 24, 'time': '1 hour ago', 'badge': 'Subsidy'},
        {'title': 'How to control fall armyworm in late-sown maize?', 'author': 'Dr. S. K. Verma', 'replies': 38, 'time': '4 hours ago', 'badge': 'Advisory'},
        {'title': 'Shared rotavator available in Dhar / Badnawar belt', 'author': 'Suresh Dhakad', 'replies': 7, 'time': '1 day ago', 'badge': 'Equipment'},
        {'title': 'Copper wire and scrap motor scrap dealers list', 'author': 'Dinesh Kumar', 'replies': 19, 'time': '2 days ago', 'badge': 'Scrap'}
    ]
    return render_template('main/forum.html', posts=posts)

# ==================== FEATURE 1: AI Scrap Price Estimator ====================
@main.route('/ai-price-estimator', methods=['GET', 'POST'])
def ai_price_estimator():
    result = None
    category = 'Iron'
    weight = 25.0
    if request.method == 'POST':
        category = request.form.get('category', 'Iron')
        try:
            weight = float(request.form.get('weight', 25.0))
        except ValueError:
            weight = 10.0
        result = estimate_scrap_price(category, weight)
    else:
        # Default preview calculation
        result = estimate_scrap_price('Iron', 25.0)
    return render_template('main/ai_price_estimator.html', result=result, category=category, weight=weight)

@main.route('/api/estimate-scrap', methods=['POST'])
def api_estimate_scrap():
    data = request.get_json() or {}
    category = data.get('category', 'Iron')
    weight = float(data.get('weight', 1.0))
    estimation = estimate_scrap_price(category, weight)
    return jsonify({'success': True, 'data': estimation})

# ==================== FEATURE 2: AI Image Scrap Detection ====================
@main.route('/ai-scrap-detection')
def ai_scrap_detection():
    return render_template('main/ai_scrap_detection.html')

@main.route('/api/detect-scrap-image', methods=['POST'])
def api_detect_scrap():
    # Supports either file name or uploaded image analysis
    image = request.files.get('image')
    filename = image.filename if image else (request.form.get('filename') or '')
    result = detect_scrap_category_from_image(filename)
    # Estimate sample value for 10 kg
    estimation = estimate_scrap_price(result['category'], 10.0)
    result['price_estimate_10kg'] = estimation['estimated_price']
    return jsonify({'success': True, 'detection': result})

# ==================== FEATURE 3: Nearby Scrap Dealer Finder ====================
@main.route('/nearby-dealers')
def nearby_dealers():
    query_loc = request.args.get('location', '').strip()
    dealers = User.query.filter_by(role='dealer').all()
    
    # Coordinates of some benchmark rural towns in India for distance calc
    town_coords = {
        'indore': (22.7196, 75.8577),
        'ujjain': (23.1765, 75.7885),
        'bhopal': (23.2599, 77.4126),
        'dhar': (22.5978, 75.3023),
        'dewas': (22.9676, 76.0534),
        'ratlam': (23.3315, 75.0367)
    }
    
    dealer_list = []
    for d in dealers:
        dealer_dict = {
            'id': d.id,
            'name': d.name,
            'mobile': d.mobile,
            'location': d.village or d.district or 'Madhya Pradesh Central',
            'is_verified': d.is_verified,
            'rating': d.rating or 4.8,
            'reviews': d.total_reviews or 14,
            'categories': ['Iron', 'Plastic', 'Aluminium', 'Copper', 'E-Waste'],
            'lat': d.latitude or 22.72,
            'lon': d.longitude or 75.86,
            'distance_km': None
        }
        if query_loc.lower() in town_coords:
            c_lat, c_lon = town_coords[query_loc.lower()]
            dealer_dict['distance_km'] = calculate_distance_km(c_lat, c_lon, dealer_dict['lat'], dealer_dict['lon'])
        dealer_list.append(dealer_dict)
        
    return render_template('main/nearby_dealers.html', dealers=dealer_list, search_loc=query_loc)

# ==================== FEATURE 12: Environmental Impact Dashboard ====================
@main.route('/environmental-impact')
def environmental_impact():
    impact = compute_environmental_impact()
    return render_template('main/environmental_impact.html', impact=impact)

# ==================== FEATURE 8: Voice Search API ====================
@main.route('/api/voice-search', methods=['POST'])
def voice_search_api():
    """
    Feature 8: Voice query interpreter for Hindi and English.
    Translates colloquial speech phrases to relevant catalog routes.
    """
    data = request.get_json() or {}
    transcript = (data.get('query') or '').strip().lower()
    
    redirect_url = url_for('scrap.index')
    category_match = 'General'
    
    if any(k in transcript for k in ['tractor', 'rotavator', 'pump', 'equipment', 'kiraya', 'kisan', 'kheti']):
        redirect_url = url_for('equipment.index')
        category_match = 'Equipment'
    elif any(k in transcript for k in ['repair', 'plumb', 'electric', 'mistri', 'service', 'sewa']):
        redirect_url = url_for('services.index')
        category_match = 'Services'
    elif any(k in transcript for k in ['barter', 'badle', 'adla badli', 'exchange']):
        redirect_url = url_for('barter.index')
        category_match = 'Barter'
    elif any(k in transcript for k in ['job', 'kaam', 'rojgar', 'mazdoor', 'kam']):
        redirect_url = url_for('jobs.index')
        category_match = 'Jobs'
    elif any(k in transcript for k in ['daan', 'donate', 'donation', 'kapda', 'kitab']):
        redirect_url = url_for('donations.index')
        category_match = 'Donations'
    elif any(k in transcript for k in ['dealer', 'kabadi', 'kabadiwala', 'dukaan']):
        redirect_url = url_for('main.nearby_dealers')
        category_match = 'Dealers'
    elif any(k in transcript for k in ['kabaad', 'scrap', 'loha', 'plastic', 'bhaav', 'rate']):
        redirect_url = url_for('scrap.index')
        category_match = 'Scrap'
        
    return jsonify({
        'success': True,
        'query': transcript,
        'category_match': category_match,
        'redirect_url': redirect_url
    })

# ==================== RURAL HUB AI ASSISTANT API ====================
@main.route('/api/assistant', methods=['POST'])
def assistant_api():
    """
    Dedicated Rural Hub AI Assistant that only answers questions about Rural Hub features.
    """
    data = request.get_json() or {}
    message = (data.get('message') or '').strip()
    if not message:
        return jsonify({'reply': 'Namaste! Main Rural Hub Assistant hoon. Aap platform ke kisi bhi feature ke bare me pooch sakte hain.'})

    query = message.lower()
    
    # 1. Scrap Market & Selling Scrap
    if any(k in query for k in ['scrap', 'kabad', 'loha', 'plastic', 'sell', 'bech', 'bhaav', 'rate', 'price', 'estimate']):
        reply = (
            "**🌾 Scrap Marketplace:**\n"
            "- Aap apne ghar ya khet ka kabaad jaise Loha, Plastic, Paper list kar sakte hain.\n"
            "- Dealers uspar direct online Bidding (boli) lagate hain.\n"
            "- AI Price Estimator se aap market rate aur bachat ka pata laga sakte hain.\n"
            "👉 Menu me **Scrap Market** par click karein ya **+ List Scrap Item** karein."
        )
    # 2. Equipment Rental
    elif any(k in query for k in ['tractor', 'equipment', 'machine', 'harvester', 'rotavator', 'rent', 'kiraya', 'kheti']):
        reply = (
            "**🚜 Farm Equipment Sharing:**\n"
            "- Tractor, rotavator, thresher, harvester jaise agricultural machinery kiraye par le sakte hain ya apni machine kiraye par de sakte hain.\n"
            "- Hourly ya daily rate par booking hoti hai.\n"
            "👉 Menu me **Equipment Rental** section dekhein."
        )
    # 3. Barter Exchange
    elif any(k in query for k in ['barter', 'exchange', 'adla', 'badli', 'badle', 'cashless', 'bina paise']):
        reply = (
            "**🤝 Cashless Barter System:**\n"
            "- Bina paise ke anaj, beej, khet ke aukaar ya domestic cheezon ki aapas me adla-badli kar sakte hain.\n"
            "- AI aapke item ke hisab se matching exchanges suggest karta hai.\n"
            "👉 Menu me **Barter** tab par visit karein."
        )
    # 4. Local Jobs / Workers
    elif any(k in query for k in ['job', 'kaam', 'rojgar', 'mazdoor', 'worker', 'hire', 'vacancy']):
        reply = (
            "**👷 Local Jobs & Workers:**\n"
            "- Fasal katai, mistri, driver, carpenter ya khet me kaam ke liye workers dhoondh sakte hain.\n"
            "- Gramin yuva aur mazdoor apne liye rojgar/jobs apply kar sakte hain.\n"
            "👉 Top bar me **Local Jobs** par click karein."
        )
    # 5. Services (Electrician, Plumber, Mechanic)
    elif any(k in query for k in ['service', 'mistri', 'electrician', 'plumber', 'mechanic', 'motor', 'pump', 'repair']):
        reply = (
            "**🛠️ Rural Services:**\n"
            "- Borewell motor repair, tractor mechanics, plumbing, aur solar panel servicing ke liye local skilled professionals ko book karein.\n"
            "👉 Menu me **Services** tab par jayein."
        )
    # 6. Donations
    elif any(k in query for k in ['donation', 'daan', 'kapda', 'kitab', 'book', 'clothes', 'free']):
        reply = (
            "**🎁 Rural Donations:**\n"
            "- Bachho ki kitabein, purane kapde, ya useful saaman zarooratmand gramin parivaron ko daan karein ya claim karein.\n"
            "👉 Menu me **Donations** par jayein."
        )
    # 7. Reward Points / Verification
    elif any(k in query for k in ['reward', 'points', 'coins', 'qr', 'verify', 'verification', 'score']):
        reply = (
            "**⭐ Reward Points & QR Verification:**\n"
            "- Scrap bechne, recycle karne aur barter complete karne par Reward Points milte hain.\n"
            "- Safe transaction ke liye QR code verification system diya gaya hai."
        )
    # 8. Mandi Rates & Weather
    elif any(k in query for k in ['mandi', 'fasal', 'weather', 'mausam', 'baarish', 'rain', 'temperature']):
        reply = (
            "**🌾 Mandi Rates & Weather:**\n"
            "- Footer me **Mandi Crop Rates** se Gehu, Chana, Soyabean ke taza mandi bhaav dekhein.\n"
            "- **Weather Forecast** se aane wale dino ki baarish aur mausam ki jankari lein."
        )
    # 9. General Greeting & Features overview
    elif any(k in query for k in ['hello', 'hi', 'namaste', 'hey', 'kya hai', 'help', 'madad', 'feature', 'features', 'batao', 'kya kya', 'options', 'kya kar sakte']):
        reply = (
            "Namaste! 🙏 **Rural Hub** ek digital gramin manch hai jisme ye mukhya suvidhayein hain:\n\n"
            "1. 🌾 **Scrap Market:** Kabaad (Loha, Plastic) bechein aur achhe daam paayein.\n"
            "2. 🚜 **Equipment Rental:** Tractor, harvester, rotavator kiraye par lein ya dein.\n"
            "3. 🤝 **Barter Exchange:** Bina paise ke anaj, beej aur saaman ki adla-badli karein.\n"
            "4. 👷 **Local Jobs:** Khet aur gaon me kaam/rojgar dhoondhein ya workers hire karein.\n"
            "5. 🛠️ **Rural Services:** Mistri, electrician, borewell mechanic book karein.\n"
            "6. 🎁 **Donations:** Zarooratmand logon ko kapde aur kitabein daan karein.\n"
            "7. 📊 **Mandi & Weather:** Taza mandi bhaav aur mausam ki jankari paayein.\n\n"
            "Aap inme se kisi bhi vishay par vistar se pooch sakte hain!"
        )
    # Out of scope guardrail
    else:
        reply = (
            "Kshama karein, main sirf **Rural Hub Platform** (Scrap, Tractor Rental, Barter, Local Jobs, Services aur Mandi) ke baare me jankari de sakta hoon.\n\n"
            "Aap mujhse Rural Hub ke kisi bhi feature ke baare me pooch sakte hain! 🙏"
        )

    return jsonify({'reply': reply})
