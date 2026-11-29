# Nhật ký Human-AI collaboration

Môn SA&D chấm phần hợp tác người – AI (l00). Mỗi lần AI hỗ trợ phân tích hay thiết kế, ghi **thêm** một dòng: AI làm gì, người chỉnh gì, ai kiểm tra. Không sửa dòng cũ.

| Ngày | Công cụ | Việc AI làm | Phần người chỉnh / quyết định | Người kiểm tra |
|---|---|---|---|---|
| 2026-10-12 | Claude Code (Claude Opus 5.5) | Soạn nháp blueprint (joblens `docs/project-plan/14`), persona, danh sách UC và quan hệ, 10 đặc tả UC, user story + tiêu chí chấp nhận, NFR, 10 sơ đồ PlantUML (UC, miền, gói, ECB UC004/UC012, 3 trình tự, 2 máy trạng thái, triển khai), ADR-app 0001–0002, kịch bản `.feature` P0 | Hoang Le chọn hướng: thu hẹp phạm vi theo domain các môn, persona sinh viên IT, cách tương tác (tra cứu, dán CV, hệ thống chủ động, câu tự nhiên), không làm chatbot LLM. Phần còn lại **chưa được người kiểm tra** | <người kiểm tra> |
| 2026-11-29 | Claude Code (Claude Opus 5.5) | Cập nhật đặc tả UC001/002/004/006/011/012, user story, kịch bản UC001, 4 sơ đồ UML theo hướng mới (bỏ gộp tin trùng, thêm đãi ngộ và nguyện vọng); soạn ADR-app 0003; soạn tài liệu thiết kế (kiến trúc, CSDL + ERD, API, giao diện), kế hoạch kiểm thử, ma trận truy vết, kế hoạch làm việc, dàn ý báo cáo 7 chương; viết khung code API (FastAPI, Repository/Adapter/Strategy/circuit breaker), script gold mẫu, test đơn vị và step cho 5 file kịch bản chấp nhận | Hoang Le quyết định: bỏ gộp tin trùng, thêm nguyện vọng đãi ngộ, làm API trước Web sau, làm qua nhánh + PR. Phần còn lại **chưa được người kiểm tra** | <người kiểm tra> |
