import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import joblib
import os

# 1. KHAI BÁO CÁC ĐƯỜNG DẪN & THƯ MỤC
MODEL_DIR = 'model'
PROCESSED_DATA_FILE = 'jobs_processed.csv'

# Đảm bảo thư mục model tồn tại để lưu file
if not os.path.exists(MODEL_DIR):
    os.makedirs(MODEL_DIR)

def build_and_save_model():
    print("--- 1. Bắt đầu xây dựng Mô hình... ---")
    
    # 1.1. Tải data sạch
    try:
        df = pd.read_csv(PROCESSED_DATA_FILE)
    except FileNotFoundError:
        print(f"LỖI: Không tìm thấy file {PROCESSED_DATA_FILE}. Vui lòng chạy data_processor.py trước.")
        return

    # 1.2. Chuẩn bị dữ liệu cho Vectorizer
    # Chuyển list skills (trong cột 'extracted_skills') thành chuỗi văn bản cho TF-IDF
    df['skill_string'] = df['extracted_skills'].astype(str).str.replace(r"[\[\],\']", '', regex=True)

    # 1.3. Tính toán TF-IDF (Vector hóa dữ liệu)
    tfidf = TfidfVectorizer(token_pattern=r'\w+') # token_pattern để nhận diện các skills có dấu cách
    tfidf_matrix = tfidf.fit_transform(df['skill_string'])
    
    # 1.4. Tính Ma trận Tương đồng (Cosine Similarity)
    cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)

    # 1.5. Tạo Series mapping Tiêu đề Job với chỉ mục (index)
    indices = pd.Series(df.index, index=df['title']).drop_duplicates()

    # --- 2. LƯU MÔ HÌNH VÀ CÁC THÀNH PHẦN (Persistence) ---
    print("--- 2. Lưu các thành phần Mô hình (dùng joblib)... ---")
    
    # Lưu Ma trận tương đồng (Cosine Sim)
    joblib.dump(cosine_sim, os.path.join(MODEL_DIR, 'cosine_sim.pkl'))
    
    # Lưu Bộ Vectorizer (tfidf) - Cần thiết để xử lý input mới
    joblib.dump(tfidf, os.path.join(MODEL_DIR, 'tfidf_vectorizer.pkl'))
    
    # Lưu Data gốc (DataFrame) để UI truy xuất kết quả
    joblib.dump(df, os.path.join(MODEL_DIR, 'job_df.pkl'))
    
    # Lưu Index mapping
    joblib.dump(indices, os.path.join(MODEL_DIR, 'indices.pkl'))
    
    print("✅ Mô hình đã được lưu thành công vào thư mục 'model/'.")

if __name__ == '__main__':
    build_and_save_model()