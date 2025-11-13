import scrapy # Import thư viện Scrapy, công cụ chính để xây dựng các spider (con nhện) cào dữ liệu

class TopcvSpiderSpider(scrapy.Spider): # Định nghĩa lớp Spider, kế thừa từ scrapy.Spider
    name = "topcv_spider" # Đặt tên cho spider, dùng để chạy spider bằng lệnh 'scrapy crawl topcv_spider'
    allowed_domains = ["topcv.vn"] # Thiết lập các domain mà spider được phép cào (tránh đi lạc)
    # URL ban đầu mà spider sẽ bắt đầu cào dữ liệu, trang tìm kiếm việc làm thực tập sinh
    start_urls = ["https://www.topcv.vn/tim-viec-lam-thuc-tap-sinh?type_keyword=1&sba=1"]

    def parse(self, response): # Hàm callback mặc định, xử lý phản hồi (response) từ start_urls
        # Selector CSS để chọn tất cả các block (div) chứa thông tin tóm tắt của một công việc
        JOBS_SELECTOR = "div.job-item-search-result" 
        # Selector cho phần tử <img> bên trong div.avatar (chứa title và alt)
        IMG_ELEMENT_SELECTOR = "div.avatar a img" 
        # Selector cho thẻ <a> bao bọc ảnh (chứa link URL)
        LINK_ELEMENT_SELECTOR = "div.avatar a" 

        for job in response.css(JOBS_SELECTOR): # Lặp qua từng block công việc tìm được
            # Selector XPath/CSS để lấy giá trị thuộc tính 'href' (link chi tiết) từ thẻ <a>
            JOB_LINK_SELECTOR = f"{LINK_ELEMENT_SELECTOR}::attr(href)"
            job_url = job.css(JOB_LINK_SELECTOR).get() # Lấy URL chi tiết của công việc

            # Selector để lấy thuộc tính 'title' (tên công việc) từ thẻ <img>
            JOB_TITLE_SELECTOR = f"{IMG_ELEMENT_SELECTOR}::attr(title)"
            job_title = job.css(JOB_TITLE_SELECTOR).get() # Lấy tên công việc

            # Selector để lấy thuộc tính 'alt' (tên công ty) từ thẻ <img>
            COMPANY_NAME_SELECTOR = f"{IMG_ELEMENT_SELECTOR}::attr(alt)"
            company_name = job.css(COMPANY_NAME_SELECTOR).get() # Lấy tên công ty

            if job_url: # Kiểm tra xem URL có tồn tại không
                yield response.follow( # Tạo một yêu cầu (request) mới để theo dõi link chi tiết công việc
                    job_url, 
                    callback=self.parse_job_detail, # Chỉ định hàm xử lý cho phản hồi của link này
                    # Truyền dữ liệu (title, company) sang hàm callback tiếp theo qua meta
                    meta={
                        'title': job_title.strip() if job_title else None, 
                        'company': company_name.strip() if company_name else None
                    }
                )

        # Selector CSS để lấy thuộc tính 'href' của thẻ <a> có rel='next' (link trang tiếp theo)
        NEXT_PAGE_SELECTOR = "a.page-link[rel='next']::attr(href)"
        next_page_url = response.css(NEXT_PAGE_SELECTOR).get() # Lấy URL của trang tiếp theo

        if next_page_url: # Nếu tìm thấy URL trang tiếp theo
            # Tạo một yêu cầu mới để cào trang tiếp theo và lặp lại hàm parse
            yield response.follow(next_page_url, callback=self.parse)

    def parse_job_detail(self, response): 
        
        # Hàm trợ giúp (Helper Function) sử dụng XPath vạn năng
        def get_info_by_title(title_text):
            """Tìm kiếm theo nội dung của tiêu đề (ví dụ: 'Mức lương') và lấy giá trị liền kề."""
            # XPath này tìm: div chứa text={title_text}, sau đó lấy tất cả text từ div kế tiếp.
            xpath_pattern = f'//div[contains(text(), "{title_text}")]/following-sibling::div[1]//text()'
            result = response.xpath(xpath_pattern).getall()
            # Làm sạch, nối các đoạn text lại (ví dụ: ["4", "-", "10", "triệu"] thành "4 - 10 triệu")
            return " ".join(r.strip() for r in result if r.strip())


        # Lấy lại dữ liệu đã truyền từ hàm parse qua meta
        title = response.meta.get('title') 
        company = response.meta.get('company')
        url = response.url

        # --- 1. SỬ DỤNG HÀM VẠN NĂNG CHO DỮ LIỆU CƠ BẢN ---
        
        # Bóc tách Lương (Sử dụng 'Mức lương' làm tiêu đề tìm kiếm)
        salary_clean = get_info_by_title('Mức lương')
        
        # Bóc tách Địa điểm (Sử dụng 'Địa điểm' làm tiêu đề tìm kiếm)
        location_clean = get_info_by_title('Địa điểm')
        
        # Bóc tách Kinh nghiệm Yêu cầu (Sử dụng 'Kinh nghiệm' làm tiêu đề tìm kiếm)
        experience_clean = get_info_by_title('Kinh nghiệm')

        # --- 2. SELECTOR DÙNG XPATH CHO MÔ TẢ & QUYỀN LỢI (Giữ nguyên logic cũ) ---
        DESCRIPTION_XPATH = '//h3[contains(text(), "Mô tả công việc")]/following-sibling::div[1]//text()'
        BENEFITS_XPATH = '//h3[contains(text(), "Quyền lợi")]/following-sibling::div[1]//text()'
        REQUIREMENTS_XPATH = '//h3[contains(text(), "Yêu cầu ứng viên")]/following-sibling::div[1]//text()'

        description_texts = response.xpath(DESCRIPTION_XPATH).getall() 
        description_clean = " ".join(text.strip() for text in description_texts if text.strip()) 

        benefits_texts = response.xpath(BENEFITS_XPATH).getall()
        benefits_clean = " ".join(text.strip() for text in benefits_texts if text.strip())

        requirements_texts = response.xpath(REQUIREMENTS_XPATH).getall()
        requirements_clean = " ".join(text.strip() for text in requirements_texts if text.strip())
        
        # Selector CSS để lấy text (các kỹ năng) từ các thẻ <a> trong phần kỹ năng
        SKILL_SELECTOR = "div.job-detail__body__right__skills a::text" 
        skills = response.css(SKILL_SELECTOR).getall() 
        skills_clean = [skill.strip() for skill in skills if skill.strip() and "Xem thêm" not in skill] 

        
        yield { 
            'title': title, 
            'company': company,
            'url': url, 
            'description': description_clean, 
            'requirements': requirements_clean, 
            'benefits': benefits_clean, 
            'skills_tags': skills_clean,
            # TRƯỜNG MỚI ĐÃ CẬP NHẬT
            'salary': salary_clean if salary_clean else None,
            'location': location_clean if location_clean else None,
            'experience_req': experience_clean if experience_clean else None
        }