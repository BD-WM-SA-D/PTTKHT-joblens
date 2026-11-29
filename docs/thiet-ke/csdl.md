# Thiết kế CSDL ứng dụng (PostgreSQL, schema `app`)

Repo này sở hữu và ghi CSDL ứng dụng. Dữ liệu tin, kỹ năng, đãi ngộ, review **không** nằm ở đây: cổng chỉ đọc chúng từ lakehouse (Trino) hoặc gold mẫu. ERD: [`uml/erd-app.puml`](../../uml/erd-app.puml). Nguồn: blueprint mục 10.2, ADR-app 0002 (không lưu CV), ADR-app 0003 (nguyện vọng).

## 1. Bảng

### `user_account`

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `user_id` | `uuid` | PK | |
| `email` | `citext` | NOT NULL, UNIQUE | so khớp không phân biệt hoa thường |
| `password_hash` | `text` | NOT NULL | argon2id; không bao giờ lưu mật khẩu gốc |
| `role` | `text` | NOT NULL, CHECK in (`member`, `admin`), mặc định `member` | `admin` cho UC009 |
| `created_at` | `timestamptz` | NOT NULL, mặc định `now()` | |

### `skill_profile`

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `profile_id` | `uuid` | PK | |
| `user_id` | `uuid` | NOT NULL, UNIQUE, FK → `user_account` ON DELETE CASCADE | một người một hồ sơ (bản đầu) |
| `updated_at` | `timestamptz` | NOT NULL | |

### `profile_skill`

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `profile_id` | `uuid` | PK (1/2), FK → `skill_profile` ON DELETE CASCADE | |
| `skill_id` | `text` | PK (2/2), NOT NULL | khớp `gold.dim_skill.skill_id`; kiểm ở tầng service (không có FK sang lakehouse) |
| `source` | `text` | NOT NULL, CHECK in (`extracted`, `manual`) | |

Tối đa 50 dòng mỗi hồ sơ (BR-08) – kiểm ở service.

### `profile_preference` (mới – ADR-app 0003)

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `profile_id` | `uuid` | PK (1/2), FK → `skill_profile` ON DELETE CASCADE | |
| `benefit_group` | `text` | PK (2/2), CHECK in (`can_bang_cuoc_song`, `thiet_bi`, `thang_tien`, `phu_cap`, `dao_tao`) | giá trị theo nhóm của `silver.job_benefits` |

Tối đa 5 dòng mỗi hồ sơ (BR-18).

### `alert_subscription`

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `subscription_id` | `uuid` | PK | |
| `user_id` | `uuid` | NOT NULL, FK → `user_account` ON DELETE CASCADE | |
| `profile_id` | `uuid` | NOT NULL, FK → `skill_profile` ON DELETE CASCADE | |
| `status` | `text` | NOT NULL, CHECK in (`active`, `paused`, `deleted`) | máy trạng thái `uml/state-dang-ky-canh-bao.puml` |
| `created_at` | `timestamptz` | NOT NULL | |

Tối đa 3 đăng ký chưa xóa mỗi người (BR-15). Mỗi thay đổi phát một message lên `app.alert_subscriptions.v1` (nguồn sự thật vẫn là bảng này).

### `notification`

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `notification_id` | `uuid` | PK | |
| `user_id` | `uuid` | NOT NULL, FK → `user_account` ON DELETE CASCADE | |
| `job_uid` | `char(40)` | NOT NULL | khóa tin (lakehouse) |
| `matched_skills` | `text[]` | NOT NULL | |
| `is_read` | `boolean` | NOT NULL, mặc định `false` | |
| `created_at` | `timestamptz` | NOT NULL | |

UNIQUE (`user_id`, `job_uid`) – không hai thông báo cho cùng một tin (BR-16).

## 2. Chỉ mục

| Bảng | Chỉ mục | Phục vụ |
|---|---|---|
| `notification` | (`user_id`, `is_read`, `created_at` DESC) | danh sách thông báo chưa đọc (UC006) |
| `alert_subscription` | (`user_id`) WHERE `status` <> `deleted` | đếm giới hạn 3 đăng ký |

Các khóa chính và UNIQUE đã có chỉ mục.

## 3. DDL nháp

Bản chính thức sẽ là migration Alembic (việc C2). DDL dưới đây để duyệt thiết kế:

```sql
CREATE SCHEMA IF NOT EXISTS app;
CREATE EXTENSION IF NOT EXISTS citext;

CREATE TABLE app.user_account (
  user_id       uuid PRIMARY KEY,
  email         citext NOT NULL UNIQUE,
  password_hash text NOT NULL,
  role          text NOT NULL DEFAULT 'member' CHECK (role IN ('member', 'admin')),
  created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.skill_profile (
  profile_id uuid PRIMARY KEY,
  user_id    uuid NOT NULL UNIQUE REFERENCES app.user_account ON DELETE CASCADE,
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.profile_skill (
  profile_id uuid NOT NULL REFERENCES app.skill_profile ON DELETE CASCADE,
  skill_id   text NOT NULL,
  source     text NOT NULL CHECK (source IN ('extracted', 'manual')),
  PRIMARY KEY (profile_id, skill_id)
);

CREATE TABLE app.profile_preference (
  profile_id    uuid NOT NULL REFERENCES app.skill_profile ON DELETE CASCADE,
  benefit_group text NOT NULL CHECK (benefit_group IN ('can_bang_cuoc_song', 'thiet_bi', 'thang_tien', 'phu_cap', 'dao_tao')),
  PRIMARY KEY (profile_id, benefit_group)
);

CREATE TABLE app.alert_subscription (
  subscription_id uuid PRIMARY KEY,
  user_id         uuid NOT NULL REFERENCES app.user_account ON DELETE CASCADE,
  profile_id      uuid NOT NULL REFERENCES app.skill_profile ON DELETE CASCADE,
  status          text NOT NULL CHECK (status IN ('active', 'paused', 'deleted')),
  created_at      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON app.alert_subscription (user_id) WHERE status <> 'deleted';

CREATE TABLE app.notification (
  notification_id uuid PRIMARY KEY,
  user_id         uuid NOT NULL REFERENCES app.user_account ON DELETE CASCADE,
  job_uid         char(40) NOT NULL,
  matched_skills  text[] NOT NULL,
  is_read         boolean NOT NULL DEFAULT false,
  created_at      timestamptz NOT NULL DEFAULT now(),
  UNIQUE (user_id, job_uid)
);
CREATE INDEX ON app.notification (user_id, is_read, created_at DESC);
```

## 4. Không lưu ở đây

- Văn bản CV, đoạn mô tả bản thân (ADR-app 0002).
- Nội dung tin, kỹ năng của tin, đãi ngộ, review: đọc từ lakehouse theo contract trong repo joblens.
- Log nội dung request.

## 5. Việc mở

- Có cần lưu lịch sử hồ sơ (phiên bản) không: hiện không – ghi đè.
- Xóa tài khoản: cascade xóa hết (đúng tinh thần riêng tư); chưa có UC riêng.
