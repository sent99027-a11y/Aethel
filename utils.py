import re
import logging
import shutil
import os
import time

def setup_logging():
    """Profesyonel loglama altyapısını kurar."""
    handlers = [logging.StreamHandler()]
    if not os.environ.get('NETLIFY') and not os.environ.get('SERVERLESS'):
        handlers.append(logging.FileHandler("app.log"))
        
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=handlers
    )
    return logging.getLogger("Aethel")

def validate_url(url):
    """URL formatını doğrular (SSRF ve geçersiz link koruması)."""
    if not url:
        return False
    # Sadece YouTube linklerini kabul eden daha sıkı bir regex eklenebilir
    youtube_regex = r'^(https?://)?(www\.)?(youtube\.com|youtu\.be)/.+$'
    return re.match(youtube_regex, url) is not None

def clean_filename(filename):
    """Dosya adındaki geçersiz karakterleri temizler."""
    return re.sub(r'[\\/*?:"<>|]', "", filename)

def get_task_dir(base_dir, task_id):
    """Görev için güvenli bir dizin yolu oluşturur."""
    return os.path.join(base_dir, str(task_id))
