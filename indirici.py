import customtkinter as ctk
from tkinter import filedialog, messagebox
import yt_dlp
import os
import threading
import re
from typing import Optional

# Konfigürasyon
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("green")

class AethelDesktop(ctk.CTk):
    """Aethel Masaüstü Sürümü - Maksimum Performans ve Modern UI."""
    
    def __init__(self):
        super().__init__()

        self.title("Aethel Media Downloader")
        self.geometry("750x550")
        self.minsize(700, 500)
        
        self.setup_ui()
        self.download_dir = os.path.expanduser("~/Downloads")

    def setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Ana Kart
        self.main_frame = ctk.CTkFrame(self, corner_radius=20, fg_color="#050a06")
        self.main_frame.grid(row=0, column=0, padx=30, pady=30, sticky="nsew")
        self.main_frame.grid_columnconfigure(0, weight=1)

        # Başlık
        self.title_lbl = ctk.CTkLabel(self.main_frame, text="Aethel", font=ctk.CTkFont(size=32, weight="bold"), text_color="#10b981")
        self.title_lbl.pack(pady=(30, 5))
        
        self.sub_lbl = ctk.CTkLabel(self.main_frame, text="Doğanın Sessiz Gücüyle İndirin", font=ctk.CTkFont(size=14), text_color="gray")
        self.sub_lbl.pack(pady=(0, 30))

        # URL Girişi
        self.url_entry = ctk.CTkEntry(self.main_frame, placeholder_text="YouTube Bağlantısını Buraya Bırakın...", 
                                     height=50, width=500, corner_radius=12, fg_color="#0a1a0d", border_color="#1a3a1d")
        self.url_entry.pack(pady=10)

        # Format ve Konum
        self.opt_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.opt_frame.pack(pady=20)
        
        self.fmt_var = ctk.StringVar(value="MP3")
        self.fmt_btn = ctk.CTkSegmentedButton(self.opt_frame, values=["MP3", "MP4"], variable=self.fmt_var, height=40, width=200)
        self.fmt_btn.pack(side="left", padx=10)
        
        self.folder_btn = ctk.CTkButton(self.opt_frame, text="📁 Klasör Seç", command=self.select_folder, height=40, fg_color="#1a3a1d", hover_color="#2d5a27")
        self.folder_btn.pack(side="left", padx=10)

        # Progress
        self.prog_bar = ctk.CTkProgressBar(self.main_frame, width=500, height=12, corner_radius=6)
        self.prog_bar.pack(pady=(30, 10))
        self.prog_bar.set(0)
        
        self.status_lbl = ctk.CTkLabel(self.main_frame, text="Hazır", font=ctk.CTkFont(size=12, slant="italic"), text_color="gray")
        self.status_lbl.pack()

        # Başlat
        self.start_btn = ctk.CTkButton(self.main_frame, text="FİLİZLENDİRMEYİ BAŞLAT", command=self.start_download, 
                                      height=60, width=300, font=ctk.CTkFont(size=16, weight="bold"))
        self.start_btn.pack(pady=40)

    def select_folder(self):
        path = filedialog.askdirectory()
        if path: self.download_dir = path

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            p_str = re.sub(r'\x1b\[[0-9;]*m', '', d.get('_percent_str', '0%')).strip()
            try:
                p_float = float(p_str.replace('%', '')) / 100.0
                self.after(0, self.prog_bar.set, p_float)
                self.after(0, self.status_lbl.configure, text=f"İndiriliyor: {p_str} | Hız: {d.get('_speed_str', 'N/A')}")
            except: pass
        elif d['status'] == 'finished':
            self.after(0, self.status_lbl.configure, text="Dönüştürülüyor...")

    def start_download(self):
        url = self.url_entry.get().strip()
        if not url: return messagebox.showerror("Hata", "URL gerekli!")
        
        self.start_btn.configure(state="disabled", text="BÜYÜYOR...")
        threading.Thread(target=self.run_dl, args=(url, self.fmt_var.get()), daemon=True).start()

    def run_dl(self, url, fmt):
        opts = {
            'outtmpl': f'{self.download_dir}/%(title)s.%(ext)s',
            'quiet': True, 'progress_hooks': [self.progress_hook]
        }
        if fmt == "MP3":
            opts.update({'format': 'bestaudio/best', 'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '320'}]})
        else:
            opts.update({'format': 'bestvideo+bestaudio/best', 'merge_output_format': 'mp4'})
            
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            self.after(0, messagebox.showinfo, "Başarılı", "İndirme tamamlandı!")
        except Exception as e:
            self.after(0, messagebox.showerror, "Hata", str(e))
        finally:
            self.after(0, self.reset_ui)

    def reset_ui(self):
        self.start_btn.configure(state="normal", text="FİLİZLENDİRMEYİ BAŞLAT")
        self.prog_bar.set(0)
        self.status_lbl.configure(text="Hazır")

if __name__ == "__main__":
    app = AethelDesktop()
    app.mainloop()
