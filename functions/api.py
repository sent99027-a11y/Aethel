import sys
import os

# Add the project root to the path so we can import app and core
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from config import Config
import serverless_wsgi

# Initialize app
Config.init_app(app)

def handler(event, context):
    return serverless_wsgi.handle_request(app, event, context)
