import os
import argparse
import yt_dlp
import subprocess
import shutil
import json
import requests
from google import genai
from mutagen.id3 import ID3, TIT2, TPE1, APIC
from mutagen.mp3 import MP3

import sys

if getattr(sys, 'frozen', False):
    base_path = os.path.dirname(sys.executable)
else:
    base_path = os.path.dirname(os.path.abspath(__file__))

DOWNLOAD_DIR = os.path.join(base_path, "downloads")
FFMPEG_DIR = os.path.join(base_path, "ffmpeg-8.1.2", "bin")
FFMPEG_EXE = os.path.join(FFMPEG_DIR, "ffmpeg.exe")

def ensure_download_dir():
    if not os.path.exists(DOWNLOAD_DIR):
        os.makedirs(DOWNLOAD_DIR)

def check_ffmpeg():
    if not os.path.exists(FFMPEG_EXE):
        print(f"Error: ffmpeg.exe not found at {FFMPEG_EXE}")
        print("Vui lòng tải và giải nén ffmpeg vào thư mục 'ffmpeg-8.1.2' trong cùng cấp với file main.py")
        exit(1)

def get_base_options(progress_hook=None):
    opts = {
        'outtmpl': os.path.join(DOWNLOAD_DIR, '%(title)s.%(ext)s'),
        'restrictfilenames': False,
        'noplaylist': True,
        'ffmpeg_location': FFMPEG_DIR,
    }
    if progress_hook:
        opts['progress_hooks'] = [progress_hook]
    return opts

def process_audio_metadata(file_path, info, api_key, cancel_check=None):
    if not api_key:
        return file_path
        
    print("\n[AI] Phân tích thông tin video bằng Gemini SDK...")
    try:
        if cancel_check: cancel_check()
        title = info.get('title', '')
        channel = info.get('uploader', '')
        desc = info.get('description', '') or ''
        
        prompt = f"""
        Dưới đây là thông tin của một video YouTube:
        Tiêu đề: {title}
        Kênh đăng: {channel}
        Mô tả: {desc[:500]}
        
        Hãy xác định xem đây có phải là một bài hát/bản nhạc hay không.
        Nếu có, hãy trích xuất tên bài hát và tên ca sĩ/nghệ sĩ chính.
        Trả về ĐÚNG định dạng JSON sau (không kèm markdown format):
        {{"is_song": true/false, "title": "Tên bài hát", "artist": "Tên ca sĩ"}}
        """
        
        # Khởi tạo client từ thư viện google-genai
        client = genai.Client(api_key=api_key.strip())
        
        # Gọi API theo mẫu client.interactions.create
        # interaction = client.interactions.create(
        #     model="gemini-3.5-flash",  # Bạn có thể thay đổi thành model khác như "gemini-3.5-flash" theo nhu cầu
        #     input=prompt
        # )
        
        # text = interaction.output_text.strip()
        
        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=prompt
        )
        if cancel_check: cancel_check()
        text = response.text.strip()

        # Làm sạch các block markdown nếu model trả về
        if text.startswith("```json"):
            text = text[7:-3]
        elif text.startswith("```"):
            text = text[3:-3]
            
        data = json.loads(text.strip())
        
        if data.get('is_song'):
            new_title = data.get('title', 'Unknown Title')
            new_artist = data.get('artist', 'Unknown Artist')
            print(f"[AI] Phát hiện bài hát: {new_title} - {new_artist}")
            
            # Đổi tên file
            dir_name = os.path.dirname(file_path)
            invalid_chars = '<>:"/\\|?*'
            safe_title = ''.join(c for c in new_title if c not in invalid_chars)
            safe_artist = ''.join(c for c in new_artist if c not in invalid_chars)
            
            new_filename = f"{safe_artist} - {safe_title}.mp3"
            new_filepath = os.path.join(dir_name, new_filename)
            
            if new_filepath != file_path:
                counter = 1
                while os.path.exists(new_filepath):
                    name, ext = os.path.splitext(new_filename)
                    new_filepath = os.path.join(dir_name, f"{name}_{counter}{ext}")
                    counter += 1
                os.rename(file_path, new_filepath)
                file_path = new_filepath
            
            
            # Gắn tag
            print("[AI] Đang gắn metadata vào file mp3...")
            if cancel_check: cancel_check()
            try:
                audio = MP3(file_path, ID3=ID3)
                if audio.tags is None:
                    audio.add_tags()
                
                audio.tags.add(TIT2(encoding=3, text=new_title))
                audio.tags.add(TPE1(encoding=3, text=new_artist))
                
                audio.save()
                print("[AI] Hoàn tất gắn metadata!")
            except Exception as e:
                print(f"[AI] Lỗi gắn tag: {e}")
                
            return file_path
        else:
            print("[AI] Đây không phải là bài nhạc, bỏ qua gắn tag.")
            
    except Exception as e:
        print(f"[AI] Lỗi khi xử lý Gemini SDK: {e}")
        
    return file_path

def download_video(url, progress_hook=None, cancel_check=None, options=None):
    if not options: options = {}
    vq = options.get("video_quality", "Tốt nhất")
    vc = options.get("video_codec", "Tốt nhất")
    aq = options.get("audio_quality", "192k").replace("k", "")
    ac = options.get("audio_codec", "aac")
    
    print(f"Downloading video and audio from {url}...")
    if cancel_check: cancel_check()
    ydl_opts = get_base_options(progress_hook)
    
    height_str = ""
    if vq != "Tốt nhất":
        h = vq.replace("p", "")
        height_str = f"[height<={h}]"
        
    vcodec_str = ""
    if vc == "H.264 (MP4)": vcodec_str = "[vcodec^=avc1]"
    elif vc == "H.265 (HEVC)": vcodec_str = "[vcodec^=hev]"
    elif vc == "VP9": vcodec_str = "[vcodec^=vp9]"
    elif vc == "AV1": vcodec_str = "[vcodec^=av01]"
    
    f_strict = f"bestvideo{height_str}{vcodec_str}+bestaudio/best"
    f_fallback = f"bestvideo{height_str}+bestaudio/best" if height_str else ""
    
    format_str = f_strict
    if f_fallback and f_fallback != f_strict:
        format_str += f"/{f_fallback}/bestvideo+bestaudio/best"
    else:
        format_str += "/bestvideo+bestaudio/best"
        
    ffmpeg_acodec = ac
    if ac == "m4a": ffmpeg_acodec = "aac"
    if ac == "mp3": ffmpeg_acodec = "libmp3lame"
    
    ydl_opts.update({
        'format': format_str,
        'merge_output_format': 'mkv' if vc in ["VP9", "AV1"] else 'mp4',
        'postprocessor_args': ['-c:a', ffmpeg_acodec, '-b:a', f"{aq}k"]
    })
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

def download_audio(url, extract_audio=True, progress_hook=None, api_key=None, cancel_check=None, use_sponsorblock=False, options=None):
    if not options: options = {}
    aq = options.get("audio_quality", "192k").replace("k", "")
    ac = options.get("audio_codec", "mp3")
    
    print(f"Downloading audio from {url}...")
    if cancel_check: cancel_check()
    ydl_opts = get_base_options(progress_hook)
    
    if use_sponsorblock:
        sb_cats = ['sponsor', 'intro', 'outro', 'selfpromo', 'interaction', 'music_offtopic']
        ydl_opts['sponsorblock_remove'] = sb_cats
        
    postprocessors = []
    
    if extract_audio:
        ydl_opts['format'] = 'bestaudio/best'
        ydl_opts['writethumbnail'] = True
        
        codec_map = {
            "mp3": "mp3",
            "aac": "aac",
            "m4a": "m4a",
            "opus": "opus",
            "wav": "wav",
            "flac": "flac"
        }
        target_codec = codec_map.get(ac, 'mp3')
        
        postprocessors.extend([
            {'key': 'FFmpegExtractAudio', 'preferredcodec': target_codec, 'preferredquality': aq},
            {'key': 'EmbedThumbnail'},
        ])
    else:
        ydl_opts['format'] = 'bestaudio/best'
        target_codec = 'mp3'
        
    if postprocessors:
        ydl_opts['postprocessors'] = postprocessors
        
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        
        if extract_audio:
            base, _ = os.path.splitext(filename)
            final_file = base + f".{target_codec}"
            if cancel_check: cancel_check()
            # Kiểm tra sự tồn tại của file trước khi gọi AI tagging
            if os.path.exists(final_file):
                if target_codec == 'mp3':
                    return process_audio_metadata(final_file, info, api_key, cancel_check)
                else:
                    print("[AI] AI Tagger hiện chỉ hỗ trợ chèn metadata vào file MP3, bỏ qua gắn tag.")
                    return final_file
            else:
                print(f"Cảnh báo: Không tìm thấy file {final_file} để xử lý.")
                return filename
        return filename

def download_zingmp3(url, progress_hook=None, api_key=None, cancel_check=None):
    print(f"Downloading ZingMP3 from {url}...")
    if cancel_check: cancel_check()
    
    payload = {'link': url}
    try:
        import urllib.parse
        import re
        import time
        res = requests.post("https://m.vuiz.net/getlink/mp3zing/api.php", data=payload, timeout=15)
        text_resp = res.text
        html_content = ""
        try:
            json_data = json.loads(text_resp)
            html_content = json_data.get("success", text_resp)
        except json.JSONDecodeError:
            html_content = text_resp
            
        match = re.search(r'href="([^"]*filename=[^"]*)"', html_content)
        if match:
            link = match.group(1)
            link = link.replace("&amp;", "&")
            
            parsed_url = urllib.parse.urlparse(link)
            qs = urllib.parse.parse_qs(parsed_url.query)
            filename = qs.get("filename", ["ZingMP3_Audio.mp3"])[0]
            filename = urllib.parse.unquote(filename)
            
            invalid_chars = '<>:"/\\|?*'
            safe_filename = ''.join(c for c in filename if c not in invalid_chars)
            
            ensure_download_dir()
            final_file = os.path.join(DOWNLOAD_DIR, safe_filename)
            
            print(f"Found direct link, saving to: {safe_filename}")
            
            response = requests.get(link, stream=True)
            response.raise_for_status()
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            start_time = time.time()
            
            with open(final_file, 'wb') as f:
                for data in response.iter_content(chunk_size=8192):
                    if cancel_check: cancel_check()
                    f.write(data)
                    downloaded += len(data)
                    if progress_hook:
                        elapsed = time.time() - start_time
                        speed = downloaded / elapsed if elapsed > 0 else 0
                        progress_hook({
                            'status': 'downloading',
                            'downloaded_bytes': downloaded,
                            'total_bytes': total_size or downloaded,
                            'speed': speed,
                            'eta': (total_size - downloaded) / speed if speed > 0 else 0
                        })
            
            if progress_hook:
                progress_hook({'status': 'finished'})
                
            if os.path.exists(final_file):
                fake_info = {
                    'title': safe_filename.replace('.mp3', ''),
                    'uploader': 'ZingMP3',
                    'description': ''
                }
                return process_audio_metadata(final_file, fake_info, api_key, cancel_check)
        else:
            print("Không tìm thấy link MP3. Có thể bài hát bị đánh bản quyền hoặc server lỗi.")
            return None
    except Exception as e:
        print(f"Lỗi tải ZingMP3: {e}")
        return None

def main():
    parser = argparse.ArgumentParser(description="YouTube Video/Audio Downloader and Merger")
    parser.add_argument("--video", help="URL to download video (with audio)")
    parser.add_argument("--audio", help="URL to download audio only (mp3)")
    parser.add_argument("--api-key", help="Gemini API Key for metadata tagging")
                        
    args = parser.parse_args()
    
    ensure_download_dir()
    check_ffmpeg()
    
    if args.video:
        download_video(args.video)
    elif args.audio:
        download_audio(args.audio, api_key=args.api_key)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()