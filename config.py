import os

class Config:
    """Merkezi yapılandırma sınıfı."""
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    # Netlify/Serverless için /tmp kullan
    DOWNLOAD_DIR = "/tmp/downloads" if os.environ.get('NETLIFY') or os.environ.get('SERVERLESS') else os.path.join(BASE_DIR, "downloads")
    TRANSLATIONS_FILE = os.path.join(BASE_DIR, "translations", "languages.json")
    
    # Güvenlik ve Limitler
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max upload (gerekirse)
    TASK_CLEANUP_INTERVAL = 600  # 10 dakika
    TASK_EXPIRY_TIME = 3600  # 1 saat
    
    # Flask Ayarları
    DEBUG = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    PORT = int(os.environ.get('PORT', 8001))
    HOST = os.environ.get('HOST', '0.0.0.0')

    @staticmethod
    def init_app(app):
        os.makedirs(Config.DOWNLOAD_DIR, exist_ok=True)
