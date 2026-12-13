# bantin
## Tool bản tin chạy riêng (13/12/2026)
Chạy hoàn toàn trên GitHub, không qua Claude:
- Trang tool: https://xuandong8383.github.io/bantin/app/ (mở được trên điện thoại). Tab Cài đặt: khoá GitHub, khoá dịch vụ, nối nick TikTok.
- Bấm **Duyệt** → workflow `duyet.yml` (src/duyet.py): làm ảnh 1080×1920, đưa lên `anh/`, gửi vào Hộp thư TikTok đúng nick (BĐS → Xuân Đông BĐS, Phong thuỷ → Chuyện Phong Thuỷ, Ô tô → Chuyện xe sang), ghi `data/saved/<bài>.json`.
- Bấm **Bắt đầu quét** hoặc 7:50 sáng mỗi ngày → `quet.yml` (src/quet.py): lấy tin RSS báo chính thống, Gemini chọn và viết bài 5 thẻ + caption 4 dòng, ảnh Pixabay, ghi `data/batches/`.
- Nối nick: trang tool → TikTok → `callback.html` → `noi.yml` (src/noi.py). Token TikTok mã hoá trong `secret/`.
- Khoá (GitHub Secrets): GEMINI_KEY, PIXABAY_KEY, TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET.
- Sửa giao diện: sửa `src/app.tpl.html` / `src/app.js`, chạy `python3 src/build_app.py`.
