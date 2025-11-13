import pandas as pd
import joblib
import os
import re
# ### <<<--- FIX 1: Sửa import, thêm render_template ---###
from flask import Flask, request, jsonify, render_template
# ### <<<--- FIX 2: Thêm CORS ---###
from flask_cors import CORS 

# --- 1. KHỞI TẠO FLASK APP ---
app = Flask(__name__)
# ### <<<--- FIX 3: Kích hoạt CORS ---###
CORS(app) 

# --- 2. KHAI BÁO CÁC BIẾN LOGIC ---
MODEL_DIR = 'model'
DATA_PATH = os.path.join(MODEL_DIR, 'job_df.pkl')

SKILL_SYNONYM_MAP = {
    'website': 'web', 'web design': 'web', 'webapp': 'web',
    'app': 'mobile app', 'reactjs': 'react', 
    'postgres': 'postgresql', 'mysql server': 'mysql', 't-sql': 'sql',
}
PARENT_CHILD_MAP = {
    'mobile app': ['ios', 'android', 'swift', 'kotlin', 'flutter'],
    'web': ['frontend', 'backend', 'fullstack','php', 'react'],
}

# --- 3. CÁC HÀM HỖ TRỢ ---
def load_model_components():
    """Tải tất cả các thành phần mô hình (chỉ chạy 1 lần khi server khởi động)."""
    try:
        g_cosine_sim = joblib.load(os.path.join(MODEL_DIR, 'cosine_sim.pkl'))
        g_tfidf = joblib.load(os.path.join(MODEL_DIR, 'tfidf_vectorizer.pkl'))
        g_df = joblib.load(DATA_PATH)
        g_df = g_df.fillna('---') 
        g_indices = joblib.load(os.path.join(MODEL_DIR, 'indices.pkl'))
        
        print("--- Tải mô hình thành công! Server sẵn sàng. ---")
        return g_cosine_sim, g_tfidf, g_df, g_indices
    except FileNotFoundError:
        print("LỖI NGHIÊM TRỌNG: Không tìm thấy file model/.pkl. Vui lòng chạy recommender_model.py trước.")
        return None, None, None, None

def normalize_search_term(text):
    text = text.strip().lower()
    return SKILL_SYNONYM_MAP.get(text, text)

def recommend_jobs_from_skill(search_term, cosine_sim, tfidf, df, indices, n=5):
    """Hàm logic gợi ý chính."""
    
    normalized_term = normalize_search_term(search_term)
    tags_to_search = set()
    
    if normalized_term in PARENT_CHILD_MAP:
        tags_to_search.add(normalized_term)
        for child in PARENT_CHILD_MAP[normalized_term]:
            tags_to_search.add(child)
    else:
        tags_to_search.add(normalized_term)

    search_pattern = r'\b(' + '|'.join(re.escape(p) for p in tags_to_search) + r')\b'
    matching_jobs_df = df[df['skill_string'].str.contains(search_pattern, case=False, regex=True)]

    if matching_jobs_df.empty:
        return None 

    seed_index = matching_jobs_df.index.tolist()[0] 
    sim_scores = list(enumerate(cosine_sim[seed_index]))
    
    filtered_scores = [
        (idx, score) for idx, score in sim_scores 
        if score > 0.001 and idx != seed_index
    ]

    sim_scores_sorted = sorted(filtered_scores, key=lambda x: x[1], reverse=True)
    sim_scores_final = sim_scores_sorted[:n]

    if not sim_scores_final:
        return None 

    job_indices = [i[0] for i in sim_scores_final]
    results = df[['title', 'company', 'url', 'salary', 'experience_req']].iloc[job_indices].copy() 
    results['similarity_score'] = [i[1] for i in sim_scores_final]
    
    return results

# --- 4. TẢI MÔ HÌNH LÊN BỘ NHỚ (Chạy 1 lần duy nhất) ---
cosine_sim, tfidf, df, indices = load_model_components()

# --- 5. ĐỊNH NGHĨA ENDPOINT API (Cổng cho Model 1) ---
@app.route('/recommend', methods=['GET'])
def recommend():
    """API Endpoint chính (Backend) cho Model 1."""
    
    skill = request.args.get('skill')
    
    if not skill:
        return jsonify({'error': 'Missing "skill" query parameter'}), 400
        
    if df is None:
         return jsonify({'error': 'Model is not loaded. Check server logs.'}), 500

    recommendations_df = recommend_jobs_from_skill(
        skill, cosine_sim, tfidf, df, indices
    )
    
    # Trả về JSON message nếu không tìm thấy (Frontend sẽ xử lý 'message')
    if recommendations_df is None or recommendations_df.empty:
        return jsonify({'message': 'No relevant jobs found.'}) 

    return recommendations_df.to_json(orient='records')

# ### <<<--- FIX 4: Di chuyển Route Trang chủ (/) LÊN TRÊN app.run() ---###
@app.route('/')
def home():
    """
    Phục vụ file test_model_1.html từ thư mục 'templates'
    Đây là trang chủ (Frontend) của anh.
    """
    # Flask tự động tìm file 'test_model_1.html' trong thư mục 'templates'
    return render_template('test_model_1.html') 

# --- 6. CHẠY SERVER ---
if __name__ == '__main__':
    # Chạy server ở cổng 5000
    app.run(host='0.0.0.0', port=5000, debug=True)
