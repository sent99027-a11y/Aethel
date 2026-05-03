import os
import threading
import uuid
import time
import json
import shutil
import re
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
import instaloader
import yt_dlp
from config import Config
from utils import setup_logging, validate_url

logger = setup_logging()

class SocialManager:
    """Instagram profil verilerini çeken ve önbelleğe alan yönetici."""
    def __init__(self, username):
        self.username = username
        self.loader = instaloader.Instaloader()
        self.cache_file = os.path.join(Config.BASE_DIR, "instagram_cache.json")
        self.data = self._load_cache()

    def _load_cache(self):
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r') as f:
                    cache = json.load(f)
                    if time.time() - cache.get('timestamp', 0) < 21600:
                        return cache.get('data')
            except: pass
        return None

    def get_profile(self):
        if not self.data:
            try:
                logger.info(f"Instagram: {self.username} verileri çekiliyor...")
                profile = instaloader.Profile.from_username(self.loader.context, self.username)
                self.data = {
                    "username": profile.username,
                    "full_name": profile.full_name,
                    "profile_pic": profile.profile_pic_url,
                    "bio": profile.biography,
                    "last_updated": time.time()
                }
                with open(self.cache_file, 'w') as f:
                    json.dump({"timestamp": time.time(), "data": self.data}, f)
            except Exception as e:
                logger.error(f"Instagram Hatası: {e}")
                return self._get_fallback_data()
        return self.data

    def _get_fallback_data(self):
        return {
            "username": self.username,
            "full_name": "Toprak Şen",
            "profile_pic": "/static/images/IMG_0251_instagram.webp",
            "bio": "Developer & Digital Creator",
            "is_fallback": True
        }

class TranslationManager:
    """Yüksek performanslı, bellek içi çeviri yöneticisi."""
    def __init__(self, filepath):
        self.filepath = filepath
        self.languages = {}
        self._load()

    def _load(self):
        try:
            with open(self.filepath, 'r', encoding='utf-8') as f:
                self.languages = json.load(f)
        except Exception as e:
            logger.error(f"I18n Yükleme Hatası: {e}")
            self.languages = {"en": {"name": "English", "flag": "🇺🇸", "brand": "Aethel"}}

    @lru_cache(maxsize=256)
    def get_content(self, lang_code):
        return self.languages.get(lang_code, self.languages.get('en'))

    def get_meta(self):
        return {code: {"name": data.get("name", code), "flag": data.get("flag", "🌐")} 
                for code, data in self.languages.items()}

class DownloadManager:
    """İndirme görevlerini ve yaşam döngüsünü yöneten merkezi sınıf."""
    def __init__(self, download_dir):
        self.download_dir = download_dir
        self.tasks = {}
        self.executor = ThreadPoolExecutor(max_workers=10)

    def cleanup(self):
        now = time.time()
        expired_ids = [tid for tid, t in self.tasks.items() 
                       if now - t['created_at'] > Config.TASK_EXPIRY_TIME]
        for tid in expired_ids:
            path = os.path.join(self.download_dir, tid)
            if os.path.exists(path):
                shutil.rmtree(path)
            if tid in self.tasks:
                del self.tasks[tid]

    def _progress_hook(self, d, task_id):
        if d['status'] == 'downloading':
            if task_id in self.tasks:
                self.tasks[task_id].update({
                    'status': 'downloading',
                    'percent': re.sub(r'\x1b\[[0-9;]*m', '', d.get('_percent_str', '0%')).strip(),
                    'speed': re.sub(r'\x1b\[[0-9;]*m', '', d.get('_speed_str', 'N/A')).strip(),
                    'eta': re.sub(r'\x1b\[[0-9;]*m', '', d.get('_eta_str', 'N/A')).strip()
                })
        elif d['status'] == 'finished':
            if task_id in self.tasks:
                self.tasks[task_id]['status'] = 'processing'

    def start_task(self, url, format_choice):
        task_id = str(uuid.uuid4())
        self.tasks[task_id] = {
            'status': 'starting', 'percent': '0%', 'speed': 'N/A', 
            'eta': 'N/A', 'created_at': time.time()
        }
        self.executor.submit(self._run_download, task_id, url, format_choice)
        return task_id

    def _run_download(self, task_id, url, format_choice):
        task_path = os.path.join(self.download_dir, task_id)
        os.makedirs(task_path, exist_ok=True)
        
        opts = {
            'outtmpl': f'{task_path}/%(title)s.%(ext)s',
            'quiet': True, 'no_warnings': True,
            'progress_hooks': [lambda d: self._progress_hook(d, task_id)]
        }
        
        if format_choice == "MP3":
            opts.update({'format': 'bestaudio/best', 'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '320'}]})
        else:
            opts.update({'format': 'bestvideo+bestaudio/best', 'merge_output_format': 'mp4'})

        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            files = [f for f in os.listdir(task_path) if not f.endswith(('.part', '.ytdl'))]
            if files:
                self.tasks[task_id].update({'status': 'completed', 'filename': files[0]})
            else:
                raise Exception("File not generated")
        except Exception as e:
            logger.error(f"Task {task_id} Error: {e}")
            if task_id in self.tasks:
                self.tasks[task_id].update({'status': 'error', 'error': str(e)})
