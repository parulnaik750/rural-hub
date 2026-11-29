"""
Feature 16: Multilingual Dictionary (English & Hindi)
Structured and extensible for regional languages.
"""

TRANSLATIONS = {
    'en': {
        'brand_name': 'Rural Hub',
        'tagline': 'Smart Rural Digital Ecosystem',
        'nav_home': 'Home',
        'nav_scrap': 'Scrap Market',
        'nav_services': 'Services',
        'nav_barter': 'Barter',
        'nav_equipment': 'Equipment Rental',
        'nav_jobs': 'Local Jobs',
        'nav_donations': 'Donations',
        'nav_dealers': 'Nearby Dealers',
        'nav_impact': 'Eco Impact',
        'nav_dashboard': 'Dashboard',
        'nav_login': 'Login',
        'nav_register': 'Register',
        'nav_logout': 'Logout',
        'hero_title': 'Empowering Rural Communities Digitally',
        'hero_subtitle': 'AI-assisted scrap trading, agricultural equipment sharing, cashless barter, and local job opportunities across Indian villages.',
        'explore_services': 'Explore Services',
        'list_scrap': 'List Scrap',
        'rent_equipment': 'Rent Equipment',
        'voice_search': 'Voice Search (Hindi / English)',
        'ai_price_estimator': 'AI Price Estimator',
        'ai_detection': 'AI Scrap Detection',
        'smart_barter': 'Smart Barter Match',
        'verified_badge': 'Verified Partner',
        'reward_points': 'Reward Points',
        'recent_activity': 'Recent Activity',
        'footer_rights': 'All rights reserved. Built for rural progress.'
    },
    'hi': {
        'brand_name': 'रूरल हब (Rural Hub)',
        'tagline': 'स्मार्ट ग्रामीण डिजिटल इकोसिस्टम',
        'nav_home': 'होम',
        'nav_scrap': 'कबाड़ बाजार',
        'nav_services': 'सेवाएं',
        'nav_barter': 'अदला-बदली (Barter)',
        'nav_equipment': 'कृषि यंत्र किराया',
        'nav_jobs': 'रोजगार अवसर',
        'nav_donations': 'दान सहयोग',
        'nav_dealers': 'नजदीकी कबाड़ी',
        'nav_impact': 'पर्यावरण लाभ',
        'nav_dashboard': 'डैशबोर्ड',
        'nav_login': 'लॉग इन',
        'nav_register': 'नया खाता बनाएं',
        'nav_logout': 'लॉग आउट',
        'hero_title': 'ग्रामीण भारत को डिजिटल तकनीक से सशक्त बनाना',
        'hero_subtitle': 'कबाड़ का सही दाम, ट्रैक्टर व कृषि उपकरण किराया, वस्तु विनिमय और स्थानीय रोजगार — सब एक मंच पर।',
        'explore_services': 'सेवाएं देखें',
        'list_scrap': 'कबाड़ बेचें',
        'rent_equipment': 'उपकरण किराए पर लें',
        'voice_search': 'आवाज से खोजें (हिंदी / अंग्रेजी)',
        'ai_price_estimator': 'AI कबाड़ मूल्य अनुमान',
        'ai_detection': 'AI कबाड़ फोटो पहचान',
        'smart_barter': 'स्मार्ट विनिमय मैच',
        'verified_badge': 'सत्यापित भागीदार',
        'reward_points': 'रिवॉर्ड पॉइंट्स',
        'recent_activity': 'हाल की गतिविधियां',
        'footer_rights': 'सर्वाधिकार सुरक्षित। ग्रामीण उन्नति को समर्पित।'
    }
}

def get_text(key: str, lang: str = 'en') -> str:
    lang_dict = TRANSLATIONS.get(lang, TRANSLATIONS['en'])
    return lang_dict.get(key, TRANSLATIONS['en'].get(key, key))
