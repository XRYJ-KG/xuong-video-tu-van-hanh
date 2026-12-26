# Xưởng video tự vận hành

Một vòng làm video dọc: **chọn đề tài → dựng → kiểm lỗi → xếp hàng đăng → học từ số liệu**. Một tệp Python, chạy tại máy.

Cần: Python 3.10+, `ffmpeg` và `ffprobe` trong PATH, `pip install pillow`.

## Chạy thử

```bash
python xuong.py chay          # chọn một đề tài, dựng, kiểm
python xuong.py hoc --so-lieu so-lieu.csv   # cột: ma,luot_xem
python xuong.py xem
```

Video nằm trong `kho/<ma>/video.mp4`. Video không qua kiểm (khung 1080x1920, có tiếng, tối đa 60 giây và 15 MB, âm lượng khoảng -14 LUFS khi có giọng) thì không vào hàng đăng.

Thêm giọng đọc bằng bất kỳ công cụ nào:

```bash
python xuong.py chay --giong 'espeak-ng -v vi -w {ra} "{chu}"'
```

Đề tài viết trong `vi-du/de-tai.json`; mỗi cảnh một câu `loi`, thêm `anh` nếu có ảnh.

## Cách nó học

Tính lượt xem trung bình theo nhóm đề tài. Nhóm chưa có số liệu được thử trước, sau đó 80% chọn nhóm đang tốt nhất, 20% thử ngẫu nhiên.

## Chưa có, nói thẳng

- **Chưa tự đăng.** Video dừng ở hàng chờ trong `kho/trang-thai.json`; bạn đăng tay hoặc nối API của nền tảng.
- **Chưa tự lấy số liệu**, bạn nạp bằng CSV.
- Không tự nghĩ đề tài hay viết kịch bản.
- Học còn thô: chỉ nhìn lượt xem, ít video thì kết luận chưa đáng tin.
- Kiểm lỗi chỉ kiểm kỹ thuật, không kiểm nội dung đúng sai. Phần đó xem repo `trong-tai-ai`.
- Không kèm giọng đọc, nhạc hay ảnh. Bạn tự lo quyền sử dụng.

## Gần giống

[MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) và [OpenShorts](https://github.com/mutonby/openshorts) dựng video mạnh hơn nhiều. Repo này tập trung vào vòng chọn đề tài và học từ số liệu, đủ nhỏ để đọc hết.

## Giấy phép

MIT. FFmpeg và Pillow có giấy phép riêng và không kèm trong repo.
