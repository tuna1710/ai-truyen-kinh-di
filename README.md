# 🕯️ Xưởng Viết Truyện Ngắn Kinh Dị AI v2.0

[![Open In Colab - Chạy Xưởng Truyện](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/tuna1710/ai-truyen-kinh-di/blob/main/colab_runner.ipynb)
[![Open In Colab - Train Văn Phong (Unsloth)](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/tuna1710/ai-truyen-kinh-di/blob/main/train_style.ipynb)

Hệ thống sáng tác truyện ngắn kinh dị tiếng Việt chuyên sâu sử dụng LLM mã nguồn mở qua **Ollama** và giao diện **Gradio**, thiết kế theo kiến trúc **Portable** (chạy mượt trên **Google Colab T4 GPU** kết hợp **Google Drive**, hoặc mang về chạy **Offline 100%** trên máy tính cá nhân).

---

## Tính năng nổi bật (v2.0)
1. **Quy trình sáng tác 4 bước + Critic Loop:** Brainstorm → Dàn ý 4 hồi → Viết nháp từng hồi (kèm cửa sổ trượt ngữ cảnh) → **Biên tập viên Phản biện (Critic)** soi lỗi logic/Lorebook/Tây hóa và tự động viết lại hồi yếu nhất → Biên tập văn học.
2. **Sổ tay Vũ trụ (Lorebook):** Quản lý nhân vật cố định, địa danh ma ám và quy tắc thế giới dưới dạng JSON ngay trên Web UI.
3. **Kho tư liệu Dân gian (RAG Folklore):** Đọc tài liệu `.txt`/`.md`, lập chỉ mục vector bằng `bge-m3` + `numpy` (tự fallback tìm từ khóa nếu chưa có `bge-m3`).
4. **Chế độ Truyện Tương Tác:** Dừng ở cuối Hồi 3, sinh 3 ngã rẽ sinh tử (A/B/C) hoặc cho phép bạn tự nhập hành động để viết tiếp Hồi 4.
5. **Xuất bản đa định dạng:** Tự động xuất cùng lúc **`.md`**, **`.docx`** (Word), và **`.epub`** (Kindle/điện thoại).
6. **Huấn luyện văn phong riêng (`train_style.ipynb`):** Fine-tune `Qwen3-8B` bằng Unsloth trên Colab T4 và xuất `.gguf` (`q4_k_m`) + `Modelfile` dùng cho Ollama.

---

## 1. Cấu trúc thư mục dữ liệu (`./data`)

Trên Google Colab, thư mục `MyDrive/AI_TruyenNgan/` trên Google Drive được symlink trực tiếp vào `./data/`:

```text
AI_TruyenNgan/ (hoặc ./data/ khi chạy offline)
├── style_samples/    # File .txt / .md làm văn phong mẫu
├── lorebook/         # File .json lưu nhân vật, địa danh, quy tắc vũ trụ
├── folklore/         # Tư liệu văn hóa, phong tục, truyền thuyết Việt Nam (.txt / .md)
├── folklore_index/   # Cache vector embeddings (index.npz + chunks.json)
├── datasets/         # File dữ liệu huấn luyện (.jsonl) cho train_style.ipynb
├── models_gguf/      # File .gguf & Modelfile sau khi train bằng Unsloth
└── outputs/          # Truyện xuất ra (.md, .docx, .epub)
```

---

## 2. Chạy trên Google Colab (T4 GPU miễn phí)

1. Bấm nút **Open In Colab** ở đầu trang để mở [`colab_runner.ipynb`](https://colab.research.google.com/github/tuna1710/ai-truyen-kinh-di/blob/main/colab_runner.ipynb).
2. Vào **Runtime → Change runtime type → T4 GPU → Save**.
3. Chạy lần lượt **3 Cell**:
   - **Cell 1:** Mount Google Drive, tạo các thư mục trong `MyDrive/AI_TruyenNgan`, clone repo và tạo symlink `./data`.
   - **Cell 2:** Cài đặt `zstd`, `pciutils`, Ollama, kéo model chính (mặc định `gemma4:12b`) + `bge-m3` (cho RAG). Nếu có `Modelfile` trong `models_gguf/`, hệ thống tự nạp model `my-horror-ai`.
   - **Cell 3:** Cài thư viện và mở link `https://xxxx.gradio.live`.

---

## 3. Hướng dẫn dùng Lorebook, RAG Folklore & Train Văn Phong

* **Lorebook (Tab 2):** Thêm nhân vật/địa danh/quy tắc ngay trên giao diện web; khi sáng tác ở Tab 1, tích chọn những thực thể muốn đưa vào truyện.
* **RAG Folklore (Tab 3):** Tải lên file `.txt`/`.md` hoặc dán đoạn tư liệu dân gian, sau đó bấm **"Cập nhật / Đánh chỉ mục RAG (bge-m3)"**.
* **Huấn luyện văn phong riêng (`train_style.ipynb`):**
  1. Chuẩn bị file `MyDrive/AI_TruyenNgan/datasets/horror_style.jsonl` theo định dạng mỗi dòng JSON:
     ```json
     {"instruction": "Yêu cầu viết...", "input": "Bối cảnh...", "output": "Đoạn văn mẫu của bạn..."}
     ```
     *(Nếu chưa có, Cell 1 của `train_style.ipynb` sẽ tự tạo file mẫu 5 dòng để bạn tham khảo).*
  2. Mở [`train_style.ipynb`](https://colab.research.google.com/github/tuna1710/ai-truyen-kinh-di/blob/main/train_style.ipynb) bằng nút **Open In Colab** ở trên, chọn **T4 GPU** và chạy hết 5 cell.
  3. Kết quả `.gguf` và `Modelfile` sẽ tự lưu vào `MyDrive/AI_TruyenNgan/models_gguf/`.

---

## 4. Chạy Offline 100% trên máy tính cá nhân

1. Cài đặt **Ollama** tại [ollama.com](https://ollama.com).
2. Kéo các mô hình cần thiết:
   ```bash
   ollama pull gemma4:12b
   ollama pull bge-m3
   ```
   *(Nếu bạn đã train model riêng và tải thư mục `models_gguf/` về `./data/models_gguf/`, chạy thêm: `cd data/models_gguf && ollama create my-horror-ai -f Modelfile`).*
3. Clone repo, cài thư viện và chạy:
   ```bash
   git clone https://github.com/tuna1710/ai-truyen-kinh-di.git
   cd ai-truyen-kinh-di
   pip install -r requirements.txt
   python app.py
   ```
4. Tùy chỉnh qua biến môi trường (nếu cần): `STORY_DATA_DIR`, `OLLAMA_URL`, `MODEL_NAME`.
