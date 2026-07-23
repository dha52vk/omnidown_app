import customtkinter as ctk
import threading
import sys
import os
import json
import main

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

import os
import sys

def register_url_scheme():
    if os.name != 'nt': return
    try:
        import winreg
        key_path = r"Software\Classes\omnidown"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            winreg.SetValue(key, "", winreg.REG_SZ, "URL:OmniDown Protocol")
            winreg.SetValueEx(key, "URL Protocol", 0, winreg.REG_SZ, "")
            
            with winreg.CreateKey(key, r"shell\open\command") as command_key:
                if getattr(sys, 'frozen', False):
                    cmd = f'"{sys.executable}" "%1"'
                else:
                    python_exe = sys.executable
                    script_path = os.path.abspath(__file__)
                    cmd = f'"{python_exe}" "{script_path}" "%1"'
                winreg.SetValue(command_key, "", winreg.REG_SZ, cmd)
    except Exception as e:
        print("Không thể đăng ký protocol:", e)

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        register_url_scheme()
        
        if getattr(sys, 'frozen', False):
            base_path = os.path.dirname(sys.executable)
        else:
            base_path = os.path.dirname(os.path.abspath(__file__))
        self.config_file = os.path.join(base_path, "config.json")
        
        self.title("YouTube Downloader & AI Tagger")
        self.geometry("700x650")
        
        # Grid layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(5, weight=1)
        
        # Options Frame
        self.options_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.options_frame.grid(row=0, column=0, padx=20, pady=(15,0), sticky="ew")
        
        self.ai_tagger_var = ctk.BooleanVar(value=True)
        self.ai_tagger_switch = ctk.CTkSwitch(self.options_frame, text="Bật AI Tagger", variable=self.ai_tagger_var, font=("Roboto", 12, "bold"))
        self.ai_tagger_switch.pack(side="left", padx=(0, 20))
        
        self.sponsor_block_var = ctk.BooleanVar(value=True)
        self.sponsor_block_switch = ctk.CTkSwitch(self.options_frame, text="Cắt SponsorBlock", variable=self.sponsor_block_var, font=("Roboto", 12, "bold"))
        self.sponsor_block_switch.pack(side="left")

        # API Key Input
        self.api_entry = ctk.CTkEntry(self, placeholder_text="Nhập Gemini API Key (Cần cho AI Tagger)...", show="*", height=30)
        self.api_entry.grid(row=1, column=0, padx=20, pady=5, sticky="ew")
        
        self.load_config()
        
        # URL 1 Input
        self.url1_label = ctk.CTkLabel(self, text="URL Video/Audio:", font=("Roboto", 14, "bold"))
        self.url1_label.grid(row=2, column=0, padx=20, pady=(15,0), sticky="w")
        
        self.url_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.url_frame.grid(row=3, column=0, padx=20, pady=5, sticky="ew")
        
        self.url1_entry = ctk.CTkEntry(self.url_frame, placeholder_text="Nhập link video/audio vào đây...", height=40)
        self.url1_entry.pack(fill="x", expand=True)
        
        if len(sys.argv) > 1:
            arg_url = sys.argv[1]
            if arg_url.startswith("omnidown://"):
                arg_url = arg_url.replace("omnidown://", "")
            elif arg_url.startswith("omnidown:"):
                arg_url = arg_url.replace("omnidown:", "")
            if arg_url.endswith("/"): 
                arg_url = arg_url[:-1]
            self.url1_entry.insert(0, arg_url)
            
        self.url_support_label = ctk.CTkLabel(self.url_frame, text="* Hỗ trợ tải từ: YouTube, Facebook, TikTok, SoundCloud, Instagram, Twitter (X), Bilibili, Vimeo và hàng nghìn trang web khác.", font=("Roboto", 11), text_color="gray")
        self.url_support_label.pack(anchor="w", pady=(2, 0))
        
        # Advanced Settings Frame
        self.adv_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.adv_frame.grid(row=4, column=0, padx=20, pady=10, sticky="ew")
        self.adv_frame.grid_columnconfigure((0,1,2,3), weight=1)
        
        self.vq_label = ctk.CTkLabel(self.adv_frame, text="Chất lượng Video:")
        self.vq_label.grid(row=0, column=0, padx=5, sticky="w")
        self.vq_combo = ctk.CTkComboBox(self.adv_frame, values=["Tốt nhất", "1080p", "720p", "480p", "360p"])
        self.vq_combo.grid(row=1, column=0, padx=5, sticky="ew")
        self.vq_combo.set("Tốt nhất")
        
        self.vc_label = ctk.CTkLabel(self.adv_frame, text="Codec Video:")
        self.vc_label.grid(row=0, column=1, padx=5, sticky="w")
        self.vc_combo = ctk.CTkComboBox(self.adv_frame, values=["Tốt nhất", "H.264 (MP4)", "H.265 (HEVC)", "VP9", "AV1"])
        self.vc_combo.grid(row=1, column=1, padx=5, sticky="ew")
        self.vc_combo.set("Tốt nhất")
        
        self.aq_label = ctk.CTkLabel(self.adv_frame, text="Chất lượng Audio:")
        self.aq_label.grid(row=0, column=2, padx=5, sticky="w")
        self.aq_combo = ctk.CTkComboBox(self.adv_frame, values=["320k", "256k", "192k", "128k"])
        self.aq_combo.grid(row=1, column=2, padx=5, sticky="ew")
        self.aq_combo.set("192k")
        
        self.ac_label = ctk.CTkLabel(self.adv_frame, text="Codec Audio:")
        self.ac_label.grid(row=0, column=3, padx=5, sticky="w")
        self.ac_combo = ctk.CTkComboBox(self.adv_frame, values=["mp3", "aac", "m4a", "opus", "wav", "flac"])
        self.ac_combo.grid(row=1, column=3, padx=5, sticky="ew")
        self.ac_combo.set("mp3")
        
        # Radio Buttons for Mode Selection
        self.mode_var = ctk.StringVar(value="audio")
        self.radio_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.radio_frame.grid(row=5, column=0, padx=20, pady=5, sticky="w")
        
        self.radio_video = ctk.CTkRadioButton(self.radio_frame, text="Tải Video (MP4 - AAC)", variable=self.mode_var, value="video")
        self.radio_video.pack(side="left", padx=(0, 20))
        
        self.radio_audio = ctk.CTkRadioButton(self.radio_frame, text="Tải Audio (MP3)", variable=self.mode_var, value="audio")
        self.radio_audio.pack(side="left", padx=20)
        
        # Log Box
        self.log_box = ctk.CTkTextbox(self, height=120)
        self.log_box.grid(row=6, column=0, padx=20, pady=10, sticky="nsew")
        self.log_box.configure(state="disabled")
        
        # Progress Label
        self.progress_label = ctk.CTkLabel(self, text="Sẵn sàng", font=("Roboto", 12))
        self.progress_label.grid(row=7, column=0, padx=20, pady=(5,0), sticky="w")
        
        # Progress Bar
        self.progress_bar = ctk.CTkProgressBar(self)
        self.progress_bar.grid(row=8, column=0, padx=20, pady=(5,15), sticky="ew")
        self.progress_bar.set(0)
        
        # Download Button
        self.download_btn = ctk.CTkButton(self, text="Tải xuống", command=self.start_download, height=45, font=("Roboto", 15, "bold"))
        self.download_btn.grid(row=9, column=0, padx=20, pady=(0, 20), sticky="ew")
        self.default_btn_color = self.download_btn.cget("fg_color")
        self.default_btn_hover = self.download_btn.cget("hover_color")
        self.cancel_download = False
        
        # Redirect stdout
        sys.stdout = self
        
    def load_config(self):
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, "r") as f:
                    data = json.load(f)
                    if "api_key" in data:
                        self.api_entry.insert(0, data["api_key"])
                    if "ai_tagger" in data:
                        self.ai_tagger_var.set(data["ai_tagger"])
                    if "sponsor_block" in data:
                        self.sponsor_block_var.set(data["sponsor_block"])
                    if "vq" in data: self.vq_combo.set(data["vq"])
                    if "vc" in data: self.vc_combo.set(data["vc"])
                    if "aq" in data: self.aq_combo.set(data["aq"])
                    if "ac" in data: self.ac_combo.set(data["ac"])
            except Exception:
                pass
                
    def save_config(self, api_key):
        try:
            with open(self.config_file, "w") as f:
                json.dump({
                    "api_key": api_key,
                    "ai_tagger": self.ai_tagger_var.get(),
                    "sponsor_block": self.sponsor_block_var.get(),
                    "vq": self.vq_combo.get(),
                    "vc": self.vc_combo.get(),
                    "aq": self.aq_combo.get(),
                    "ac": self.ac_combo.get()
                }, f)
        except Exception:
            pass
        
    def write(self, text):
        # Prevent yt-dlp native progress bars (\r) from messing up the text box
        if '\r' in text:
            return
            
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text)
        self.log_box.see("end")
        self.log_box.configure(state="disabled")
        
    def flush(self):
        pass
            
    def stop_download(self):
        self.cancel_download = True
        self.download_btn.configure(state="disabled", text="Đang dừng...")

    def progress_hook(self, d):
        if getattr(self, "cancel_download", False):
            raise Exception("DOWNLOAD_CANCELLED")
            
        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate')
            if total:
                downloaded = d.get('downloaded_bytes', 0)
                percent = downloaded / total
                self.progress_bar.set(percent)
                
                speed = d.get('speed', 0) or 0
                speed_str = f"{speed / 1024 / 1024:.2f} MiB/s" if speed else "N/A"
                
                # Cập nhật Label thay vì in vào log để tránh trôi log
                self.progress_label.configure(text=f"[{percent*100:.2f}%] Tốc độ: {speed_str}")
                
        elif d['status'] == 'finished':
            self.progress_bar.set(1.0)
            self.progress_label.configure(text="[100.00%] Hoàn tất tải file, đang xử lý (convert/merge)...")
            
    def run_download_task(self, mode, url1, api_key, use_sponsorblock, options):
        try:
            main.ensure_download_dir()
            main.check_ffmpeg()
            
            # Sửa đổi base options trong main để tắt log của yt-dlp
            # Cách an toàn mà không cần sửa code main quá nhiều:
            # Custom logger để bắt log của SponsorBlock
            class YtLogger:
                def debug(self, msg):
                    if "[SponsorBlock]" in msg or "[ModifyChapters]" in msg:
                        print(msg)
                def warning(self, msg):
                    pass
                def error(self, msg):
                    if "SponsorBlock" in msg:
                        print(msg)
                        
            def quiet_hook(opts):
                opts['quiet'] = True
                opts['no_warnings'] = True
                opts['logger'] = YtLogger()
                return opts
            
            def check_cancel():
                if getattr(self, "cancel_download", False):
                    raise Exception("DOWNLOAD_CANCELLED")
                    
            original_get_base_options = main.get_base_options
            def wrapped_get_base_options(progress_hook=None):
                opts = original_get_base_options(progress_hook)
                return quiet_hook(opts)
            
            main.get_base_options = wrapped_get_base_options
            
            if "zingmp3.vn" in url1:
                main.download_zingmp3(url1, progress_hook=self.progress_hook, api_key=api_key, cancel_check=check_cancel)
            elif mode == "video":
                main.download_video(url1, progress_hook=self.progress_hook, cancel_check=check_cancel, options=options)
            elif mode == "audio":
                main.download_audio(url1, progress_hook=self.progress_hook, api_key=api_key, cancel_check=check_cancel, use_sponsorblock=use_sponsorblock, options=options)
                
            print("\n=== HOÀN TẤT! File được lưu trong thư mục 'downloads' ===")
            self.progress_label.configure(text="Sẵn sàng")
        except SystemExit:
            pass # ffmpeg check failed
        except Exception as e:
            if "DOWNLOAD_CANCELLED" in str(e):
                print("\n=== ĐÃ HỦY TẢI XUỐNG ===")
                self.progress_label.configure(text="Đã hủy tải xuống")
            else:
                print(f"\nLỗi: {e}")
        finally:
            self.download_btn.configure(state="normal", text="Tải xuống", command=self.start_download, fg_color=self.default_btn_color, hover_color=self.default_btn_hover)
            
    def start_download(self):
        url1 = self.url1_entry.get().strip()
        
        if self.ai_tagger_var.get():
            api_key = self.api_entry.get().strip()
        else:
            api_key = None
            
        self.save_config(self.api_entry.get().strip())
        mode = self.mode_var.get()
        
        if not url1:
            print("Vui lòng nhập URL hợp lệ.")
            return
            
        self.cancel_download = False
        self.download_btn.configure(text="Dừng lại", command=self.stop_download, fg_color="red", hover_color="darkred")
        
        self.progress_bar.set(0)
        self.progress_label.configure(text="Khởi tạo...")
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")
        print(f"Bắt đầu tải chế độ: {mode}...\n")
        
        use_sponsorblock = self.sponsor_block_var.get()
        options = {
            "video_quality": self.vq_combo.get(),
            "video_codec": self.vc_combo.get(),
            "audio_quality": self.aq_combo.get(),
            "audio_codec": self.ac_combo.get()
        }
        
        # Start download in separate thread to prevent UI freezing
        thread = threading.Thread(target=self.run_download_task, args=(mode, url1, api_key, use_sponsorblock, options))
        thread.daemon = True
        thread.start()

if __name__ == "__main__":
    app = App()
    app.mainloop()
