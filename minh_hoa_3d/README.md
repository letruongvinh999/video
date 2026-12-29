# Minh họa 3D (thử nghiệm, v0.1)

Phương pháp thử nghiệm độc lập với Anime, Kịch tính, Kể chuyện, Vẽ tay, Phim hay và Đọc truyện. Mục tiêu: biến kịch bản dạng dữ liệu thành cảnh minh họa 3D có chuyển động, kiểm định trước khi dựng đầy đủ.

Mã nguồn tự viết, không nhúng mã, mô hình, hình ảnh hoặc âm nhạc của tutorial. Bộ dựng sử dụng Python/NumPy/Pillow để chiếu và tính giao điểm tia nhìn với hình khối 3D, kiểm tra độ sâu, tô sáng và sinh ảnh từng khung. FFmpeg ghép thành H.264 MP4. Không cần GPU/Chromium.

## Chạy thử

Yêu cầu Python 3.12, FFmpeg/ffprobe và font DejaVu Sans (Ubuntu: `sudo apt-get install ffmpeg fonts-dejavu-core`).

```bash
python -m pip install -r minh_hoa_3d/requirements.txt
python minh_hoa_3d/test_engine.py
python minh_hoa_3d/render.py minh_hoa_3d/demos/mat_doc.json --stage preview --out out/preview.mp4
python minh_hoa_3d/render.py minh_hoa_3d/demos/mat_doc.json --out out/mat_doc.mp4
python minh_hoa_3d/render.py minh_hoa_3d/demos/con_lac.json --out out/con_lac.mp4
python minh_hoa_3d/test_engine.py out/preview.mp4 out/mat_doc.mp4 out/con_lac.mp4
```

Mỗi video có file QA JSON và thư mục các khung mẫu. Tự động từ chối cấu trúc lạ, số cảnh hoặc thời lượng quá giới hạn, chữ vượt khung. Không chạy mã từ job JSON.

## Quy trình chất lượng

1. G1: chốt chủ đề, tiêu đề và bố cục khung đầu. Kiểm tra trực quan chữ tiếng Việt, chủ thể, ảnh bìa.
2. G2: dựng 2 giây mẫu, xem bố cục và chuyển động.
3. G3: dựng cả video; đọc toàn bộ MPEG bằng FFmpeg, kiểm số khung, thời lượng, codec, hình thay đổi, kiểm tra vị trí bóng tại các điểm mẫu.
4. G4 (giới hạn v0.1): chạy chủ đề con lắc với cùng engine, chỉ dùng scene template khác. Chưa phải khả năng biến mọi chủ đề tùy ý thành hoạt hình.

Nếu thấy lỗi, sửa scene hoặc renderer gốc rồi chạy lại test và cả video mẫu, không vá riêng từng khung video.

## Cấu trúc job

```json
{
  "title": "Thí nghiệm mặt dốc",
  "width": 540, "height": 960, "fps": 24,
  "shots": [
    {"kind":"intro","duration":3,"title":"Robot khám phá","caption":"Cùng xem quả bóng."},
    {"kind":"ramp","duration":7,"title":"Chuyển động","caption":"Bóng lăn xuống dốc."}
  ]
}
```

Kind hỗ trợ: `intro`, `ramp`, `pendulum`. Ảnh dọc 540×960, 720×1280, 1080×1920 (đã test video ở 540×960); 24 hoặc 30 fps; tối đa 20 cảnh, 180 giây. Thời lượng từng cảnh phải khớp khung hình. Hiện các mô hình vật lý là minh họa định tính, không phải phần mềm mô phỏng đo lường.

Chọn `voice` theo danh sách 15 giọng miền Bắc của engine chung. Mỗi cảnh có thể có `narration` (tối đa 200 ký tự), nếu bỏ trống thì đọc `caption`. `narration.py` gọi nguyên hàm `ke_chuyen/dung_phim.py:doc_giong` để dùng VieNeu, từ điển phát âm, Whisper kiểm tra và chọn lượt đọc tốt. Cảnh được căn lại theo thời lượng lời thật: 0,15s trước lời, ít nhất 0,25s sau lời, không cắt giữa câu. Bản preview có giọng đọc lấy trọn cảnh đầu. QA kiểm tra AAC và tín hiệu cho từng cảnh, ghi kết quả Whisper; cảnh câm làm hỏng job. Nếu Whisper không kiểm được hoặc điểm dưới 0,8, cần nghe lại. Không dùng FAKE_TTS cho bản xuất.
Có thể thêm giọng thu sẵn bằng `--voiceover /path/to/narration.wav` (cần tự canh thời lượng lời với cảnh, không kết hợp cùng trường `voice`). Chưa tích hợp nhạc.

```bash
# Chạy trong môi trường đã cài VieNeu theo workflow của Kể chuyện
python minh_hoa_3d/render.py minh_hoa_3d/demos/mat_doc_voice.json --out out/mat_doc_voice.mp4
python minh_hoa_3d/test_engine.py out/mat_doc_voice.mp4
```

## Cách ly

- Mọi tệp engine ở `minh_hoa_3d/`; workflow `.github/workflows/minh-hoa-3d.yml` chỉ chạy khi push nhánh `experiment/minh-hoa-3d`. Chỉ tạo Actions artifact, không tạo Releases, không đụng workflow hiện tại hay deploy.
- Có thể lưu job tự tạo ở `minh_hoa_3d/job.json` và push nhánh này để workflow dựng thêm custom.mp4. Chú ý repo công khai: không commit kịch bản riêng tư. Workflow mới chỉ có thể được dispatch thủ công nếu đã tồn tại trên default branch, nên trong thử nghiệm dùng push có paths filter.
- `MH3D_ENABLED=1` cho Worker thử nghiệm mới hiển thị menu và /minh-hoa-3d. Mặc định tắt. Trang mới xuất JSON, không gọi API dựng của các phương pháp hiện tại. Chưa nối API dispatch/status/download tự động với production.
- Kiểm thử route cục bộ (Node): `node minh_hoa_3d/check_worker.mjs BASE_WEB_SRC CANDIDATE_WEB_SRC`. Kiểm phản hồi 15 route cũ khớp y hệt khi cờ tắt, route mới/mục menu, từ chối POST.
- Không merge main hoặc deploy khi chưa được duyệt. Để tắt thử nghiệm sau này: bỏ biến hoặc đặt MH3D_ENABLED=0.

## Bước tiếp theo nếu duyệt

Mở rộng thư viện asset/scene/camera; adapter tạo storyboard bằng AI với schema cho phép; thêm job_id, trạng thái và tải video qua worker, tách namespace khỏi engine cũ; kiểm tra nhiều chủ đề dài khác trước khi phát hành.
