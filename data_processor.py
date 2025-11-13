import pandas as pd
import re
import validated_skills # Import file mà Streamlit đã tạo ra
import ast
import numpy as np

# --- 1. ĐỊNH NGHĨA CÁC BẢN ĐỒ VÀ DANH SÁCH CỐ ĐỊNH (EXPERT KNOWLEDGE) ---

# Danh sách kỹ năng nền tảng (Base Skills)
BASE_SKILLS_LIST = [
    'python', 'java', 'sql', 'javascript', 'react', 'angular', 'nodejs', 'spring', 
    'docker', 'kubernetes', 'cloud', 'aws', 'azure', 'machine learning', 
    'data science', 'git', 'ui', 'ux', 'web', 'mobile app', 'c++', 'c#', 'php'
]

# Bản đồ Đồng nghĩa (Synonym Map): Dùng để chuẩn hóa các biến thể (website -> web)
SKILL_SYNONYM_MAP = {
    'website': 'web', 'web design': 'web', 'webapp': 'web',
    'app': 'mobile app', 'postgres': 'postgresql', 'mysql server': 'mysql', 
    't-sql': 'sql', 'reactjs': 'react', 'deep learning': 'machine learning',
    'fullstack': 'web', 'frontend': 'web', 'backend': 'web',
    'data analysis': 'data science', 'big data': 'data science', 'bi': 'data science'
}

# Bản đồ Phân cấp (Hierarchy Map): Dùng để xác định quan hệ Cha-Con (ios là con của mobile app)
HIERARCHY_MAP = {
    'ios': 'mobile app',
    'android': 'mobile app',
    'swift': 'mobile app',
    'kotlin': 'mobile app',
}

# --- 2. HÀM LỌC TIẾNG VIỆT (TỪ CÓ DẤU) ---
# HÀM NÀY ĐƯỢC GIỮ LẠI VÀ CHỈ VIẾT MỘT LẦN!
def filter_vietnamese_words(text):
    """Giữ lại chỉ các từ tiếng Anh/kỹ thuật và loại bỏ từ có dấu để làm sạch."""
    if pd.isna(text):
        return ""
    
    text = str(text).lower()
    # Pattern cho tất cả các ký tự có dấu tiếng Việt phổ biến
    accented_chars_pattern = r'[áàảãạăằẳẵặâầẩẫậđéèẻẽẹêếềểễệíìỉĩịóòỏõọôốồổỗộơớờởỡợúùủũũụưứừửữựýỳỷỹỵ]'
    
    words = text.split()
    # Loại bỏ toàn bộ từ nếu nó chứa bất kỳ ký tự có dấu nào
    filtered_words = [word for word in words if not re.search(accented_chars_pattern, word)]
            
    return " ".join(filtered_words)


# --- 3. HÀM TẠO DANH SÁCH KỸ NĂNG CUỐI CÙNG ---
def get_final_skill_list():
    """Nối BASE list và VALIDATED list, sau đó chuẩn hóa về tên Canonical."""
    
    try:
        validated_list = [s.lower() for s in validated_skills.SKILLS_LIST]
    except (AttributeError, ImportError):
        validated_list = [] 

    combined_list = BASE_SKILLS_LIST + validated_list
    final_skill_set = set()

    for skill in combined_list:
        skill_key = skill.strip().lower()
        
        # Áp dụng Synonym Map
        canonical_name = SKILL_SYNONYM_MAP.get(skill_key, skill_key)
        final_skill_set.add(canonical_name)
        
    return list(final_skill_set)


# --- 4. HÀM TRÍCH XUẤT KỸ NĂNG CHÍNH (MULTI-TAGGING) ---
FINAL_SKILLS_LIST = get_final_skill_list()

def clean_and_extract_skills(description):
    """Trích xuất kỹ năng và áp dụng logic Đa nhãn (Multi-Tagging)."""
    if pd.isna(description):
        return []

    # Lọc bỏ từ có dấu (Chỉ giữ lại từ không dấu)
    text_filtered = filter_vietnamese_words(description)
    
    found_skills = set()
    
    # Áp dụng Trích xuất từ khóa từ FINAL_SKILLS_LIST
    for skill in FINAL_SKILLS_LIST:
        # Kiểm tra nếu từ khóa kỹ năng (đã chuẩn hóa) có trong mô tả đã lọc
        if re.search(r'\b' + re.escape(skill) + r'\b', text_filtered):
            found_skills.add(skill)
            
            # LOGIC ĐA NHÃN: Nếu tìm thấy tag con, thêm luôn tag cha
            if skill in HIERARCHY_MAP:
                found_skills.add(HIERARCHY_MAP[skill])
            
    return list(found_skills)


if __name__ == "__main__":
    # KHAI BÁO TÊN FILE
    UNFILTERED_TEXT_FILE = 'jobs_unfiltered_text.csv' 
    FINAL_PROCESSED_FILE = 'jobs_processed.csv'
    JSON_FILE_PATH = 'job_scraper/jobs_intern.jsonl'
    
    try:
        df = pd.read_json(JSON_FILE_PATH, lines=True)
    except Exception as e:
        print(f"Lỗi: Không thể đọc file {JSON_FILE_PATH}. Lỗi: {e}")
        exit()

    print(f"Tổng số tin tuyển dụng: {len(df)}")
    
    # 1. LÀM SẠCH VÀ TRÍCH XUẤT
    df['description'] = df['description'].astype(str)
    df['requirements'] = df['requirements'].astype(str)
    df['combined_text'] = df['description'] + ' ' + df['requirements']
    df.dropna(subset=['combined_text'], inplace=True)

    # --- FIX BƯỚC QUAN TRỌNG: TẠO CỘT VĂN BẢN ĐÃ LỌC DẤU ĐỂ CẤP NGUỒN CHO TF-IDF ---
    # Cột này dùng cho việc tính toán TF-IDF (Model 1)
    df['unaccented_text'] = df['combined_text'].apply(filter_vietnamese_words)
    
    # Trích xuất Kỹ năng
    df['extracted_skills'] = df['combined_text'].apply(clean_and_extract_skills)

    # 2. LƯU TẬP DỮ LIỆU KHÔNG LỌC (Cho Khám phá N-gram)
    # File này chứa text đã lọc dấu (unaccented_text) để keyword_discovery.py chỉ tập trung tính TF-IDF
    df.to_csv(UNFILTERED_TEXT_FILE, columns=['unaccented_text', 'extracted_skills'], index=False, encoding='utf-8')
    print(f"✅ Đã lưu tập dữ liệu KHÔNG LỌC ({len(df)} Jobs) vào {UNFILTERED_TEXT_FILE}")

    # 3. LỌC CHẤT LƯỢNG (Chỉ giữ lại các Job có ít nhất 1 skill IT)
    df_filtered = df[df['extracted_skills'].apply(lambda x: len(x) > 0)].copy()
    
    print(f"Số tin hợp lệ SAU KHI LỌC (Dùng cho Model): {len(df_filtered)}")
    
    # 4. LƯU KẾT QUẢ CUỐI CÙNG (Cho Model Training)
    # Chuyển list skills trong cột 'extracted_skills' thành chuỗi text cho TF-IDF
    df_filtered['skill_string'] = df_filtered['extracted_skills'].astype(str).str.replace(r"[\[\],\']", '', regex=True)
    df_filtered.to_csv(FINAL_PROCESSED_FILE, index=False, encoding='utf-8')
    print(f"✅ Đã lưu tập dữ liệu CHẤT LƯỢNG CAO ({len(df_filtered)} Jobs) vào {FINAL_PROCESSED_FILE}")