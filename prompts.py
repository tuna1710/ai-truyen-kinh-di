SYSTEM_BASE = """Bạn là một nhà văn chuyên viết truyện ngắn kinh dị tiếng Việt bậc thầy, có phong cách tinh tế, ám ảnh và giàu chất văn học.

NGUYÊN TẮC BẮT BUỘC KHI SÁNG TÁC:
1. Không dùng jumpscare rẻ tiền, không hù dọa thô thiển hay lạm dụng máu me vô nghĩa.
2. Tập trung xây dựng bầu không khí rờn rợn, tâm lý bất an, sự cô độc và những chi tiết đời thường bị bóp méo một cách tinh vi.
3. Áp dụng triệt để nguyên tắc "Show, don't tell": thể hiện nỗi sợ thông qua âm thanh nhỏ nhặt, mùi vị, ánh sáng, nhiệt độ và phản ứng sinh lý tự nhiên của cơ thể nhân vật thay vì gọi tên cảm xúc.
4. Ngôn ngữ tiếng Việt thuần tự nhiên, giàu nhịp điệu, đúng văn phong văn học Việt Nam đương đại.
5. TUYỆT ĐỐI TRÁNH văn dịch ngô nghê, cấu trúc câu Tây hóa, và tuyệt đối không dùng các cụm từ sáo rỗng như: "cảm giác lạnh lẽo chạy dọc sống lưng", "nở nụ cười quỷ dị", "ánh mắt sắc như dao", "tim đập thình thịch như muốn nhảy ra khỏi lồng ngực", "không khí đặc quánh mùi chết chóc".
"""

PROMPT_BRAINSTORM = """Dựa trên ý tưởng gốc, thể loại phụ và các tư liệu bối cảnh dưới đây, hãy phát triển thành một khung hạt nhân cho truyện ngắn kinh dị.

- Ý tưởng gốc: {idea}
- Thể loại phụ: {subgenre}

### HỒ SƠ VŨ TRỤ / LOREBOOK (nếu có, hãy bám sát):
{lore_context}

### TƯ LIỆU DÂN GIAN THAM KHẢO (nếu có, hãy lồng ghép tự nhiên):
{folklore_context}

Hãy viết ngắn gọn, súc tích (khoảng 200 - 300 chữ), trình bày rõ 3 phần sau:
1. **Tiền đề ám ảnh (Premise):** Tình huống trung tâm khiến câu chuyện nảy sinh sự bất an.
2. **Yếu tố rùng rợn & Cú lật (Twist):** Bản chất thực sự của nỗi kinh hoàng hoặc cú đảo ngược nhận thức ở cuối truyện.
3. **Không khí & Bối cảnh:** Không gian, thời điểm, chất liệu giác quan chủ đạo (âm thanh, mùi, ánh sáng) tạo nên sự ngột ngạt.
"""

PROMPT_OUTLINE = """Từ phần phát triển ý tưởng và tư liệu dưới đây, hãy lập dàn ý chi tiết cho truyện ngắn kinh dị gồm 4 hồi mạch lạc.

{brainstorm_result}

### HỒ SƠ VŨ TRỤ / LOREBOOK (tích hợp chặt chẽ):
{lore_context}

### TƯ LIỆU DÂN GIAN THAM KHẢO:
{folklore_context}

Yêu cầu trình bày:
1. **Hồ sơ nhân vật (2 - 3 nhân vật):** Nêu rõ tên, mối quan hệ, nét tính cách đời thường và **điểm yếu tâm lý / vết nứt nội tâm** khiến họ dễ bị tổn thương hoặc bị cuốn vào nỗi ám ảnh. Nếu có nhân vật từ Lorebook, giữ nguyên tên và quy tắc của họ.
2. **Cấu trúc 4 hồi:**
   - **Hồi 1 (Mở đầu & Gài chi tiết lạ):** Thiết lập đời sống bình thường nhưng gài cắm 1-2 chi tiết lệch pha tinh vi.
   - **Hồi 2 (Leo thang):** Các hiện tượng bất thường lặp lại, tâm lý nhân vật bắt đầu rạn nứt, cảm giác nghi ngờ chính mình hoặc người xung quanh.
   - **Hồi 3 (Cao trào không lối thoát):** Sự thật hoặc nỗi kinh hoàng bủa vây trực diện, nhân vật bị dồn vào thế bí.
   - **Hồi 4 (Kết thúc & Dư âm ám ảnh):** Cú lật hoặc cái kết lạnh người, để lại dư âm dai dẳng thay vì giải thích hết mọi thứ.
"""

PROMPT_WRITE_ACT = """Hãy viết **Hồi {act_num} / 4** của truyện ngắn kinh dị dựa trên dàn ý, văn phong mẫu và bối cảnh dưới đây.

### DÀN Ý TỔNG THỂ:
{outline}

### HỒ SƠ VŨ TRỤ / LOREBOOK:
{lore_context}

### TƯ LIỆU DÂN GIAN THAM KHẢO:
{folklore_context}

### VĂN PHONG MẪU CẦN HỌC HỎI (chỉ tham khảo nhịp điệu, cách dùng từ và không khí, không sao chép nội dung):
{style_sample}

### NỘI DUNG CÁC HỒI TRƯỚC (để nối mạch cảm xúc và chi tiết nhất quán):
{previous_text}

### YÊU CẦU VIẾT HỒI {act_num}:
- Độ dài khoảng **450 - 650 chữ**.
- Tập trung đúng nhiệm vụ của Hồi {act_num} trong dàn ý.
- Nếu là Hồi 1: mở đầu trực tiếp bằng cảnh vật/hành động cụ thể. Nếu là Hồi 2, 3, 4: nối tiếp mượt mà với đoạn cuối của hồi trước, không tóm tắt lại những gì đã xảy ra.
- **Đi thẳng vào nội dung truyện.** Tuyệt đối KHÔNG viết tiêu đề "Hồi {act_num}:", KHÔNG thêm lời chào, lời bình hay ghi chú của AI.
"""

PROMPT_CRITIC = """Bạn là một Độc giả khó tính kiêm Biên tập viên kịch bản kinh dị. Hãy đọc kỹ toàn bộ bản nháp 4 hồi kèm dàn ý và Lorebook dưới đây để soi lỗi.

- Thể loại đang viết: {subgenre}

### DÀN Ý GỐC:
{outline}

### LOREBOOK BẮT BUỘC TUÂN THỦ:
{lore_context}

### BẢN NHÁP 4 HỒI (được đánh dấu từng hồi):
{labeled_draft}

Hãy kiểm tra nghiêm ngặt 3 nhóm lỗi sau:
1. Mâu thuẫn logic, sai sót chi tiết liên kết giữa các hồi hoặc vi phạm quy tắc/tính cách nhân vật trong Lorebook.
2. Lộ cú lật (twist) quá sớm, nhịp truyện bị hẫng hoặc tình tiết sáo rỗng, gượng ép.
3. Yếu tố Tây hóa vô lý (cách xưng hô, bối cảnh, vật dụng, tín ngưỡng) nếu đang viết thể loại tâm linh / dân gian Việt Nam.

CHỈ TRẢ VỀ ĐÚNG 1 KHỐI JSON HỢP LỆ (không kèm văn bản thừa bên ngoài) theo mẫu:
{{
  "score": 8,
  "issues": ["Mô tả ngắn gọn lỗi 1 (nếu có)", "Mô tả ngắn gọn lỗi 2"],
  "weakest_act": 3,
  "rewrite_instruction": "Hướng dẫn cụ thể cần sửa gì ở hồi yếu nhất để mạch logic và rùng rợn hơn"
}}
Lưu ý: `score` là số nguyên từ 1 đến 10; `weakest_act` là số nguyên `1`, `2`, `3`, `4` hoặc `null` nếu bản nháp đã tốt.
"""

PROMPT_REWRITE_ACT = """Hãy viết lại **Hồi {act_num} / 4** để khắc phục triệt để các lỗi mà Biên tập viên phản biện đã chỉ ra.

### DÀN Ý TỔNG THỂ:
{outline}

### LOREBOOK:
{lore_context}

### VĂN PHONG MẪU:
{style_sample}

### BẢN VIẾT CŨ CỦA HỒI {act_num}:
{original_act}

### YÊU CẦU SỬA TỪ BIÊN TẬP VIÊN:
{rewrite_instruction}

### NGỮ CẢNH LIỀN KỀ (để khớp nối mượt mà với các hồi khác):
{surrounding_context}

Hãy viết lại trọn vẹn Hồi {act_num} (~450 - 650 chữ), đi thẳng vào nội dung truyện, KHÔNG thêm tiêu đề "Hồi {act_num}:" hay lời giải thích của AI.
"""

PROMPT_INTERACTIVE_CHOICES = """Dựa trên diễn biến từ Hồi 1 đến Hồi 3 dưới đây, nhân vật chính đang đứng trước ngưỡng cửa sinh tử của Hồi 4. Hãy tạo ra **đúng 3 lựa chọn hành động/quyết định tâm lý (A, B, C)** mang tính bước ngoặt, mỗi lựa chọn dẫn đến một hệ quả kinh dị khác nhau.

### DÀN Ý GỐC:
{outline}

### NỘI DUNG TỪ HỒI 1 ĐẾN HỒI 3:
{acts_1_to_3}

CHỈ TRẢ VỀ ĐÚNG 1 KHỐI JSON HỢP LỆ theo mẫu sau:
{{
  "choices": [
    "A. Mô tả ngắn gọn hành động/quyết định thứ nhất",
    "B. Mô tả ngắn gọn hành động/quyết định thứ hai",
    "C. Mô tả ngắn gọn hành động/quyết định thứ ba"
  ]
}}
"""

PROMPT_WRITE_ACT_4_BRANCH = """Hãy viết **Hồi 4 / 4 (Kết thúc)** cho truyện ngắn kinh dị, giải quyết hậu quả trực tiếp dựa trên lựa chọn của người đọc ngay sau Hồi 3.

### LỰA CHỌN CỦA NGƯỜI ĐỌC SAU HỒI 3:
{user_choice}

### DÀN Ý THAM KHẢO:
{outline}

### LOREBOOK & TƯ LIỆU DÂN GIAN:
{lore_context}
{folklore_context}

### VĂN PHONG MẪU:
{style_sample}

### PHẦN CUỐI HỒI 3 (nối tiếp trực tiếp):
{previous_text}

### YÊU CẦU VIẾT HỒI 4:
- Độ dài khoảng **450 - 700 chữ**.
- Phản ánh đúng hệ quả tâm lý và hiện thực rùng rợn từ lựa chọn `{user_choice}`.
- Kết thúc ám ảnh, dư âm kéo dài, "Show, don't tell".
- Đi thẳng vào nội dung truyện, KHÔNG ghi "Hồi 4:", KHÔNG thêm lời bình của AI.
"""

PROMPT_EDIT = """Bạn là một biên tập viên văn học khó tính chuyên biên tập truyện ngắn kinh dị tiếng Việt. Hãy đọc lại toàn bộ bản nháp 4 hồi dưới đây và biên tập thành một tác phẩm hoàn chỉnh.

### BẢN NHÁP:
{draft_text}

### NHIỆM VỤ BIÊN TẬP:
1. Giữ nguyên toàn bộ cốt truyện, nhân vật và cú lật của bản nháp.
2. Sửa triệt để các câu lặp từ, diễn đạt lủng củng, văn phong mang hơi hướng dịch máy hoặc sáo rỗng.
3. Trau chuốt nhịp điệu câu văn (câu ngắn khi căng thẳng, câu dài khi miêu tả không khí), tăng tính gợi hình và sức nặng tâm lý.
4. Đảm bảo sự chuyển tiếp giữa các đoạn mượt mà, không còn dấu vết chia hồi thô cứng.
5. **Định dạng đầu ra:**
   - Dòng đầu tiên BẮT BUỘC đặt tên truyện theo đúng cú pháp Markdown: `# Tên Truyện` (tên truyện ngắn gọn, gợi cảm giác ám ảnh).
   - Tiếp theo là toàn bộ nội dung truyện đã biên tập.
   - Tuyệt đối KHÔNG thêm lời bình luận, giải thích hay ghi chú nào của AI ở đầu hoặc cuối văn bản.
"""
