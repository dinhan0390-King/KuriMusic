# KuriMusic 🚂💨

Ứng dụng hát theo nhạc thiếu nhi (*Thomas & Friends: All Engines Go*) phong cách ấm áp giống **KuriRead**, có phụ đề từng chữ và **cục khói tàu hỏa trắng** (kèm chế độ **đá trắng lăn** và **ngôi sao**) nảy theo nhịp 60fps.

## Tải file APK cho điện thoại Android

👉 Tải bản mới nhất tại **[Releases / Latest (`KuriMusic.apk`)](https://github.com/dinhan0390-King/KuriMusic/releases/latest)**

Cài đặt trực tiếp file **`KuriMusic.apk`** trên điện thoại Android (không cần internet khi phát vì toàn bộ **19 bài hát HD >= 720p** và lời bài hát đã được đóng gói sẵn bên trong app).

## Danh sách 19 bài hát HD (>= 720p) có sẵn

### 6 bài chọn lọc ban đầu
1. **What Brave Engines Do** — Thomas & Yong Bao
2. **Good as New** — Thomas, Percy, Carly & Sandy
3. **Welcome to Sodor** — Thomas, Ashima & Friends
4. **You Can't Stop Me (Give Me a Brake)** — Bruno & Diesel
5. **A Partner on the Rails** — Thomas & Diesel
6. **I'm Gonna Chug** — Thomas & Diesel

### 13 bài tách từ video tổng hợp 30 phút (`MxzkrntALY8`)
7. **The Mail Delivery Song**
8. **On My Own**
9. **Secret Agents**
10. **Feet, Tailbone, Ribs, and Claws**
11. **Music is Everywhere**
12. **What's Awesome About This Place**
13. **Between You and Me**
14. **The #1 Engine**
15. **Everyone is Afraid a Little**
16. **If I Was A Super Train**
17. **Knights of the Turntable**
18. **I Am Sure Feeling Lucky**
19. **Chasing Rainbows**

## Tính năng nổi bật

- **Bấm là hát ngay:** Mở app lên là thấy danh sách 19 bài hát với ảnh bìa rõ nét và **thanh tìm kiếm nhanh**, chạm vào bài nào là tự chạy ngay.
- **Tự chuyển bài tiếp theo** hoặc bật **Lặp lại 1 bài**, kèm nút **0.75x / 1x**, **±5s**, và **Dịu mắt** (giống KuriRead).
- **3 hiệu ứng con trỏ 60fps:** 💨 Khói tàu (mặc định), 🪨 Đá trắng lăn, ⭐ Ngôi sao.
- **Trình căn nhịp (Tap-to-Sync):** Tùy chỉnh lại nhịp từng chữ bằng phím `Space` hoặc chạm tay, lưu trực tiếp trên máy và xuất JSON.
- **Thêm bài hát từ máy:** Chọn file MP4/MP3 bất kỳ trên thiết bị.

## Chạy thử trên máy tính

```bash
npm install
npm run dev
```

## Build APK tự động (GitHub Actions)

Mỗi khi push lên nhánh `main`, workflow [`.github/workflows/build-apk.yml`](.github/workflows/build-apk.yml) tự động:
1. Build web app (`npm run build`)
2. Đồng bộ sang Capacitor Android (`npx cap sync android`)
3. Biên dịch **`KuriMusic.apk`** bằng Gradle
4. Đăng trực tiếp lên GitHub Release **`latest`**
