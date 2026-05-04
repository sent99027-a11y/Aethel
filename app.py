import os
import threading
import time
from flask import Flask, request, jsonify, render_template, make_response, send_file
from flask_cors import CORS
import shutil

from config import Config
from utils import validate_url, setup_logging
from core import i18n, dl_manager, social, logger

app = Flask(__name__)
app.config.from_object(Config)
CORS(app) # Tüm domainlerden gelen isteklere izin ver (GitHub Pages için gerekli)

@app.route('/')
def index():
    lang_code = request.args.get('lang') or request.cookies.get('lang') or \
                request.accept_languages.best_match(i18n.languages.keys()) or 'tr'
    lang_code = lang_code if lang_code in i18n.languages else 'tr'
    
    resp = make_response(render_template('index.html', 
                                       lang=i18n.get_content(lang_code), 
                                       lang_code=lang_code, 
                                       all_langs=i18n.get_meta(),
                                       ig=social.get_profile()))
    resp.set_cookie('lang', lang_code, max_age=31536000)
    return resp

@app.route('/api/download', methods=['POST'])
def api_download():
    data = request.json or {}
    url = data.get('url', '').strip()
    if not validate_url(url):
        return jsonify({'error': 'Geçersiz YouTube URL'}), 400
    
    task_id = dl_manager.start_task(url, data.get('format', 'MP3'))
    return jsonify({'task_id': task_id})

@app.route('/api/status/<task_id>')
def api_status(task_id):
    task = dl_manager.tasks.get(task_id)
    return jsonify(task) if task else (jsonify({'error': 'Not found'}), 404)

@app.route('/api/file/<task_id>')
def api_file(task_id):
    task = dl_manager.tasks.get(task_id)
    if not task or task.get('status') != 'completed':
        return jsonify({'error': 'Not ready'}), 400
    
    file_path = os.path.join(Config.DOWNLOAD_DIR, task_id, task['filename'])
    directory_path = os.path.join(Config.DOWNLOAD_DIR, task_id)
    
    if not os.path.exists(file_path):
        return jsonify({'error': 'File not found'}), 404

    def generate():
        try:
            with open(file_path, 'rb') as f:
                yield from f
        except Exception as e:
            logger.error(f"Error streaming file {task_id}: {e}")
        finally:
            try:
                if os.path.exists(directory_path):
                    shutil.rmtree(directory_path)
                if task_id in dl_manager.tasks:
                    del dl_manager.tasks[task_id]
            except Exception as e:
                logger.error(f"Cleanup Error: {e}")

    response = make_response(generate())
    response.headers['Content-Disposition'] = f'attachment; filename="{task["filename"]}"'
    response.headers['Content-Type'] = 'application/octet-stream'
    return response

def start_cleanup_worker():
    def worker():
        while True:
            time.sleep(Config.TASK_CLEANUP_INTERVAL)
            dl_manager.cleanup()
    threading.Thread(target=worker, daemon=True).start()

if __name__ == '__main__':
    Config.init_app(app)
    start_cleanup_worker()
    app.run(host=Config.HOST, port=Config.PORT)
