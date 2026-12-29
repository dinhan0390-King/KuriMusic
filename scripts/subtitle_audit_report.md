# KuriMusic — Báo cáo kiểm định phụ đề (60 bài hát HD)

- **Tổng số bài:** 60
- **ĐẠT chuẩn nghiêm khắc (PASS):** **60 / 60**
- **Cần rà soát lại (FAIL):** **0 / 60**

## Tiêu chí kiểm định
1. Không chồng lấp thời gian (`OVERLAP = 0`)
2. Không đảo ngược thứ tự từ (`NON_MONO = 0`)
3. Mọi mốc nằm trong `[0, duration]` (`OOB = 0`)
4. Không có chữ kẹt quá `1.85s` (`LONG_W = 0`)
5. Không có chữ quá ngắn `< 0.09s` (`SHORT_W = 0`)
6. Không có khoảng lặng `> 1.45s` giữa hai chữ trong cùng 1 dòng (`INTRA_GAP = 0`)
7. Không có vòng lặp hallucination Whisper (`>= 5` từ trùng liên tiếp)
8. Không dính lỗi chính tả ASR đã biết (`jaga`, `jugger`, `ashma`, `egg number`, `brom`, `what fairs`, `soda`, `car go`, ...)
9. Đủ số lượng từ hát (`>= 65` từ/bài)

## Bảng kết quả chi tiết

| # | Trạng thái | Bài hát | Câu / Từ | Khoảng hát | Lỗi |
|---|---|---|---|---|---|
| 1 | **PASS** | All Engines Go Theme Song (`all-engines-go-theme`) | 48L / 162W | `0.1s – 83.1s` / `86.2s` | — |
| 2 | **PASS** | What Brave Engines Do (`what-brave-engines-do`) | 17L / 98W | `13.1s – 87.6s` / `114.3s` | — |
| 3 | **PASS** | Good as New (`good-as-new`) | 44L / 179W | `7.3s – 114.5s` / `114.6s` | — |
| 4 | **PASS** | Welcome to Sodor (`welcome-to-sodor`) | 40L / 199W | `9.6s – 100.7s` / `102.0s` | — |
| 5 | **PASS** | You Can't Stop Me (`you-cant-stop-me`) | 35L / 196W | `7.3s – 106.8s` / `113.1s` | — |
| 6 | **PASS** | A Partner on the Rails (`partner-on-the-rails`) | 35L / 168W | `0.1s – 113.0s` / `120.2s` | — |
| 7 | **PASS** | I'm Gonna Chug (`im-gonna-chug`) | 24L / 149W | `7.6s – 140.1s` / `147.4s` | — |
| 8 | **PASS** | The Mail Delivery Song (`the-mail-delivery-song`) | 31L / 100W | `4.5s – 105.5s` / `112.0s` | — |
| 9 | **PASS** | On My Own (`on-my-own`) | 35L / 166W | `26.8s – 112.2s` / `115.1s` | — |
| 10 | **PASS** | Secret Agents (`secret-agents`) | 30L / 163W | `1.3s – 112.9s` / `116.0s` | — |
| 11 | **PASS** | Feet, Tailbone, Ribs, and Claws (`feet-tailbone-ribs-and-claws`) | 21L / 79W | `26.9s – 85.2s` / `91.0s` | — |
| 12 | **PASS** | Music is Everywhere (`music-is-everywhere`) | 34L / 145W | `7.7s – 99.4s` / `100.0s` | — |
| 13 | **PASS** | What's Awesome About This Place (`whats-awesome-about-this-place`) | 30L / 193W | `11.3s – 112.1s` / `113.1s` | — |
| 14 | **PASS** | Between You and Me (`between-you-and-me`) | 47L / 196W | `1.2s – 111.0s` / `111.0s` | — |
| 15 | **PASS** | The #1 Engine (`the-number-one-engine`) | 26L / 130W | `2.6s – 98.8s` / `111.0s` | — |
| 16 | **PASS** | Everyone is Afraid a Little (`everyone-is-afraid-a-little`) | 43L / 185W | `3.2s – 112.9s` / `115.1s` | — |
| 17 | **PASS** | If I Was A Super Train (`if-i-was-a-super-train`) | 45L / 207W | `10.9s – 120.6s` / `122.1s` | — |
| 18 | **PASS** | Knights of the Turntable (`knights-of-the-turntable`) | 45L / 246W | `3.9s – 116.7s` / `118.0s` | — |
| 19 | **PASS** | I Am Sure Feeling Lucky (`i-am-sure-feeling-lucky`) | 40L / 233W | `1.5s – 144.9s` / `145.0s` | — |
| 20 | **PASS** | Chasing Rainbows (`chasing-rainbows`) | 40L / 189W | `9.5s – 113.4s` / `117.5s` | — |
| 21 | **PASS** | A Christmas Wish (`a-christmas-wish`) | 24L / 137W | `0.1s – 106.3s` / `122.6s` | — |
| 22 | **PASS** | A Gift to Remember (`a-gift-to-remember`) | 25L / 137W | `2.4s – 107.6s` / `112.3s` | — |
| 23 | **PASS** | A Mistake is What it Takes (`a-mistake-is-what-it-takes`) | 25L / 124W | `1.0s – 86.6s` / `95.8s` | — |
| 24 | **PASS** | A Wish of Merry Christmas (`a-wish-of-merry-christmas`) | 43L / 187W | `7.0s – 116.8s` / `119.0s` | — |
| 25 | **PASS** | Are You Asleep Yet? (`are-you-asleep-yet`) | 33L / 142W | `0.1s – 110.8s` / `123.2s` | — |
| 26 | **PASS** | Blowing Off Steam (`blowing-off-steam`) | 37L / 168W | `24.8s – 113.2s` / `121.5s` | — |
| 27 | **PASS** | Building Better for Everybody (`building-better-for-everybody`) | 29L / 171W | `9.8s – 101.3s` / `102.8s` | — |
| 28 | **PASS** | Choo-Choo-Choose (`choo-choo-choose`) | 46L / 228W | `0.1s – 115.2s` / `115.3s` | — |
| 29 | **PASS** | Christmastime On The Rails (`christmastime-on-the-rails`) | 24L / 121W | `2.7s – 119.1s` / `132.9s` | — |
| 30 | **PASS** | Chugga-Chugga Snooze Snooze (`chugga-chugga-snooze-snooze`) | 17L / 79W | `7.1s – 131.9s` / `138.1s` | — |
| 31 | **PASS** | Do Your Best (`do-your-best`) | 52L / 272W | `1.9s – 118.2s` / `130.1s` | — |
| 32 | **PASS** | Fast to Go Slow (`fast-to-go-slow`) | 30L / 185W | `4.9s – 102.9s` / `105.0s` | — |
| 33 | **PASS** | Find a New Way (`find-a-new-way`) | 39L / 175W | `1.4s – 110.3s` / `111.2s` | — |
| 34 | **PASS** | Get on the Laugh Track (`get-on-the-laugh-track`) | 50L / 214W | `11.1s – 115.7s` / `126.5s` | — |
| 35 | **PASS** | Good Friends Will Help (`good-friends-will-help`) | 45L / 275W | `0.1s – 118.4s` / `130.3s` | — |
| 36 | **PASS** | Good Sports (`good-sports`) | 25L / 132W | `0.8s – 113.9s` / `114.4s` | — |
| 37 | **PASS** | Ho-Ho-Hold On Santa Claus (`ho-ho-hold-on-santa-claus`) | 30L / 153W | `2.6s – 112.0s` / `123.8s` | — |
| 38 | **PASS** | I Am A-Okay (`i-am-a-okay`) | 25L / 116W | `0.1s – 96.9s` / `122.3s` | — |
| 39 | **PASS** | I Wish (`i-wish`) | 27L / 141W | `1.6s – 101.3s` / `102.4s` | — |
| 40 | **PASS** | Instead (`instead`) | 38L / 176W | `6.4s – 117.0s` / `120.2s` | — |
| 41 | **PASS** | Make Things Right (`make-things-right`) | 37L / 175W | `0.7s – 106.9s` / `107.3s` | — |
| 42 | **PASS** | Nothing's Stopping Me Now! (`nothings-stopping-me-now`) | 40L / 190W | `0.1s – 100.9s` / `113.9s` | — |
| 43 | **PASS** | Quackity Quack (`quackity-quack`) | 35L / 161W | `1.4s – 101.9s` / `103.8s` | — |
| 44 | **PASS** | Railroad Races (`railroad-races`) | 41L / 203W | `1.3s – 99.5s` / `106.1s` | — |
| 45 | **PASS** | Sense of Sodor (`sense-of-sodor`) | 57L / 284W | `0.9s – 112.5s` / `123.7s` | — |
| 46 | **PASS** | Slow It On Down (`slow-it-on-down`) | 39L / 172W | `15.7s – 113.4s` / `116.2s` | — |
| 47 | **PASS** | Song of Sodor (`song-of-sodor`) | 40L / 193W | `0.1s – 114.8s` / `117.7s` | — |
| 48 | **PASS** | Spring Start (`spring-start`) | 69L / 329W | `0.1s – 119.0s` / `133.9s` | — |
| 49 | **PASS** | Stay on Track with Yourself (`stay-on-track-with-yourself`) | 24L / 125W | `0.1s – 119.2s` / `134.8s` | — |
| 50 | **PASS** | Stuff (`stuff`) | 26L / 131W | `17.4s – 104.6s` / `105.9s` | — |
| 51 | **PASS** | Surprise (`surprise`) | 34L / 168W | `0.1s – 118.8s` / `132.9s` | — |
| 52 | **PASS** | The Do-Over Dance (`the-do-over-dance`) | 52L / 207W | `0.1s – 110.3s` / `122.6s` | — |
| 53 | **PASS** | The True You (`the-true-you`) | 40L / 262W | `1.7s – 114.3s` / `126.9s` | — |
| 54 | **PASS** | The Waiting Game (`the-waiting-game`) | 32L / 154W | `11.4s – 102.7s` / `104.6s` | — |
| 55 | **PASS** | The World Has a Mind of Its Own (`the-world-has-a-mind-of-its-own`) | 32L / 173W | `7.4s – 114.3s` / `126.0s` | — |
| 56 | **PASS** | This Was Unexpected (`this-was-unexpected`) | 23L / 121W | `8.8s – 88.7s` / `102.9s` | — |
| 57 | **PASS** | Training Song (`training-song`) | 42L / 216W | `0.1s – 111.1s` / `115.3s` | — |
| 58 | **PASS** | What I See (`what-i-see`) | 47L / 286W | `2.1s – 121.2s` / `133.5s` | — |
| 59 | **PASS** | When I Go Fast (`when-i-go-fast`) | 50L / 271W | `0.1s – 113.9s` / `119.6s` | — |
| 60 | **PASS** | Worth Doing Right (`worth-doing-right`) | 35L / 161W | `0.1s – 99.1s` / `111.8s` | — |
