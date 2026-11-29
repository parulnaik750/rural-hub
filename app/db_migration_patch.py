import os
os.environ['DISABLE_SQLALCHEMY_CEXT'] = '1'
from app import create_app, db
from sqlalchemy import text

app = create_app()
with app.app_context():
    cols_to_add = [
        ('users', 'is_verified', 'BOOLEAN DEFAULT FALSE'),
        ('users', 'verification_badge', 'VARCHAR(50)'),
        ('users', 'village', 'VARCHAR(100)'),
        ('users', 'district', 'VARCHAR(100)'),
        ('users', 'pincode', 'VARCHAR(10)'),
        ('users', 'latitude', 'FLOAT'),
        ('users', 'longitude', 'FLOAT'),
        ('users', 'rating', 'FLOAT DEFAULT 5.0'),
        ('users', 'total_reviews', 'INTEGER DEFAULT 0'),
        ('users', 'reward_points', 'INTEGER DEFAULT 50'),
        ('scrap_items', 'weight_kg', 'FLOAT DEFAULT 1.0'),
        ('scrap_items', 'estimated_price', 'NUMERIC(10, 2)'),
        ('scrap_items', 'latitude', 'FLOAT'),
        ('scrap_items', 'longitude', 'FLOAT'),
        ('bids', 'note', 'VARCHAR(255)'),
        ('services', 'category', "VARCHAR(50) DEFAULT 'General'"),
        ('services', 'latitude', 'FLOAT'),
        ('services', 'longitude', 'FLOAT'),
        ('service_bookings', 'notes', 'TEXT'),
        ('barter_items', 'category', "VARCHAR(50) DEFAULT 'General'")
    ]
    for table, col, col_type in cols_to_add:
        try:
            db.session.execute(text(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {col} {col_type};"))
        except Exception as e:
            print(f"Col {table}.{col}: {e}")
    db.session.commit()
    print("Database columns successfully migrated!")
