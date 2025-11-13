import json

JSON_FILE_PATH = 'job_scraper/jobs_intern.json'

try:
    with open(JSON_FILE_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)
    print("Thành công! File JSON hợp lệ.")
except json.JSONDecodeError as e:
    print(f"LỖI CẤU TRÚC JSON: {e}")
    print("Anh Huy, lỗi này chỉ ra vị trí chính xác của lỗi (dòng và cột).")
except FileNotFoundError:
    print("Lỗi: Không tìm thấy file.")