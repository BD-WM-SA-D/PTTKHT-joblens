# Kịch bản chấp nhận

File `.feature` (Gherkin) cho các UC P0, viết theo tiêu chí chấp nhận trong `requirements/user-stories.md`. Chạy bằng `pytest-bdd` trên gold mẫu (chế độ local, NFR-07):

```bash
uv run pytest -q tests/acceptance
```

- Step definition: `conftest.py`. Mỗi file `test_ucXXX.py` nạp một file `.feature`.
- mining-service được thay bằng bản giả theo hợp đồng `mining.v1` (`tests/conftest.py`); bước "dịch vụ khai phá không chạy" bật chế độ lỗi để thử đường lùi.
- Bước "màn hình ghi …" được kiểm qua dữ liệu API mà Web dựa vào (ví dụ `mode: simple`, mã 409); khi có Web sẽ thêm kiểm thử giao diện.
- Chưa có step: `uc005_danh_gia_cong_ty.feature` (việc C9) và các UC P1.
