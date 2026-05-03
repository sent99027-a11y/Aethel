import unittest
import json
import os
import shutil
import time
from app import app, dl_manager, i18n
from config import Config

class AethelCoreTest(unittest.TestCase):
    """Sistematik birim ve entegrasyon testleri."""

    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()
        
        # Test ortamı hazırlığı
        if os.path.exists(Config.DOWNLOAD_DIR):
            shutil.rmtree(Config.DOWNLOAD_DIR)
        os.makedirs(Config.DOWNLOAD_DIR)

    def test_i18n_integrity(self):
        """Çeviri sisteminin bütünlüğünü test eder."""
        langs = i18n.languages
        self.assertIn('tr', langs)
        self.assertIn('en', langs)
        self.assertEqual(len(langs), 20)
        
        # Önbellek testi
        content = i18n.get_content('tr')
        self.assertEqual(content['brand'], 'Aethel')

    def test_api_download_validation(self):
        """API giriş doğrulama testleri."""
        # Geçersiz URL
        resp = self.client.post('/api/download', json={'url': 'invalid'})
        self.assertEqual(resp.status_code, 400)
        
        # Eksik veri
        resp = self.client.post('/api/download', json={})
        self.assertEqual(resp.status_code, 400)

    def test_api_workflow(self):
        """Uçtan uca API iş akışı testi (Mocking olmadan status kontrolü)."""
        # Not: Gerçek indirme yapmamak için sadece task oluşturma ve status sorgulama test edilir.
        resp = self.client.post('/api/download', json={
            'url': 'https://www.youtube.com/watch?v=aqz-KE-bpKQ', # Küçük bir video
            'format': 'MP3'
        })
        self.assertEqual(resp.status_code, 200)
        task_id = resp.get_json()['task_id']
        
        # Status kontrolü
        status_resp = self.client.get(f'/api/status/{task_id}')
        self.assertEqual(status_resp.status_code, 200)
        self.assertIn('status', status_resp.get_json())

    def test_cleanup_mechanism(self):
        """Eski görevlerin temizlenme mantığını test eder."""
        task_id = "test-task-id"
        dl_manager.tasks[task_id] = {'created_at': time.time() - 4000} # 1 saatten eski
        os.makedirs(os.path.join(Config.DOWNLOAD_DIR, task_id), exist_ok=True)
        
        dl_manager.cleanup()
        self.assertNotIn(task_id, dl_manager.tasks)
        self.assertFalse(os.path.exists(os.path.join(Config.DOWNLOAD_DIR, task_id)))

if __name__ == '__main__':
    unittest.main()
