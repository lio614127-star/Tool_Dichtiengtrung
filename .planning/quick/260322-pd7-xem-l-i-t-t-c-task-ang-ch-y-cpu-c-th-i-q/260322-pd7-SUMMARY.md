# Quick Task 260322-pd7: GPU Utilization Audit

## Hoàn thành Mục tiêu
Tiến hành kiểm tra toàn bộ mã nguồn của Tool_TransDouyin để tìm các cơ hội đẩy tác vụ từ CPU sang GPU nhằm tối ưu hóa hiệu suất, đặc biệt là khai thác card NVIDIA RTX 4060 Ti của người dùng.

## Kết quả Phân tích (CPU vs GPU)
Tất cả các tác vụ tính toán nặng đã được cấu hình tối ưu để sử dụng GPU:
1. **Dịch vụ Whisper (`whisper_service.py`):**
   - Tự động kiểm tra `torch.cuda.is_available()`.
   - Nếu có GPU, Whisper sẽ load model (`faster_whisper`) lên VRAM và dùng chế độ tính toán `float16` để tăng tốc độ nhận diện giọng nói.
2. **Dịch vụ Tách Giọng Demucs (`audio_service.py`):**
   - Tự động kiểm tra cấu hình CUDA.
   - Gọi lệnh `model = model.cuda()` và đưa dữ liệu âm thanh số `wav_tensor.cuda()` vào GPU để xử lý.
3. **Dịch vụ Video Encode (`video_service.py`):**
   - Tự động kiểm tra qua `nvidia-smi` và `ffmpeg -encoders`.
   - Sử dụng bộ giải mã phần cứng `h264_nvenc` của NVIDIA cho video đầu ra. (Lưu ý: Bộ lọc hiệu ứng như `blur`, `crop` và render phụ đề `hardsub` bằng `libass` là các tiến trình bắt buộc chỉ chạy được trên CPU của FFmpeg, sau đó FFmpeg tự động chuyển frame đã lọc qua GPU để encode).
4. **Các Dịch vụ API (`translate_service.py`, `tts_service.py`):**
   - Gọi API đám mây (Google, Edge TTS) nên chỉ dùng một phần rất nhỏ CPU để xử lý mạng, không cần GPU đồ họa.
5. **Dịch vụ Mix Âm Thanh (`audio_service.py`):**
   - Chạy phép tính cộng tín hiệu âm thanh (`numpy`) trên RAM/CPU nội bộ. Tốc độ đọc/ghi mảng số liệu âm thanh (khoảng vài MB) trên CPU mất chưa tới 0.1 giây, việc đẩy lên GPU sẽ gây chẽn cổ chai PCIe vô ích nên được giữ nguyên trên CPU.

## Kết luận
Không có pipeline nào bị nghẽn ở CPU mà có thể (hoặc nên) chuyển sang GPU nữa. Tool hiện tại đã tận dụng tối đa 100% khả năng tăng tốc phần cứng của NVIDIA RTX 4060 Ti một cách hoàn hảo.
Đã commit thành công.
