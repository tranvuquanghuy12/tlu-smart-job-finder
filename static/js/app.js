const searchButton = document.getElementById('searchButton');
const skillInput = document.getElementById('skillInput');
const loadingDiv = document.getElementById('loading');
const messageDiv = document.getElementById('message');
const jobTable = document.getElementById('jobTable');
const jobTableBody = document.getElementById('jobTableBody');

// Cổng API Flask của anh
const API_BASE_URL = 'http://127.0.0.1:5000';

searchButton.addEventListener('click', async () => {
    const skill = skillInput.value.trim();
    if (!skill) {
        messageDiv.textContent = 'Vui lòng nhập một kỹ năng.';
        return;
    }

    // Reset UI
    loadingDiv.classList.remove('hidden');
    jobTable.classList.add('hidden');
    jobTableBody.innerHTML = '';
    messageDiv.textContent = '';

    try {
        // 1. GỌI THẲNG API MODEL 1
        const response = await fetch(`${API_BASE_URL}/recommend?skill=${encodeURIComponent(skill)}`);
        
        // 2. Kiểm tra lỗi HTTP (404, 500)
        if (!response.ok) {
            throw new Error(`Lỗi API: ${response.status} ${response.statusText}`);
        }

        const jobs = await response.json(); // Nhận data (có thể là Array hoặc Object)

        // 3. FIX LOGIC: Kiểm tra kết quả
        if (Array.isArray(jobs) && jobs.length > 0) {
            renderJobTable(jobs);
        } else if (jobs.message || jobs.length === 0) {
            // TRƯỜNG HỢP KHÔNG TÌM THẤY: Data là mảng rỗng hoặc object báo lỗi
            messageDiv.textContent = `Không tìm thấy gợi ý nào cho kỹ năng "${skill}".`;
        } else {
            // Trường hợp JSON không mong đợi
            throw new Error("Phản hồi JSON không hợp lệ từ server.");
        }

    } catch (error) {
        console.error('Lỗi khi gọi API hoặc xử lý JSON:', error);
        messageDiv.textContent = 'Đã xảy ra lỗi khi kết nối hoặc xử lý dữ liệu. (Anh đã chạy "python api.py" chưa?)';
    } finally {
        loadingDiv.classList.add('hidden');
    }
});

function renderJobTable(jobs) {
    // Xóa tất cả các hàng cũ
    jobTableBody.innerHTML = ''; 
    jobTable.classList.remove('hidden');
    messageDiv.textContent = `✅ Kết quả gợi ý dựa trên từ khóa: ${skillInput.value.trim()}`;

    jobs.forEach(job => {
        const tr = document.createElement('tr');
        const similarityPercent = (job.similarity_score * 100).toFixed(2);
        
        const animationDuration = 5;
        
        const jobTitleHtml = `
            <div class="overflow-hidden whitespace-nowrap" style="max-width: 300px;">
                <a href="${job.url}" target="_blank" class="text-blue-600 hover:text-blue-800 font-medium">
                    <span class="inline-block hover:animate-marquee" style="animation-duration: ${animationDuration}s;">
                        ${job.title || 'N/A'}
                    </span>
                </a>
            </div>
        `;

        // SỬ DỤNG jobTitleHtml đã định nghĩa
        tr.innerHTML = `
            <td class="px-6 py-4 text-sm text-gray-800 w-3/12"> 
                ${jobTitleHtml}
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-600 w-3/12">${job.company || 'N/A'}</td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-600 w-1/12">${job.salary || '---'}</td>
            <td class="px-6 py-4 whitespace-nowrap text-sm font-bold text-right text-green-600 w-2/12">${similarityPercent}%</td>
        `;
        jobTableBody.appendChild(tr);
    });
}