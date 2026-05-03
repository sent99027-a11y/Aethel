import os
import threading
import uuid
import re
import logging
import shutil
import time
import json
from flask import Flask, request, jsonify, render_template, send_file
import yt_dlp

# Loglama yapılandırması
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("app.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# İndirilen dosyaların saklanacağı ana dizin
DOWNLOAD_DIR = os.path.abspath("downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# Görev durumlarını tutan bellek içi sözlük
tasks = {}

# Dil dosyalarını yükle
try:
    with open('translations/languages.json', 'r', encoding='utf-8') as f:
        LANGUAGES = json.load(f)
except Exception as e:
    logger.error(f"Dil dosyası yüklenemedi: {e}")
    LANGUAGES = {"en": {"brand": "Aethel"}}

def cleanup_old_tasks():
    while True:
        try:
            now = time.time()
            to_delete = []
            for task_id, task in tasks.items():
                if now - task.get('created_at', 0) > 3600:
                    to_delete.append(task_id)
            
            for task_id in to_delete:
                logger.info(f"Cleanup: Task {task_id}")
                task_path = os.path.join(DOWNLOAD_DIR, task_id)
                if os.path.exists(task_path):
                    shutil.rmtree(task_path)
                del tasks[task_id]
        except Exception as e:
            logger.error(f"Cleanup error: {e}")
        time.sleep(600)

cleanup_thread = threading.Thread(target=cleanup_old_tasks, daemon=True)
cleanup_thread.start()

def progress_hook(d, task_id):
    try:
        if d['status'] == 'downloading':
            tasks[task_id]['status'] = 'downloading'
            p_str = d.get('_percent_str', '0%')
            s_str = d.get('_speed_str', 'N/A')
            e_str = d.get('_eta_str', 'N/A')
            
            p_clean = re.sub(r'\x1b\[[0-9;]*m', '', p_str).strip()
            s_clean = re.sub(r'\x1b\[[0-9;]*m', '', s_str).strip()
            e_clean = re.sub(r'\x1b\[[0-9;]*m', '', e_str).strip()
            
            tasks[task_id]['percent'] = p_clean
            tasks[task_id]['speed'] = s_clean
            tasks[task_id]['eta'] = e_clean
        elif d['status'] == 'finished':
            tasks[task_id]['status'] = 'processing'
            tasks[task_id]['percent'] = '100%'
    except Exception as e:
        logger.error(f"Progress hook error ({task_id}): {e}")

def download_thread(task_id, url, format_choice):
    task_dir = os.path.join(DOWNLOAD_DIR, task_id)
    os.makedirs(task_dir, exist_ok=True)
    
    ydl_opts = {
        'outtmpl': f'{task_dir}/%(title)s.%(ext)s',
        'noplaylist': False,
        'quiet': True,
        'no_warnings': True,
        'progress_hooks': [lambda d: progress_hook(d, task_id)],
    }
    
    if format_choice == "MP3":
        ydl_opts.update({
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '320',
            }],
        })
    else:
        ydl_opts.update({
            'format': 'bestvideo+bestaudio/best',
            'merge_output_format': 'mp4',
        })
        
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        
        files = [f for f in os.listdir(task_dir) if not f.endswith('.part') and not f.endswith('.ytdl')]
        if files:
            tasks[task_id]['status'] = 'completed'
            tasks[task_id]['filename'] = files[0]
        else:
            raise Exception("File not found.")
    except Exception as e:
        logger.error(f"Download error ({task_id}): {str(e)}")
        tasks[task_id]['status'] = 'error'
        tasks[task_id]['error'] = str(e)

@app.route('/')
def index():
    # Tarayıcı dilini algıla veya varsayılan 'tr' kullan
    lang_code = request.accept_languages.best_match(LANGUAGES.keys()) or 'tr'
    return render_template('index.html', lang=LANGUAGES.get(lang_code, LANGUAGES['en']), lang_code=lang_code)

@app.route('/api/download', methods=['POST'])
def start_download():
    data = request.json
    url = data.get('url', '').strip()
    format_choice = data.get('format', 'MP3')
    
    if not url:
        return jsonify({'error': 'URL required'}), 400

    task_id = str(uuid.uuid4())
    tasks[task_id] = {
        'status': 'starting',
        'percent': '0%',
        'speed': 'N/A',
        'eta': 'N/A',
        'created_at': time.time()
    }
    
    thread = threading.Thread(target=download_thread, args=(task_id, url, format_choice))
    thread.daemon = True
    thread.start()
    
    return jsonify({'task_id': task_id})

@app.route('/api/status/<task_id>')
def get_status(task_id):
    task = tasks.get(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404
    return jsonify(task)

@app.route('/api/file/<task_id>')
def get_file(task_id):
    task = tasks.get(task_id)
    if not task or task.get('status') != 'completed':
        return jsonify({'error': 'Not ready'}), 400
    
    file_path = os.path.join(DOWNLOAD_DIR, task_id, task['filename'])
    return send_file(file_path, as_attachment=True)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000)
