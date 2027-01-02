# KuriMusic — Báo cáo kiểm định phụ đề (93 bài hát HD)

- **Tổng số bài:** 93
- **ĐẠT chuẩn nghiêm khắc (PASS):** **93 / 93**
- **Cần rà soát lại (FAIL):** **0 / 93**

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
10. **Coverage Gate:** Không sót đoạn hát `>= 4` từ trong bất kỳ khoảng trống `>= 3.5s` / đầu / cuối nào so với `whisper_cache` (`MISS_START/GAP/END = 0`, `>= 80%` độ phủ từ)

## Bảng kết quả chi tiết

| # | Trạng thái | Bài hát | Câu / Từ | Khoảng hát | Lỗi |
|---|---|---|---|---|---|
| 1 | **PASS** | 崖の上のポニョ (Ponyo) (`gake-no-ue-no-ponyo`) | 32L / 104W | `5.7s – 149.2s` / `164.8s` | — |
| 2 | **PASS** | さんぽ (Sanpo — Totoro) (`sanpo`) | 30L / 89W | `20.0s – 145.4s` / `163.5s` | — |
| 3 | **PASS** | となりのトトロ (My Neighbor Totoro) (`tonari-no-totoro`) | 44L / 92W | `18.8s – 211.6s` / `253.5s` | — |
| 4 | **PASS** | いつでも誰かが (Pom Poko) (`itsudemo-dareka-ga`) | 72L / 191W | `4.0s – 325.2s` / `329.0s` | — |
| 5 | **PASS** | 君をのせて (Laputa) (`kimi-wo-nosete`) | 36L / 75W | `15.3s – 179.3s` / `197.0s` | — |
| 6 | **PASS** | カントリー・ロード (Country Road) (`country-road`) | 41L / 85W | `14.0s – 250.4s` / `262.5s` | — |
| 7 | **PASS** | おかあさん (Okaasan — Totoro) (`okaasan`) | 31L / 69W | `19.6s – 197.3s` / `236.5s` | — |
| 8 | **PASS** | いつも何度でも (Always With Me) (`itsumo-nando-demo`) | 31L / 108W | `0.5s – 179.0s` / `218.3s` | — |
| 9 | **PASS** | ルージュの伝言 (Rouge no Dengon) (`rouge-no-dengon`) | 21L / 81W | `19.5s – 160.8s` / `187.6s` | — |
| 10 | **PASS** | やさしさに包まれたなら (Kiki) (`yasashisa-ni-tsutsumareta-nara`) | 31L / 103W | `9.2s – 173.8s` / `193.7s` | — |
| 11 | **PASS** | 風になる (Become the Wind) (`kaze-ni-naru`) | 50L / 152W | `20.6s – 219.2s` / `276.9s` | — |
| 12 | **PASS** | まいご (Lost Child — Totoro) (`maigo`) | 29L / 96W | `14.5s – 175.9s` / `203.2s` | — |
| 13 | **PASS** | ねこバス (Catbus — Totoro) (`nekobus`) | 26L / 87W | `0.3s – 125.6s` / `129.2s` | — |
| 14 | **PASS** | 風のとおり道 (Path of the Wind) (`kaze-no-toorimichi`) | 29L / 105W | `16.4s – 170.6s` / `198.8s` | — |
| 15 | **PASS** | 世界の約束 (Howl's Moving Castle) (`sekai-no-yakusoku`) | 25L / 108W | `30.0s – 236.6s` / `272.4s` | — |
| 16 | **PASS** | もののけ姫 (Princess Mononoke) (`mononoke-hime`) | 20L / 71W | `23.5s – 164.6s` / `217.6s` | — |
| 17 | **PASS** | いのちの名前 (The Name of Life) (`inochi-no-namae`) | 28L / 105W | `11.4s – 158.7s` / `236.5s` | — |
| 18 | **PASS** | アリエッティズ・ソング (Arrietty) (`arriettys-song`) | 26L / 85W | `10.5s – 167.3s` / `209.8s` | — |
| 19 | **PASS** | 風の谷のナウシカ (Nausicaä) (`kaze-no-tani-no-nausicaa`) | 27L / 106W | `14.9s – 225.9s` / `247.7s` | — |
| 20 | **PASS** | ひまわりの家の輪舞曲 (Ponyo) (`himawari-no-ie-no-rondo`) | 35L / 118W | `5.7s – 192.0s` / `237.9s` | — |
| 21 | **PASS** | めぐる季節 (Changing Seasons — Kiki) (`meguru-kisetsu`) | 32L / 103W | `17.0s – 232.5s` / `263.5s` | — |
| 22 | **PASS** | わたしのこころ (My Heart — Kiki) (`watashi-no-kokoro`) | 26L / 101W | `31.0s – 171.2s` / `186.6s` | — |
| 23 | **PASS** | 魔法のぬくもり (Warmth of Magic — Kiki) (`mahou-no-nukumori`) | 25L / 94W | `35.2s – 186.8s` / `228.0s` | — |
| 24 | **PASS** | 朝ごはんの歌 (Breakfast Song) (`asagohan-no-uta`) | 33L / 98W | `9.5s – 160.8s` / `178.2s` | — |
| 25 | **PASS** | さよならの夏 (Summer of Farewells) (`sayonara-no-natsu`) | 26L / 149W | `1.5s – 273.4s` / `322.9s` | — |
| 26 | **PASS** | 春の風 (Spring Wind — Poppy Hill) (`haru-no-kaze`) | 31L / 144W | `14.3s – 260.5s` / `276.7s` | — |
| 27 | **PASS** | テルーの唄 (Therru's Song) (`teru-no-uta`) | 29L / 133W | `7.3s – 268.9s` / `298.7s` | — |
| 28 | **PASS** | 時の歌 (Song of Time — Earthsea) (`toki-no-uta`) | 27L / 145W | `6.2s – 279.3s` / `291.2s` | — |
| 29 | **PASS** | ひこうき雲 (Vapor Trail) (`hikoukigumo`) | 25L / 105W | `10.0s – 166.6s` / `204.6s` | — |
| 30 | **PASS** | いのちの記憶 (Princess Kaguya) (`inochi-no-kioku`) | 34L / 156W | `8.5s – 307.8s` / `337.0s` | — |
| 31 | **PASS** | 時には昔の話を (Porco Rosso) (`toki-ni-wa-mukashi-no-hanashi-wo`) | 31L / 102W | `13.0s – 209.2s` / `236.8s` | — |
| 32 | **PASS** | 愛は花、君はその種子 (Only Yesterday) (`ai-wa-hana-kimi-wa-sono-tane`) | 27L / 120W | `6.6s – 192.3s` / `212.5s` | — |
| 33 | **PASS** | 地球儀 (Spinning Globe) (`chikyuugi`) | 30L / 136W | `16.7s – 255.1s` / `306.9s` | — |
| 34 | **PASS** | ふたたび (Reprise — Spirited Away) (`futatabi`) | 29L / 85W | `3.9s – 279.5s` / `302.6s` | — |
| 35 | **PASS** | All Engines Go Theme Song (`all-engines-go-theme`) | 53L / 173W | `0.1s – 83.1s` / `86.2s` | — |
| 36 | **PASS** | What Brave Engines Do (`what-brave-engines-do`) | 17L / 98W | `13.1s – 87.6s` / `114.3s` | — |
| 37 | **PASS** | Good as New (`good-as-new`) | 44L / 179W | `7.3s – 114.5s` / `114.6s` | — |
| 38 | **PASS** | Welcome to Sodor (`welcome-to-sodor`) | 42L / 206W | `8.0s – 100.7s` / `102.0s` | — |
| 39 | **PASS** | You Can't Stop Me (`you-cant-stop-me`) | 36L / 196W | `7.3s – 106.8s` / `113.1s` | — |
| 40 | **PASS** | A Partner on the Rails (`partner-on-the-rails`) | 35L / 168W | `0.1s – 113.0s` / `120.2s` | — |
| 41 | **PASS** | I'm Gonna Chug (`im-gonna-chug`) | 27L / 149W | `7.6s – 140.1s` / `147.4s` | — |
| 42 | **PASS** | The Mail Delivery Song (`the-mail-delivery-song`) | 36L / 100W | `4.5s – 105.5s` / `112.0s` | — |
| 43 | **PASS** | On My Own (`on-my-own`) | 35L / 166W | `26.8s – 112.2s` / `115.1s` | — |
| 44 | **PASS** | Secret Agents (`secret-agents`) | 30L / 163W | `1.3s – 112.9s` / `116.0s` | — |
| 45 | **PASS** | Feet, Tailbone, Ribs, and Claws (`feet-tailbone-ribs-and-claws`) | 29L / 113W | `0.9s – 84.8s` / `91.0s` | — |
| 46 | **PASS** | Music is Everywhere (`music-is-everywhere`) | 38L / 145W | `7.7s – 99.4s` / `100.0s` | — |
| 47 | **PASS** | What's Awesome About This Place (`whats-awesome-about-this-place`) | 40L / 193W | `11.3s – 112.1s` / `113.1s` | — |
| 48 | **PASS** | Between You and Me (`between-you-and-me`) | 47L / 196W | `1.2s – 111.0s` / `111.0s` | — |
| 49 | **PASS** | The #1 Engine (`the-number-one-engine`) | 26L / 130W | `2.6s – 98.8s` / `111.0s` | — |
| 50 | **PASS** | Everyone is Afraid a Little (`everyone-is-afraid-a-little`) | 44L / 185W | `3.2s – 112.9s` / `115.1s` | — |
| 51 | **PASS** | If I Was A Super Train (`if-i-was-a-super-train`) | 45L / 207W | `10.9s – 120.6s` / `122.1s` | — |
| 52 | **PASS** | Knights of the Turntable (`knights-of-the-turntable`) | 50L / 246W | `3.9s – 116.7s` / `118.0s` | — |
| 53 | **PASS** | I Am Sure Feeling Lucky (`i-am-sure-feeling-lucky`) | 44L / 233W | `1.5s – 144.9s` / `145.0s` | — |
| 54 | **PASS** | Chasing Rainbows (`chasing-rainbows`) | 42L / 189W | `9.5s – 113.4s` / `117.5s` | — |
| 55 | **PASS** | A Christmas Wish (`a-christmas-wish`) | 24L / 137W | `0.1s – 106.3s` / `122.6s` | — |
| 56 | **PASS** | A Gift to Remember (`a-gift-to-remember`) | 28L / 137W | `2.4s – 107.6s` / `112.3s` | — |
| 57 | **PASS** | A Mistake is What it Takes (`a-mistake-is-what-it-takes`) | 27L / 135W | `1.0s – 93.6s` / `95.8s` | — |
| 58 | **PASS** | A Wish of Merry Christmas (`a-wish-of-merry-christmas`) | 50L / 194W | `7.0s – 116.8s` / `119.0s` | — |
| 59 | **PASS** | Are You Asleep Yet? (`are-you-asleep-yet`) | 35L / 142W | `0.1s – 110.8s` / `123.2s` | — |
| 60 | **PASS** | Blowing Off Steam (`blowing-off-steam`) | 37L / 168W | `24.8s – 113.2s` / `121.5s` | — |
| 61 | **PASS** | Building Better for Everybody (`building-better-for-everybody`) | 34L / 171W | `9.8s – 101.3s` / `102.8s` | — |
| 62 | **PASS** | Choo-Choo-Choose (`choo-choo-choose`) | 47L / 233W | `0.1s – 115.2s` / `115.3s` | — |
| 63 | **PASS** | Christmastime On The Rails (`christmastime-on-the-rails`) | 46L / 219W | `3.2s – 119.5s` / `132.9s` | — |
| 64 | **PASS** | Chugga-Chugga Snooze Snooze (`chugga-chugga-snooze-snooze`) | 23L / 97W | `7.5s – 131.0s` / `138.1s` | — |
| 65 | **PASS** | Do Your Best (`do-your-best`) | 52L / 272W | `1.9s – 118.2s` / `130.1s` | — |
| 66 | **PASS** | Fast to Go Slow (`fast-to-go-slow`) | 45L / 224W | `4.9s – 103.2s` / `105.0s` | — |
| 67 | **PASS** | Find a New Way (`find-a-new-way`) | 39L / 175W | `1.4s – 110.3s` / `111.2s` | — |
| 68 | **PASS** | Get on the Laugh Track (`get-on-the-laugh-track`) | 53L / 214W | `11.1s – 115.7s` / `126.5s` | — |
| 69 | **PASS** | Good Friends Will Help (`good-friends-will-help`) | 67L / 275W | `0.1s – 118.4s` / `130.3s` | — |
| 70 | **PASS** | Good Sports (`good-sports`) | 45L / 205W | `1.2s – 113.9s` / `114.4s` | — |
| 71 | **PASS** | Ho-Ho-Hold On Santa Claus (`ho-ho-hold-on-santa-claus`) | 54L / 290W | `3.3s – 112.6s` / `123.8s` | — |
| 72 | **PASS** | I Am A-Okay (`i-am-a-okay`) | 45L / 210W | `0.1s – 109.2s` / `122.3s` | — |
| 73 | **PASS** | I Wish (`i-wish`) | 35L / 192W | `1.6s – 101.5s` / `102.4s` | — |
| 74 | **PASS** | Instead (`instead`) | 41L / 176W | `6.4s – 117.0s` / `120.2s` | — |
| 75 | **PASS** | Make Things Right (`make-things-right`) | 41L / 175W | `0.7s – 106.9s` / `107.3s` | — |
| 76 | **PASS** | Nothing's Stopping Me Now! (`nothings-stopping-me-now`) | 40L / 190W | `0.1s – 100.9s` / `113.9s` | — |
| 77 | **PASS** | Quackity Quack (`quackity-quack`) | 38L / 161W | `1.4s – 101.9s` / `103.8s` | — |
| 78 | **PASS** | Sense of Sodor (`sense-of-sodor`) | 59L / 284W | `0.9s – 112.5s` / `123.7s` | — |
| 79 | **PASS** | Slow It On Down (`slow-it-on-down`) | 41L / 172W | `15.7s – 113.4s` / `116.2s` | — |
| 80 | **PASS** | Song of Sodor (`song-of-sodor`) | 40L / 192W | `0.1s – 114.8s` / `117.7s` | — |
| 81 | **PASS** | Spring Start (`spring-start`) | 79L / 329W | `0.1s – 119.0s` / `133.9s` | — |
| 82 | **PASS** | Stay on Track with Yourself (`stay-on-track-with-yourself`) | 48L / 264W | `0.1s – 120.9s` / `134.8s` | — |
| 83 | **PASS** | Stuff (`stuff`) | 27L / 131W | `17.4s – 104.6s` / `105.9s` | — |
| 84 | **PASS** | Surprise (`surprise`) | 48L / 168W | `0.1s – 118.8s` / `132.9s` | — |
| 85 | **PASS** | The Do-Over Dance (`the-do-over-dance`) | 55L / 207W | `0.1s – 110.3s` / `122.6s` | — |
| 86 | **PASS** | The True You (`the-true-you`) | 47L / 262W | `1.7s – 114.3s` / `126.9s` | — |
| 87 | **PASS** | The Waiting Game (`the-waiting-game`) | 36L / 154W | `11.4s – 102.7s` / `104.6s` | — |
| 88 | **PASS** | The World Has a Mind of Its Own (`the-world-has-a-mind-of-its-own`) | 37L / 173W | `7.4s – 114.3s` / `126.0s` | — |
| 89 | **PASS** | This Was Unexpected (`this-was-unexpected`) | 26L / 121W | `8.8s – 88.7s` / `102.9s` | — |
| 90 | **PASS** | Training Song (`training-song`) | 43L / 216W | `0.1s – 111.1s` / `115.3s` | — |
| 91 | **PASS** | What I See (`what-i-see`) | 51L / 286W | `2.1s – 121.2s` / `133.5s` | — |
| 92 | **PASS** | When I Go Fast (`when-i-go-fast`) | 51L / 271W | `0.1s – 113.9s` / `119.6s` | — |
| 93 | **PASS** | Worth Doing Right (`worth-doing-right`) | 36L / 161W | `0.1s – 99.1s` / `111.8s` | — |
