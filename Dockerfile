# Base imaj olarak hafif bir Python 3.11 sürümü kullanıyoruz
FROM python:3.11-slim

# yt-dlp'nin video/ses dönüştürme işlemleri için FFmpeg'e ihtiyacı var
# FFmpeg'i sisteme kuruyoruz
RUN apt-get update && \
    apt-get install -y --no-install-recommends ffmpeg && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Çalışma dizinini ayarla
WORKDIR /app

# Bağımlılık listesini kopyala ve kur
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Uygulama kodlarını kopyala
COPY . .

# Gunicorn'un dinleyeceği port (Render vb. servisler genelde ortam değişkeni olarak verir, varsayılan 8000)
EXPOSE 8000

# İndirme klasörünün izinlerini ayarla (container içinde yazma yetkisi için)
RUN mkdir -p downloads && chmod 777 downloads

# Production sunucusu olarak Gunicorn'u başlat
# Worker sayısını 4, timeout süresini indirmeler uzun sürebileceği için yüksek tutuyoruz
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "4", "--timeout", "3600", "app:app"]
