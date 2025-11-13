import streamlit as st
import pandas as pd
import ast # Dùng để xử lý chuỗi python

# Giả định: File top_ngrams.csv đã được tạo bởi script khám phá từ khóa
NGRAMS_FILE = 'top_ngrams.csv'
OUTPUT_FILE = 'validated_skills.py'

def save_validated_skills(skills):
    """Lưu danh sách kỹ năng đã tích vào file Python để data_processor đọc."""
    try:
        # Ghi danh sách kỹ năng vào file validated_skills.py
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            f.write(f"SKILLS_LIST = {skills!r}\n")
        st.success(f"✅ Đã lưu {len(skills)} kỹ năng vào file {OUTPUT_FILE}!")
    except Exception as e:
        st.error(f"Lỗi khi lưu file: {e}")

# --- Cấu hình giao diện Streamlit ---
st.set_page_config(layout="wide", page_title="Kiểm duyệt Kỹ năng NCKH")
st.title("👑 Kiểm Duyệt Kỹ Năng Hot (N-grams)")
st.caption(f"Đang đọc dữ liệu N-grams từ file: {NGRAMS_FILE}")
st.markdown("---")

try:
    # Đảm bảo file top_ngrams.csv tồn tại (chạy keyword_discovery.py trước!)
    df_ngrams = pd.read_csv(NGRAMS_FILE)
    st.subheader(f"Top {len(df_ngrams)} N-grams cần duyệt:")

    # Hiển thị các checkbox trong form
    with st.form("skill_validation_form"):
        checked_skills = []
        col1, col2, col3, col4, col5 = st.columns(5)
        
        # Chia N-grams thành 5 cột để dễ duyệt
        for i, row in df_ngrams.iterrows():
            ngram = row['N_gram']
            col = [col1, col2, col3, col4, col5][i % 5]
            
            # st.checkbox trả về True/False. Nếu True, thêm vào danh sách.
            if col.checkbox(f"{ngram} (Score: {row['Score']:.2f})", key=ngram):
                checked_skills.append(ngram)

        st.markdown("---")
        # Nút nhấn để lưu kết quả
        submitted = st.form_submit_button("LƯU DANH SÁCH KỸ NĂNG ĐÃ CHỌN")

        if submitted:
            if checked_skills:
                # Gọi hàm lưu file khi nút được nhấn
                save_validated_skills(checked_skills)
            else:
                st.warning("Vui lòng chọn ít nhất một kỹ năng.")

except FileNotFoundError:
    st.error(f"LỖI: Không tìm thấy file {NGRAMS_FILE}. Vui lòng chạy keyword_discovery.py trước.")
    
# Gợi ý: Hướng dẫn cách để file keyword_discovery.py lưu ra top_ngrams.csv