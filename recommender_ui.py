import streamlit as st
import pandas as pd
import joblib
import os
import re

# Khai báo thư mục chứa mô hình và file data
MODEL_DIR = 'model'
DATA_PATH = os.path.join(MODEL_DIR, 'job_df.pkl')

# --- KHAI BÁO LOGIC CHUẨN HÓA VÀ PHÂN CẤP (PHẢI KHỚP VỚI data_processor.py) ---
SKILL_SYNONYM_MAP = {
    'website': 'web', 'web design': 'web', 'webapp': 'web',
    'app': 'mobile app', 'reactjs': 'react', 
    'postgres': 'postgresql', 'mysql server': 'mysql', 't-sql': 'sql',
}

# --- KHAI BÁO QUAN HỆ CHA-CON ---
PARENT_CHILD_MAP = {
    'mobile app': ['ios', 'android', 'swift', 'kotlin', 'flutter'], # Nếu tìm mobile app, tìm cả ios/android
    'web': ['frontend', 'backend', 'fullstack','php', 'react'],       # Nếu tìm web, tìm cả frontend/backend
}


# --- 1. TẢI MÔ HÌNH VÀ DATA (Đã thêm xử lý None) ---
@st.cache_resource
def load_model_components():
    """Tải tất cả các thành phần mô hình đã lưu từ thư mục model/."""
    try:
        cosine_sim = joblib.load(os.path.join(MODEL_DIR, 'cosine_sim.pkl'))
        tfidf = joblib.load(os.path.join(MODEL_DIR, 'tfidf_vectorizer.pkl'))
        df = joblib.load(DATA_PATH)
        indices = joblib.load(os.path.join(MODEL_DIR, 'indices.pkl'))
        
        # FIX: Thay thế giá trị rỗng/None bằng '---' để giao diện đẹp hơn
        df = df.fillna('---') 
        
        return cosine_sim, tfidf, df, indices
    except FileNotFoundError:
        st.error("LỖI: Không tìm thấy file mô hình (.pkl). Vui lòng chạy recommender_model.py trước.")
        return None, None, None, None

# --- 2. CHUẨN HÓA INPUT CỦA NGƯỜI DÙNG ---
def normalize_search_term(text):
    """Chuẩn hóa input của người dùng (lowercase, synonym) trước khi tìm kiếm."""
    text = text.strip().lower()
    return SKILL_SYNONYM_MAP.get(text, text)

# --- 3. HÀM GỢI Ý CHÍNH THỨC (Đã sửa logic lọc 0.0%) ---
def recommend_jobs_from_skill(search_term, cosine_sim, tfidf, df, indices, n=5):
    
    # 3.1. Chuẩn hóa Input
    normalized_term = normalize_search_term(search_term)
    
    # 3.2. Thiết lập danh sách tags cần tìm
    tags_to_search = set()
    
    if normalized_term in PARENT_CHILD_MAP:
        tags_to_search.add(normalized_term)
        for child in PARENT_CHILD_MAP[normalized_term]:
            tags_to_search.add(child)
    else:
        tags_to_search.add(normalized_term)

    # 3.3. Xây dựng Regex Pattern
    search_pattern = r'\b(' + '|'.join(re.escape(p) for p in tags_to_search) + r')\b'
    
    # 3.4. Tìm kiếm các Job có chứa bất kỳ tag nào trong Pattern
    matching_jobs_df = df[df['skill_string'].str.contains(search_pattern, case=False, regex=True)]

    if matching_jobs_df.empty:
        return pd.DataFrame([['Không tìm thấy công việc liên quan.']])

    # 3.5. Lấy Job đầu tiên làm Job "Gốc" (Seed Job)
    seed_index = matching_jobs_df.index.tolist()[0] 
    
    # 3.6. Tính điểm tương đồng từ Seed Job
    sim_scores = list(enumerate(cosine_sim[seed_index]))
    
    # LỌC: Chỉ giữ lại các tin có điểm tương đồng LỚN HƠN 0%
    filtered_scores = [
        (idx, score) for idx, score in sim_scores 
        if score > 0.001 and idx != seed_index
    ]

    # 3.7. Sắp xếp danh sách đã lọc và lấy Top N
    sim_scores_sorted = sorted(filtered_scores, key=lambda x: x[1], reverse=True)
    sim_scores_final = sim_scores_sorted[:n]

    if not sim_scores_final:
        return pd.DataFrame([['Không tìm thấy công việc tương đồng đủ tiêu chuẩn (Độ Tương đồng > 0.0%).']])

    # Lấy chỉ mục (index) từ danh sách ĐÃ LỌC VÀ SẮP XẾP CUỐI CÙNG
    job_indices = [i[0] for i in sim_scores_final]
    
    # Lấy dữ liệu job từ DataFrame gốc
    results = df[['title', 'company', 'url', 'salary', 'experience_req']].iloc[job_indices].copy() 

    # Đổi tên cột 'url' thành 'Link Job'
    results = results.rename(columns={'url': 'Link Job'})

    # Thêm cột điểm tương đồng từ danh sách ĐÃ LỌC CUỐI CÙNG
    results['similarity_score'] = [i[1] for i in sim_scores_final]
    results['similarity_score'] = (results['similarity_score'] * 100).round(2).astype(str) + '%'

    # 3.8. ĐỔI TÊN CỘT SANG TIẾNG VIỆT
    results = results.rename(columns={
        'title': 'Tên Công việc',
        'company': 'Công ty',
        'salary': 'Mức lương',
        'experience_req': 'KN Yêu cầu',
        'similarity_score': 'Độ Tương đồng',
    })
        
    return results[['Tên Công việc', 'Công ty', 'Mức lương', 'KN Yêu cầu', 'Độ Tương đồng', 'Link Job']]


# --- 4. GIAO DIỆN STREAMLIT ---
st.set_page_config(layout="wide")
st.title("🧑‍💻 Hệ thống Tìm Việc Thông Minh TLU (Demo)")
st.subheader("Kiểm tra Logic Chuẩn hóa và Phân cấp Kỹ năng")

cosine_sim, tfidf, df, indices = load_model_components()

if df is not None:
    sample_skills = ['mobile app', 'ios', 'android', 'web', 'website', 'sql', 'python']
    st.info(f"Các kỹ năng nên thử nghiệm: **{', '.join(sample_skills)}**")

    search_term = st.text_input(
        "Nhập Kỹ năng/Từ khóa muốn tìm kiếm (Kiểm tra ios/mobile app):", 
        key="search_input"
    )

    if st.button("Tìm kiếm & Gợi ý Công việc"):
        if search_term:
            with st.spinner('Đang tính toán ma trận tương đồng...'):
                recommendations = recommend_jobs_from_skill(
                    search_term, cosine_sim, tfidf, df, indices
                )
                
                st.markdown("---")
                st.success(f"Kết quả gợi ý dựa trên từ khóa: **{search_term}**")
                
                # SỬA LỖI CÚ PHÁP: Dùng cú pháp LinkColumn đơn giản nhất
                st.dataframe(
                    recommendations, 
                    use_container_width=True,
                    column_config={
                        # Cú pháp đơn giản nhất, chỉ truyền label (tên cột)
                        "Link Job": st.column_config.LinkColumn( 
                            "Link Job", # Tên cột
                            help="Nhấp vào link để truy cập Job Detail"
                        ),
                    },
                    # Thiết lập thứ tự các cột
                    column_order=(
                        "Tên Công việc", 
                        "Độ Tương đồng", 
                        "Công ty", 
                        "Mức lương", 
                        "KN Yêu cầu",
                        "Link Job" # Cột này sẽ hiển thị URL nhưng là link
                    )
                )
        else:
            st.warning("Vui lòng nhập từ khóa tìm kiếm.")