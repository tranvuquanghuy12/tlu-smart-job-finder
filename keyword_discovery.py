import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
import re

# Khai báo file Input và Output
PROCESSED_DATA_FILE = 'jobs_unfiltered_text.csv' # File Input đã có cột 'unaccented_text' sạch
NGRAMS_FILE = 'top_ngrams.csv'

# 1. Load data đã được làm sạch
try:
    df = pd.read_csv(PROCESSED_DATA_FILE)
except FileNotFoundError:
    print(f"LỖI: Không tìm thấy file {PROCESSED_DATA_FILE}. Vui lòng chạy data_processor.py trước.")
    exit()

# BỘ TỪ DỪNG TIẾNG VIỆT VÀ THÊM 1 SỐ TỪ TIẾNG ANH PHỔ THÔNG (AGRRESSIVE) - Loại bỏ các từ không dấu gây nhiễu
ENGLISH_AND_VIETNAMESE_STOP_WORDS_AGGR = [
    'kinh', 'doanh', 'theo', 'trong', 'vấn', 'tại', 'của', 'giao', 'tiếp', 'động', 
    'việc', 'sinh', 'học', 'kỹ', 'năng', 'công', 'ty', 'sản', 'phẩm', 'khách', 'hàng',
    'báo', 'cáo', 'làm', 'cá', 'nhân', 'mới', 'lại', 'có', 'thể', 'với', 'nếu', 
    'sau', 'khi', 'cho', 'để', 'được', 'và', 'các', 'những', 'một', 'đó', 'chủ', 
    'đề', 'về', 'này', 'xuất', 'dịch', 'vụ', 'định', 'kỳ', 'tìm', 'kiếm', 'tốt','hơn','and','or','the','is','in','at','of','on','for','to','with',
    'a', 'an', 'by', 'as', 'from', 'that', 'this', 'it', 'be', 'are', 'tham gia', 'dung', 'trung', 'cao',
    'tin', 'hoc', 'tham', 'gia', 'phat', 'trien', 'phan', 'mem', 'lap', 'trinh', 'vien', 'thiet', 'ke', 'anh',
    'quan', 'cap', 'tinh', 'thu', 'quan', 'khai', 'cấp', 'chất', 'nhu', 'khai', 'nhanh', 'duy', 'gian', 'trang', 'mong', 'chi', 'ra',
    'nắm', 'khu', 'cung', 'ban', 'sắp'
]

# 2. Khởi tạo TF-IDF Vectorizer cho N-grams (Cụm 1 đến 3 từ)
# Giờ đây, chúng ta dùng bộ lọc kết hợp giữa English Stop Words và Aggressive Vietnamese Stop Words
tfidf_ngram = TfidfVectorizer(
    ngram_range=(1, 3), 
    stop_words=ENGLISH_AND_VIETNAMESE_STOP_WORDS_AGGR, # <-- SỬ DỤNG BỘ LỌC CƯỠNG CHẾ
    max_features=1000 
)

# 3. Vector hóa cột 'unaccented_text' (Cột văn bản đã được lọc dấu và làm sạch)
# Chúng ta đã đảm bảo cột này sạch ở file data_processor.py
try:
    tfidf_matrix = tfidf_ngram.fit_transform(df['unaccented_text'].astype(str))
except KeyError:
    print("LỖI CẤU TRÚC DỮ LIỆU: Không tìm thấy cột 'unaccented_text'. Vui lòng chạy data_processor.py phiên bản FIX mới nhất.")
    exit()

# 4. Tính tổng trọng số TF-IDF của mỗi cụm từ (Để tìm ra từ khóa Hot)
feature_names = tfidf_ngram.get_feature_names_out()
sum_tfidf = tfidf_matrix.sum(axis=0) 

# 5. Tạo DataFrame để xem kết quả và lưu
scores = []
for tag, score in zip(feature_names, sum_tfidf.flat):
    scores.append((tag, score))

results_df = pd.DataFrame(scores, columns=['N_gram', 'Score']).sort_values(by='Score', ascending=False)

# Lưu 100 cụm từ hàng đầu vào file CSV để Streamlit đọc
results_df.head(100).to_csv(NGRAMS_FILE, index=False, encoding='utf-8') 

print(f"✅ HOÀN TẤT! Đã tính TF-IDF N-gram và lưu {len(results_df.head(100))} từ khóa vào {NGRAMS_FILE}")
print("--- TOP 10 CỤM TỪ KỸ THUẬT CÓ TRỌNG SỐ CAO NHẤT ---")
print(results_df.head(10))