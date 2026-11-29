# UC012 – Nhận gợi ý việc làm

| | |
|---|---|
| **Actor chính** | Thành viên |
| **Actor phụ** | Dịch vụ khai phá (`mining-service`), Nền tảng dữ liệu (Trino) |
| **Mức** | P0 |
| **Mô tả** | Hệ thống chủ động đề xuất các tin đang mở phù hợp hồ sơ kỹ năng và nguyện vọng đãi ngộ, kèm lý do (kỹ năng khớp, kỹ năng thiếu, đãi ngộ khớp kèm câu trích từ tin) |
| **Quan hệ** | «include» Lấy hồ sơ kỹ năng; được mở rộng bởi UC013, UC006 |
| **Tiền điều kiện** | Đã đăng nhập; đã có hồ sơ kỹ năng (UC004) |
| **Hậu điều kiện** | Danh sách gợi ý hiển thị; không thay đổi dữ liệu |
| **User story** | US-03 |

## Luồng chính

1. Thành viên mở trang chủ hoặc trang Gợi ý.
2. Hệ thống lấy hồ sơ kỹ năng và nguyện vọng đãi ngộ (nếu có) của thành viên.
3. Hệ thống gửi danh sách kỹ năng và nguyện vọng tới dịch vụ khai phá (`POST /v1/recommend`, k = 10, `preferred_benefits`, kèm địa điểm nếu thành viên chọn).
4. Hệ thống lấy chi tiết các tin được gợi ý (tiêu đề, công ty, địa điểm, lương).
5. Hệ thống hiển thị 10 tin; mỗi tin ghi "khớp a/b kỹ năng", liệt kê kỹ năng khớp, kỹ năng còn thiếu và đãi ngộ khớp nguyện vọng kèm câu trích từ tin (ví dụ "Làm việc hybrid 2 ngày mỗi tuần").
6. Thành viên chọn một tin (→ UC011), xem khoảng trống kỹ năng (→ UC013), bật cảnh báo (→ UC006) hoặc đổi nguyện vọng ngay trên trang (quay lại bước 3).

## Luồng thay thế

- **2a. Chưa có hồ sơ:** hệ thống dẫn tới trang Hồ sơ kỹ năng (UC004).
- **3a. Dịch vụ khai phá không có/lỗi/quá 3 giây:** hệ thống đếm số kỹ năng trùng giữa hồ sơ và từng tin đang mở (`silver.job_skills`), xếp giảm dần (hòa thì tin có nhiều nguyện vọng khớp hơn trước – đọc `silver.job_benefits`, rồi tin mới hơn trước); ghi nhãn "chế độ đơn giản".
- **2b. Thành viên chưa chọn nguyện vọng:** gợi ý chỉ theo kỹ năng; trang hiện ô chọn nguyện vọng để thử.
- **5a. Ít hơn 10 tin có ít nhất 1 kỹ năng khớp:** hiển thị số tin có được và gợi ý thêm kỹ năng.

## Ngoại lệ

- **4a. Trino không phản hồi:** báo "Không tải được gợi ý, thử lại sau".

## Quy tắc nghiệp vụ

- BR-01 (chỉ tin đang mở), BR-02 (mỗi tin một kết quả).
- BR-09: Tin phải khớp ít nhất 1 kỹ năng mới được gợi ý; tin không khớp kỹ năng không được đưa lên chỉ nhờ đãi ngộ.
- BR-18: Nguyện vọng tối đa 5 nhóm, chọn trong: hybrid/remote (cân bằng cuộc sống), được cấp thiết bị, lộ trình thăng tiến, phụ cấp, đào tạo (ADR-app 0003).

## Dữ liệu

Gọi `POST /v1/recommend` (`mining.v1.yaml` 0.2.0 – trường `preferred_benefits`/`matched_benefits` đang chờ duyệt ở PR #3 repo joblens); đường lùi đọc `silver.job_skills`, `silver.job_postings`, `silver.job_benefits`; nguyện vọng đọc từ `app.profile_preference`. API cổng: `GET /api/recommendations`, `GET/PUT /api/profile/preferences`.

## NFR liên quan

NFR-01, NFR-03.
