#!/usr/bin/env python
"""
Quick database recreation script (non-interactive)
"""
import os
from app import app, db

with app.app_context():
    print("Recreating database with updated schema...")
    
    # Drop all tables first
    db.drop_all()
    print("✅ Dropped old tables")
    
    # Create new tables
    db.create_all()
    print("✅ Created new tables with user_id columns")
    
    print()
    print("Database ready!")
    print("📝 No default users created for security")
    print("👉 Go to /signup to create your first account")
    print("🔐 All scans will be associated with your user account")
