#!/usr/bin/env python
"""
Database initialization script for Docker container
Creates tables - users must create their own accounts
"""
from app import app, db

with app.app_context():
    # Drop all tables and recreate (for schema updates)
    # WARNING: This will delete all data!
    db.drop_all()
    db.create_all()
    print("Database initialized with new schema")
    print("No default users created - use /signup to create your first account")
