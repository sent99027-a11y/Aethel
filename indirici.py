import customtkinter as ctk
from tkinter import filedialog, messagebox
import yt_dlp
import os

def indir():
    url = url_entry.get()
    klasor = folder_path.get()
    
    if not url or not klasor:
        messagebox.showerror("Hata", "Lütfen hem linki hem de klasörü seçin!")
        return

        if format_choice == "MP3":
            ydl_opts = {
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '320',
                }],
                'outtmpl': f'{klasor}/%(title)s.%(ext)s',
                'noplaylist': False,
                'progress_hooks': [self.progress_hook],
                'quiet': True,
                'no_warnings': True,
            }
        else: # MP4
            ydl_opts = {
                'format': 'bestvideo+bestaudio/best',
                'merge_output_format': 'mp4',
                'outtmpl': f'{klasor}/%(title)s.%(ext)s',
                'noplaylist': False,
                'progress_hooks': [self.progress_hook],
                'quiet': True,
                'no_warnings': True,
            }

    try:
        status_label.config(text="İndirme başladı, lütfen bekleyin...", fg="blue")
        root.update()
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
            
        status_label.config(text="İşlem başarıyla tamamlandı!", fg="green")
        messagebox.showinfo("Başarılı", "Tüm liste MP3 olarak indirildi.")
    except Exception as e:
        status_label.config(text="Bir hata oluştu!", fg="red")
        messagebox.showerror("Hata", str(e))

def klasor_sec():
    selected_folder = filedialog.askdirectory()
    if selected_folder:
        folder_path.set(selected_folder)

# Arayüz Ayarları
root = tk.Tk()
root.title("Cortex MP3 Downloader")
root.geometry("500x300")

folder_path = tk.StringVar()

# Link Girişi
tk.Label(root, text="YouTube Playlist Linki:", font=("Arial", 10, "bold")).pack(pady=10)
url_entry = tk.Entry(root, width=50)
url_entry.pack(pady=5)

# Klasör Seçimi
tk.Button(root, text="İndirilecek Klasörü Seç", command=klasor_sec).pack(pady=10)
tk.Label(root, textvariable=folder_path, fg="gray").pack()

# İndirme Butonu
tk.Button(root, text="İNDİRMEYİ BAŞLAT", command=indir, bg="black", fg="white", height=2, width=20).pack(pady=20)

# Durum Bilgisi
status_label = tk.Label(root, text="")
status_label.pack()

root.mainloop()