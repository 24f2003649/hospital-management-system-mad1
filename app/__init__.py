from flask import Flask, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)
    app.config.from_object('config.Config')

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'  # redirect if not logged in
    login_manager.init_app(app)

    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    with app.app_context():
        from . import models
        db.create_all()

        # seeding the first admin
        if not User.query.filter_by(role='admin').first():
            from werkzeug.security import generate_password_hash
            admin_user = User(
                email='admin@hospital.com',
                password_hash=generate_password_hash('admin123'),
                role='admin'
            )
            db.session.add(admin_user)
            db.session.commit()
            print("Admin user created!")

        # Import and register blueprints
        from .routes import main_bp
        app.register_blueprint(main_bp)

        from .auth import auth_bp
        app.register_blueprint(auth_bp)

        from .admin import admin_bp
        app.register_blueprint(admin_bp)

        from .doctor import doctor_bp
        app.register_blueprint(doctor_bp)

        from .patient import patient_bp
        app.register_blueprint(patient_bp)

    return app
