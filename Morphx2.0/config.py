import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your_default_secret_key'
    SUPABASE_URL = os.environ.get('SUPABASE_URL')
    SUPABASE_KEY = os.environ.get('SUPABASE_KEY')
    ADMIN_EMAILS = os.environ.get('ADMIN_EMAILS', 'admin@example.com').split(',')
    ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', 'admin123')



class Config:
    SECRET_KEY = "PASSWORD"
    SUPABASE_URL = "https://qimkyrkadghszsxbiaqz.supabase.co"
    SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InFpbWt5cmthZGdoc3pzeGJpYXF6Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTgwODQwNzQsImV4cCI6MjA3MzY2MDA3NH0.sAHjhReMJVqA8R0_qmByoN1tGzJ2OtCVLgjZMN_-Nos"
