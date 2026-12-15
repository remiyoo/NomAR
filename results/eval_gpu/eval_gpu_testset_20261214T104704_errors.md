# Phân tích lỗi — data/test-set/Label.txt

Trạng thái: **UNVERIFIED** (nhãn UNVERIFIED nên đây chỉ là phân tích tham khảo).

Ảnh: 90 · ký tự GT: 13374 · thao tác sửa: 4423 (thay thế 2429, chèn 161, xóa 1833) · CER raw ≈ 33.07%

Tỷ lệ thao tác: thay thế 54.9% · xóa 41.4% · chèn 3.6%.
Thay thế (ký tự GT bị đọc thành ký tự khác) là nhóm lớn nhất. Xóa (ký tự GT không có trong dự đoán) có thể do bỏ sót khi phát hiện hoặc khi nhận dạng; số liệu này không tách được hai nguyên nhân. Chèn (ký tự thừa) có thể do khung nhiễu hoặc tách dòng sai.

## Cặp nhầm lẫn phổ biến (GT → dự đoán; chỉ thao tác thay thế)

| GT | dự đoán | số lần |
|---|---|---|
| 爲 | 為 | 132 |
| 時 | 寺 | 42 |
| 參 | 参 | 38 |
| 入 | 八 | 23 |
| 名 | 各 | 21 |
| 與 | 典 | 18 |
| 免 | 光 | 18 |
| 而 | 面 | 15 |
| 𭓇 | 学 | 15 |
| 賜 | 赐 | 13 |
| 徃 | 往 | 13 |
| 䄇 | 程 | 12 |
| 旨 | 肯 | 12 |
| 䘮 | 丧 | 12 |
| 徒 | 徙 | 12 |
| 歸 | 帰 | 12 |
| 勞 | 劳 | 12 |
| 貶 | 聚 | 12 |
| 眾 | 泉 | 11 |
| 六 | 大 | 11 |
| 鎮 | 镇 | 11 |
| 凣 | 九 | 11 |
| 堅 | 坚 | 11 |
| 監 | 监 | 10 |
| 佛 | 伏 | 10 |

## Ảnh có CER cao nhất

| CER ảnh | ảnh | điều kiện | sub | ins | del |
|---|---|---|---|---|---|
| 64.2% | DVSKTT_ban_toan_III_13b_rotate.jpg | rotate | 11 | 2 | 84 |
| 63.6% | DVSKTT_ban_toan_III_13b_perspective.jpg | perspective | 16 | 0 | 80 |
| 61.6% | DVSKTT_ban_toan_III_13b_glare_noise.jpg | glare_noise | 27 | 7 | 59 |
| 61.6% | DVSKTT_ban_toan_III_13b.jpg | original | 29 | 8 | 56 |
| 60.3% | DVSKTT_ban_toan_III_13b_exposure.jpg | exposure | 11 | 6 | 74 |
| 58.9% | DVSKTT_ban_toan_III_13b_blur.jpg | blur | 25 | 3 | 61 |
| 57.6% | DVSKTT_ban_toan_III_12a_rotate.jpg | rotate | 18 | 1 | 79 |
| 51.2% | DVSKTT_ban_toan_III_12a_perspective.jpg | perspective | 12 | 5 | 70 |
| 50.6% | DVSKTT_ban_toan_III_12a_blur.jpg | blur | 30 | 3 | 53 |
| 48.2% | DVSKTT_ban_toan_III_12a_exposure.jpg | exposure | 21 | 5 | 56 |

## Số khung dự đoán khác số annotation (dấu hiệu lỗi phát hiện/tách dòng)

| ảnh | số annotation | số khung dự đoán |
|---|---|---|
| DVSKTT_ban_tuc_XIX_3a_exposure.jpg | 9 | 10 |
| DVSKTT_ban_tuc_XIX_3a_rotate.jpg | 9 | 10 |
| DVSKTT_thu_I_2b.jpg | 7 | 8 |
| DVSKTT_thu_I_2b_rotate.jpg | 7 | 8 |
| DVSKTT_thu_I_1b_rotate.jpg | 7 | 8 |
| DVSKTT_ban_tuc_XIX_2a.jpg | 9 | 10 |
| DVSKTT_ban_tuc_XIX_2a_blur.jpg | 9 | 10 |
| DVSKTT_ban_tuc_XIX_2a_exposure.jpg | 9 | 10 |
| DVSKTT_ban_tuc_XIX_2a_glare_noise.jpg | 9 | 10 |
| DVSKTT_ban_tuc_XIX_2a_perspective.jpg | 9 | 10 |
| DVSKTT_ban_tuc_XIX_2a_rotate.jpg | 9 | 10 |
| DVSKTT_ngoai_I_9a.jpg | 14 | 9 |
| DVSKTT_ngoai_I_9a_blur.jpg | 14 | 12 |
| DVSKTT_ngoai_I_9a_exposure.jpg | 14 | 10 |
| DVSKTT_ngoai_I_9a_glare_noise.jpg | 14 | 11 |
| DVSKTT_ngoai_I_9a_perspective.jpg | 14 | 13 |
| DVSKTT_ngoai_I_9a_rotate.jpg | 14 | 11 |
| DVSKTT_ban_tuc_XIX_23a.jpg | 12 | 11 |
| DVSKTT_ban_tuc_XIX_23a_blur.jpg | 12 | 9 |
| DVSKTT_ban_tuc_XIX_23a_exposure.jpg | 12 | 10 |
| DVSKTT_ban_tuc_XIX_23a_glare_noise.jpg | 12 | 11 |
| DVSKTT_ban_tuc_XIX_23a_perspective.jpg | 12 | 9 |
| DVSKTT_ban_tuc_XIX_23a_rotate.jpg | 12 | 9 |
| DVSKTT_ban_tuc_XIX_23b.jpg | 9 | 10 |
| DVSKTT_ban_tuc_XIX_23b_glare_noise.jpg | 9 | 10 |
| DVSKTT_ban_tuc_XIX_23b_rotate.jpg | 9 | 10 |
| DVSKTT_ban_tuc_XIX_26a.jpg | 11 | 14 |
| DVSKTT_ban_tuc_XIX_26a_blur.jpg | 11 | 13 |
| DVSKTT_ban_tuc_XIX_26a_exposure.jpg | 11 | 13 |
| DVSKTT_ban_tuc_XIX_26a_glare_noise.jpg | 11 | 14 |
| DVSKTT_ban_tuc_XIX_26a_perspective.jpg | 11 | 14 |
| DVSKTT_ban_tuc_XIX_26a_rotate.jpg | 11 | 13 |
| DVSKTT_ban_tuc_XIX_26b_rotate.jpg | 11 | 10 |
| DVSKTT_ban_tuc_XIX_31a.jpg | 9 | 10 |
| DVSKTT_ban_tuc_XIX_31a_exposure.jpg | 9 | 11 |
| DVSKTT_ban_tuc_XIX_31a_glare_noise.jpg | 9 | 10 |
| DVSKTT_ban_tuc_XIX_31a_rotate.jpg | 9 | 10 |
| DVSKTT_ban_toan_III_8a_blur.jpg | 15 | 13 |
| DVSKTT_ban_toan_III_8a_exposure.jpg | 15 | 16 |
| DVSKTT_ban_toan_III_8a_glare_noise.jpg | 15 | 14 |
| DVSKTT_ban_toan_III_8a_perspective.jpg | 15 | 12 |
| DVSKTT_ban_toan_III_8a_rotate.jpg | 15 | 13 |
| DVSKTT_ban_toan_III_12a.jpg | 21 | 17 |
| DVSKTT_ban_toan_III_12a_blur.jpg | 21 | 15 |
| DVSKTT_ban_toan_III_12a_exposure.jpg | 21 | 16 |
| DVSKTT_ban_toan_III_12a_glare_noise.jpg | 21 | 17 |
| DVSKTT_ban_toan_III_12a_perspective.jpg | 21 | 14 |
| DVSKTT_ban_toan_III_12a_rotate.jpg | 21 | 12 |
| DVSKTT_ban_toan_III_13b.jpg | 27 | 17 |
| DVSKTT_ban_toan_III_13b_blur.jpg | 27 | 15 |
| DVSKTT_ban_toan_III_13b_exposure.jpg | 27 | 13 |
| DVSKTT_ban_toan_III_13b_glare_noise.jpg | 27 | 18 |
| DVSKTT_ban_toan_III_13b_perspective.jpg | 27 | 9 |
| DVSKTT_ban_toan_III_13b_rotate.jpg | 27 | 10 |
| DVSKTT_ban_toan_III_14a.jpg | 12 | 11 |
| DVSKTT_ban_toan_III_14a_blur.jpg | 12 | 11 |
| DVSKTT_ban_toan_III_14a_glare_noise.jpg | 12 | 11 |
| DVSKTT_ban_toan_III_14a_perspective.jpg | 12 | 11 |
| DVSKTT_ban_toan_III_14a_rotate.jpg | 12 | 13 |

## Tác động của chuẩn hóa

Chênh lệch raw − nfkc_ws_han_s2t gộp **nhiều phép chuẩn hóa** (NFKC, bỏ khoảng trắng, chỉ giữ chữ Hán, giản→phồn). Số liệu này không tách riêng được phần giản/phồn; không diễn giải chênh lệch là lỗi giản/phồn thuần túy.

