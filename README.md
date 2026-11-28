# 🕯️ Xưởng Viết Truyện Ngắn Kinh Dị AI

Ứng dụng sáng tác truyện ngắn kinh dị tiếng Việt sử dụng các mô hình LLM mã nguồn mở thông qua **Ollama** và giao diện web **Gradio**, thiết kế theo kiến trúc **Portable** (chạy mượt trên cả **Google Colab T4 GPU** lẫn **offline trên máy tính cá nhân**).

---

## Tính năng chính
- **Quy trình sáng tác 4 bước chuyên sâu:**
  1. **Brainstorm:** Phát triển ý tưởng gốc thành tiền đề ám ảnh, cú lật (twist) và không khí chủ đạo.
  2. **Dàn ý 4 hồi:** Lập hồ sơ 2–3 nhân vật (kèm điểm yếu tâm lý) và chia cấu trúc 4 hồi chặt chẽ.
  3. **Viết nháp từng hồi:** Kết hợp văn phong mẫu từ `./data/style_samples/` và cửa sổ trượt ngữ cảnh để giữ mạch truyện liên tục.
  4. **Biên tập:** Chuẩn hóa văn phong tiếng Việt tự nhiên, loại bỏ từ sáo rỗng/văn dịch, đặt tên truyện và xuất file `.md`.
- **Lưu trữ bền vững & tách rời hạ tầng:** Toàn bộ văn mẫu và truyện xuất ra đi qua `./data` (hoặc biến môi trường `STORY_DATA_DIR`), không phụ thuộc cứng vào Google Drive API.

---

## Cách 1: Chạy trên Google Colab (T4 GPU miễn phí)

### Bước 1: Chuẩn bị thư mục trên Google Drive
1. Mở Google Drive của bạn (`MyDrive`).
2. (Tùy chọn) Tạo trước thư mục `AI_TruyenNgan/style_samples` nếu bạn muốn tải sẵn các file `.txt` hoặc `.md` chứa đoạn văn mẫu yêu thích vào đó. *(Nếu chưa tạo, Notebook sẽ tự động tạo giúp bạn).*

### Bước 2: Mở Notebook và bật T4 GPU
1. Truy cập Google Colab và mở file `colab_runner.ipynb` từ repo:
   `https://github.com/tuna1710/ai-truyen-kinh-di/blob/main/colab_runner.ipynb`
2. Chọn menu **Runtime (Thời gian chạy)** → **Change runtime type (Thay đổi loại thời gian chạy)** → chọn **T4 GPU** → **Save**.
3. Chạy lần lượt 3 cell từ trên xuống dưới:
   - **Cell 1:** Mount Google Drive, clone repo và tạo symlink `./data` trỏ về `MyDrive/AI_TruyenNgan`.
   - **Cell 2:** Cài đặt Ollama và tải mô hình (mặc định `gemma4:12b`, bạn có thể đổi sang `qwen3:14b`, `qwen3.5:9b`, `qwen3:8b`).
   - **Cell 3:** Cài thư viện và khởi chạy Gradio. Khi hoàn tất, bấm vào link `https://xxxx.gradio.live` để sử dụng.

Truyện hoàn chỉnh sẽ tự động lưu vào `MyDrive/AI_TruyenNgan/outputs/` trên Google Drive của bạn.

---

## Cách 2: Chạy Offline trên máy tính cá nhân

1. **Cài đặt Ollama:** Tải và cài đặt tại [ollama.com](https://ollama.com).
2. **Kéo mô hình về máy:**
   ```bash
   ollama pull gemma4:12b
   ```
3. **Clone repo & cài đặt thư viện Python:**
   ```bash
   git clone https://github.com/tuna1710/ai-truyen-kinh-di.git
   cd ai-truyen-kinh-di
   pip install -r requirements.txt
   ```
4. **Chạy ứng dụng:**
   ```bash
   python app.py
   ```
   Mở trình duyệt tại địa chỉ local hiển thị trên terminal (thường là `http://127.0.0.1:7860`).

### Tùy chỉnh qua biến môi trường (nếu cần)
- `STORY_DATA_DIR`: Đường dẫn thư mục dữ liệu (mặc định: `./data`).
- `OLLAMA_URL`: Endpoint Ollama API (mặc định: `http://127.0.0.1:11434/api/chat`).
- `MODEL_NAME`: Tên model mặc định hiển thị trên giao diện (mặc định: `gemma4:12b`).
