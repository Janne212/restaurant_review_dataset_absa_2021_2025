# Restaurant Review Dataset ABSA 2021-2025

> Bộ dữ liệu bài đánh giá nhà hàng thu thập từ Google Maps (2021-2025) tại thành phố Hồ Chí Minh, phục vụ bài toán **Aspect-Based Sentiment Analysis (ABSA)**

---

## Tổng quan

Đề tài xây dựng một bộ dữ liệu chất lượng cao gồm các bài đánh giá nhà hàng bằng tiếng Việt, được thu thập, làm sạch, cân bằng và gán nhãn nhằm phục vụ bài toán chính: **ABSA (Aspect-Based Sentiment Analysis):** Phân tích cảm xúc theo từng khía cạnh (món ăn, dịch vụ, không gian, giá cả, v.v.).

---

## Đặc điểm nổi bật

- Thu thập **tự động** từ Google Maps (URL crawling + Review crawling).
- Pipeline xử lý dữ liệu đầy đủ: thu thập → làm sạch → cân bằng → phân tích.
- Phân loại loại hình nhà hàng bằng **Prompt Engineering** với LLM (OpenRouter).
- Đánh giá chất lượng annotation qua chỉ số **IAA (Inter-Annotator Agreement)**.
- Dữ liệu được lưu trữ có cấu trúc theo từng giai đoạn xử lý.

- Dữ liệu được thu thập từ **Google Maps** phục vụ mục đích nghiên cứu học thuật.
- Phân loại venue_type sử dụng LLM thông qua **[OpenRouter](https://openrouter.ai)**.

---


## Pipeline xử lý dữ liệu

```
[Google Maps]
      │
      ▼
01_url_crawling               → Tìm kiếm & lưu URL nhà hàng                        → urls.csv
      │
      ▼
02_reviews_crawling           → Crawl review từ từng URL                           → raw_data.csv
      │                                                    
      ▼
venue_type_classify           → Phân loại loại hình nhà hàng                       → restaurants_classified.csv
      │                    bằng Prompt Engineering (LLM)
      ▼
03_data_cleaning              → Profiling, làm sạch,                               → cleaned_data.csv
      │                    chuẩn hóa, mapping venue_type               
      │
[Classify] ──► venue_type_classify → Phân loại loại hình nhà hàng     Input: restaurantname.csv
      │                              bằng Prompt Engineering (LLM)    → restaurants_classified.csv
      ▼
04_undersampling              → Cân bằng dữ liệu theo rating
      │
      ▼
[Annotation] ──► compute_iaa  → Đánh giá độ đồng thuận giữa annotators              → final_data.csv
      │
      ▼
05_exploratory_data_analysis  → EDA trên bộ dữ liệu hoàn chỉnh

```

## Mô tả chi tiết các Notebooks

### `01_url_crawling.ipynb`
Tìm kiếm danh sách nhà hàng trên Google Maps theo khu vực, trích xuất URL của từng cơ sở và lưu vào `data/interim/urls.csv`.

### `02_reviews_crawling.py`
Duyệt qua từng URL trong `urls.csv`, tự động điều hướng đến tab đánh giá, cuộn liên tục để tải đầy đủ bình luận và lưu vào `data/raw/raw_data.csv`.

### `03_data_cleaning_and_imputation.ipynb`
- **Data Profiling:** Thống kê tổng quan, phát hiện lỗi dữ liệu.
- **Data Cleaning:** Loại bỏ trùng lặp, xử lý giá trị thiếu, chuẩn hóa text.
- **Mapping venue_type:** Ghép `restaurants_classified.csv` vào dataset chính.

Trả về file cleaned_data.csv

### `04_undersampling.ipynb`
Cân bằng phân phối dữ liệu theo `rating` bằng kỹ thuật undersampling, tránh mất cân bằng nhãn ảnh hưởng đến chất lượng annotation và mô hình.

### `05_exploratory_data_analysis.ipynb`
EDA toàn diện trên `final_data.csv`: phân phối rating, độ dài review, phân bố venue_type, wordcloud, xu hướng theo thời gian.

### `venue_type_classify_openrouter.ipynb`
Sử dụng Prompt Engineering với LLM qua OpenRouter API để phân loại `venue_type` (quán ăn, nhà hàng, cafe, v.v.) từ tên nhà hàng trong `restaurantname.csv`. Kết quả xuất ra `restaurants_classified.csv`.

### `compute_iaa.py`
Tính toán chỉ số **Inter-Annotator Agreement (IAA)** - đo mức độ đồng thuận giữa các annotators nhằm đảm bảo chất lượng và độ tin cậy của nhãn annotation.

---

## Mô tả dữ liệu

| File | Mô tả | Giai đoạn |
|------|-------|-----------|
| `urls.csv` | URL Google Maps của từng nhà hàng | Interim |
| `raw_data.csv` | Review thô chưa qua xử lý | Raw |
| `restaurantname.csv` | Tên nhà hàng cần phân loại | Interim |
| `restaurants_classified.csv` | Tên + `venue_type` sau phân loại | Interim |
| `cleaned_data.csv` | Dữ liệu sau làm sạch & chuẩn hóa | Processed |
| `final_data.csv` | Dữ liệu hoàn chỉnh, sẵn sàng dùng | Processed |

---

## Tài liệu

| Tài liệu | Nội dung |
|----------|----------|
| `REPORT.docx` | Báo cáo toàn diện về đề tài |
| `CODEBOOK.docx` | Data Dictionary, giải thích rõ kiểu dữ liệu, miền giá trị và ý nghĩa của từng cột/nhãn |
| `DATASHEET FOR DATASET.docx` | Minh bạch hóa quy trình tạo dữ liệu |
| `Guideline.docx` | Hướng dẫn quy trình gắn nhãn cho annotators |

---

## Cấu hình

Để chạy `venue_type_classify_openrouter.ipynb`, cần cung cấp API key từ [OpenRouter](https://openrouter.ai):

```python
# Trong notebook, đặt API key:
OPENROUTER_API_KEY = "your_api_key_here"
```
Python version từ 3.10 trở đi.

---

## Thông tin liên hệ
Phan Thị Thùy Trang - 24521820@gm.uit.edu.vn

Nguyễn Minh Triết - 24521853@gm.uit.edu.vn