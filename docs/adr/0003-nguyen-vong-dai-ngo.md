# ADR-app 0003 – Nguyện vọng đãi ngộ trong hồ sơ và bỏ gộp tin trùng

| | |
|---|---|
| **Trạng thái** | ĐỀ XUẤT – chờ nhóm SA&D duyệt |
| **Ngày** | 2026-11-29 |
| **Người soạn** | Hoang Le (nháp bằng Claude Code) – xem `docs/ai-log.md` |
| **Liên quan** | joblens PR #2 (bảng `silver.job_benefits`), joblens PR #3 (`mining.v1` 0.2.0: `preferred_benefits`, `matched_benefits`) |

## Bối cảnh

1. Persona chính (sinh viên năm cuối, fresher IT) không chỉ quan tâm "việc có hợp kỹ năng không" mà cả "có hybrid không, có được cấp máy không, có lộ trình lên senior không". Hồ sơ kỹ năng hiện chỉ có kỹ năng.
2. Dữ liệu đã có thể trả lời câu hỏi đó: dịch vụ khai phá nhận diện được nhóm đãi ngộ của từng tin (11 nhóm) và đề xuất bảng `silver.job_benefits`; API gợi ý có thêm trường nguyện vọng (không bắt buộc).
3. Các nhóm như lương, thưởng, bảo hiểm, nghỉ phép có ở phần lớn tin, nên dùng làm nguyện vọng gần như không đổi kết quả.
4. Tin đăng trùng giữa các trang rất ít; nhóm dữ liệu đã quyết định bỏ bước gộp tin trùng (`silver.job_dedup` không còn được ghi).

## Quyết định

1. **Hồ sơ có thêm nguyện vọng đãi ngộ:** tối đa 5 nhóm, chọn trong `can_bang_cuoc_song` (hybrid/remote, giờ linh hoạt, không OT), `thiet_bi`, `thang_tien`, `phu_cap`, `dao_tao`. Lưu ở bảng mới `app.profile_preference` (một dòng mỗi nhóm). Không bắt buộc.
2. **Gợi ý (UC012)** gửi nguyện vọng trong `preferred_benefits`, hiển thị `matched_benefits` (nhóm khớp kèm câu trích từ tin) làm lý do. Đường lùi: đếm kỹ năng trùng, hòa điểm thì tin có nhiều nguyện vọng khớp hơn đứng trước.
3. **Tìm kiếm (UC001)** có thêm bộ lọc đãi ngộ (tin phải có mọi nhóm đã chọn). Chi tiết tin (UC011) hiển thị nhóm đãi ngộ.
4. **Bỏ gộp tin trùng:** mỗi `job_uid` là một kết quả (BR-02 mới); BR-14, BR-16 đổi sang theo `job_uid`. Màn hình ghi nguồn tin.
5. Nhãn đãi ngộ là kết quả nhận diện tự động, có thể sai: giao diện ghi "tự động nhận diện" và luôn cho xem câu gốc.

## Phương án đã cân nhắc

| Phương án | Vì sao không chọn |
|---|---|
| Lưu nguyện vọng dạng cột JSON trong `skill_profile` | Khó ràng buộc giá trị hợp lệ và khó truy vấn; bảng riêng giữ được khóa chính (profile, nhóm) |
| Cho chọn cả 11 nhóm | Các nhóm phổ biến gần như không đổi thứ hạng, làm người dùng tưởng hệ thống đã lọc |
| Lọc cứng (chỉ hiện tin có đủ nguyện vọng) ở trang gợi ý | Dễ ra danh sách rỗng; xếp ưu tiên giữ được tin hợp kỹ năng. Lọc cứng chỉ dùng ở UC001, nơi người dùng chủ động chọn bộ lọc |

## Hệ quả

- CSDL ứng dụng thêm `app.profile_preference` (xem `docs/thiet-ke/csdl.md`).
- API cổng thêm `GET/PUT /api/profile/preferences`, tham số `benefits` cho `GET /api/jobs` (xem `docs/thiet-ke/api.md`).
- Đọc thêm `silver.job_benefits` (contract nháp – chờ joblens PR #2). Trước khi bảng có thật, gold mẫu sinh sẵn bảng này.
- Đặc tả UC001, UC002, UC004, UC006, UC011, UC012, user story US-03, US-09, kịch bản `uc001_tim_kiem.feature` và 4 sơ đồ UML đã sửa theo quyết định này.
