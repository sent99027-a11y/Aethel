import unittest
import json
import os
import shutil
from app import app, DOWNLOAD_DIR

class CortexDownloaderTest(unittest.TestCase):
    def setUp(self):
        # Test istemcisini yapılandır
        self.app = app.test_client()
        self.app.testing = True
        
        # Testler için temiz bir download dizini sağla
        if os.path.exists(DOWNLOAD_DIR):
            shutil.rmtree(DOWNLOAD_DIR)
        os.makedirs(DOWNLOAD_DIR)

    def test_index_page(self):
        """Ana sayfanın yüklendiğini test et."""
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)

    def test_download_api_invalid_url(self):
        """Geçersiz URL durumunda API'nin hata verdiğini test et."""
        payload = {'url': 'invalid-url', 'format': 'MP3'}
        response = self.app.post('/api/download', 
                                 data=json.dumps(payload),
                                 content_type='application/json')
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 400)
        self.assertIn('error', data)

    def test_download_api_missing_url(self):
        """URL eksik olduğunda API'nin hata verdiğini test et."""
        payload = {'format': 'MP3'}
        response = self.app.post('/api/download', 
                                 data=json.dumps(payload),
                                 content_type='application/json')
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 400)

    def test_status_api_not_found(self):
        """Olmayan bir task_id sorgulandığında 404 döndüğünü test et."""
        response = self.app.get('/api/status/non-existent-id')
        self.assertEqual(response.status_code, 404)

    def test_file_api_not_ready(self):
        """Hazır olmayan dosya için hata döndüğünü test et."""
        response = self.app.get('/api/file/some-id')
        self.assertEqual(response.status_code, 400)

if __name__ == '__main__':
    unittest.main()
