from urllib.parse import urlparse
import os

from flask import Flask, session
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from sqlalchemy import create_engine, text
import cloudinary
from app.config import Config

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'info'
login_manager.login_message = 'Please log in to access this page.'

def create_app(config_class=Config):
    # Set instance_path to writable /tmp on serverless environments like Vercel/AWS Lambda
    instance_path = '/tmp/instance' if os.environ.get('VERCEL') or os.environ.get('AWS_EXECUTION_ENV') else None
    if instance_path:
        os.makedirs(instance_path, exist_ok=True)
        app = Flask(__name__, instance_path=instance_path)
    else:
        app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    # Ensure tables exist (helpful for SQLite or initial deploy)
    with app.app_context():
        try:
            from app import models  # noqa: F401
            db.create_all()
        except Exception as e:
            app.logger.warning(f"db.create_all() check: {e}")

    # Context processor for translations & notifications
    @app.context_processor
    def inject_helpers():
        from app.translations import get_text
        from flask_login import current_user
        from app.models import Notification
        
        lang = session.get('lang', 'en')
        unread_notifs_count = 0
        if current_user.is_authenticated:
            try:
                unread_notifs_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
            except Exception:
                unread_notifs_count = 0
        return {
            't': lambda key: get_text(key, lang),
            'current_lang': lang,
            'unread_notifs_count': unread_notifs_count
        }

    # Cloudinary setup
    if app.config.get('CLOUDINARY_URL'):
        parsed = urlparse(app.config['CLOUDINARY_URL'])
        if parsed.scheme == 'cloudinary' and parsed.hostname:
            cloudinary.config(
                cloud_name=parsed.hostname,
                api_key=parsed.username,
                api_secret=parsed.password,
            )

    # Blueprints
    from app.routes.main import main
    from app.routes.auth import auth
    from app.routes.scrap import scrap
    from app.routes.services import services
    from app.routes.barter import barter
    from app.routes.dashboards import dashboards
    from app.routes.admin import admin
    from app.routes.equipment import equipment
    from app.routes.jobs import jobs
    from app.routes.donations import donations
    from app.routes.verification import verification

    app.register_blueprint(main)
    app.register_blueprint(auth, url_prefix='/auth')
    app.register_blueprint(scrap, url_prefix='/scrap')
    app.register_blueprint(services, url_prefix='/services')
    app.register_blueprint(barter, url_prefix='/barter')
    app.register_blueprint(dashboards, url_prefix='/dashboard')
    app.register_blueprint(admin, url_prefix='/admin')
    app.register_blueprint(equipment, url_prefix='/equipment')
    app.register_blueprint(jobs, url_prefix='/jobs')
    app.register_blueprint(donations, url_prefix='/donations')
    app.register_blueprint(verification, url_prefix='/verification')

    # Error Handlers
    @app.errorhandler(404)
    def page_not_found(_e):
        from flask import render_template
        return render_template('main/404.html'), 404

    @app.errorhandler(500)
    def internal_server_error(_e):
        from flask import render_template
        return render_template('main/500.html'), 500

    @app.errorhandler(401)
    def unauthorized(_e):
        from flask import render_template
        return render_template('main/401.html'), 401

    return app
