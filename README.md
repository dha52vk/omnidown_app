# YouTube Downloader and Audio Merger

Ứng dụng dòng lệnh đơn giản sử dụng Python và `yt-dlp` để tải video, tải âm thanh, hoặc tải video và ghép với một bài nhạc khác từ YouTube.

## Yêu cầu hệ thống
- Python 3.7+
- **FFmpeg**: Bạn cần tải FFmpeg và giải nén sao cho thư mục chứa là `ffmpeg-8.1.2` nằm chung thư mục với file `main.py` (Cấu trúc mong đợi: `ffmpeg-8.1.2/bin/ffmpeg.exe`).

## Cài đặt
1. Mở terminal/command prompt tại thư mục dự án.
2. Cài đặt các thư viện yêu cầu:
   ```bash
   pip install -r requirements.txt
   ```

## Hướng dẫn sử dụng

Ứng dụng hỗ trợ các tính năng sau:

### 1. Tải Video (kèm âm thanh gốc chất lượng cao nhất)
```bash
python main.py --video "LINK_YOUTUBE_VIDEO"
```
File sẽ được lưu vào thư mục `downloads/`.

### 2. Tải Âm thanh (Audio MP3)
```bash
python main.py --audio "LINK_YOUTUBE_AUDIO"
```
File mp3 sẽ được lưu vào thư mục `downloads/`.

### 3. Tải Video từ một nguồn và ghép nhạc từ nguồn khác
Ví dụ bạn muốn lấy hình ảnh của video A, nhưng muốn ghép bài hát của video B vào:
```bash
python main.py --merge "LINK_YOUTUBE_VIDEO" "LINK_YOUTUBE_AUDIO"
```
Chương trình sẽ tự động tải video (không tiếng) từ link 1, tải âm thanh từ link 2, dùng FFmpeg để ghép chúng lại, và xóa các file tạm. Kết quả lưu tại `downloads/`.
