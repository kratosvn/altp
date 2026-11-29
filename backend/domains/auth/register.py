"""Auth Domain — Đăng ký tài khoản mới (POST /api/auth/register)."""

import psycopg2.extras
from flask import jsonify, request, session

from backend.core.extensions import get_db
from backend.core.security import hash_password
from backend.domains.auth import auth_bp


@auth_bp.route("/api/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    # [FIX 1] Dùng `or ""` để tránh crash AttributeError nếu client gửi giá trị null (None)
    username = str(data.get("username") or "").strip().lower()
    email = str(data.get("email") or "").strip().lower()
    display_name = str(data.get("display_name") or "").strip()
    password = data.get("password") or ""

    # [FIX 2] Bổ sung mã lỗi HTTP 400 cho các nhánh validate dữ liệu đầu vào
    if not username or not email or not password or not display_name:
        return (
            jsonify({"success": False, "error": "Vui lòng điền đầy đủ tất cả các thông tin!"}),
            400,
        )

    if len(username) < 3:
        return (
            jsonify({"success": False, "error": "Tên đăng nhập phải ít nhất 3 ký tự!"}),
            400,
        )
    if not isinstance(password, str) or len(password) < 6:
        return (
            jsonify({"success": False, "error": "Mật khẩu phải ít nhất 6 ký tự!"}),
            400,
        )

    conn = get_db()
    if not conn:
        return jsonify({"success": False, "error": "Lỗi kết nối database!"}), 500

    try:
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            # [FIX 3] Đổi `user_id` -> `id` cho khớp với khóa chính bảng `users` trong database.py
            cur.execute(
                "SELECT id FROM users WHERE username = %s OR email = %s",
                (username, email),
            )
            if cur.fetchone():
                # [FIX 2] Bổ sung mã lỗi HTTP 409 (Conflict) khi trùng username hoặc email
                return (
                    jsonify({"success": False, "error": "Tên đăng nhập hoặc email đã tồn tại!"}),
                    409,
                )

            # [FIX 4] Băm mật khẩu trước và INSERT trực tiếp vào bảng `users` theo đúng schema
            # trong database.py (cột `password_hash`, `display_name`, khóa chính `RETURNING id`).
            # Đã lược bỏ INSERT vào `user_passwords`, `rankings`, `user_wallets` vì database.py
            # đã gộp password_hash, balance, high_score, total_games, total_wins vào bảng `users`.
            hashed = hash_password(password)
            cur.execute(
                """
                INSERT INTO users (username, email, password_hash, display_name)
                VALUES (%s, %s, %s, %s)
                RETURNING id
                """,
                (username, email, hashed, display_name),
            )
            user_id = cur.fetchone()["id"]

            conn.commit()
            session["username"] = username
            session["user_id"] = user_id
            session["display_name"] = display_name
            # [FIX 2] Trả mã 201 Created khi tạo tài khoản mới thành công
            return (
                jsonify(
                    {
                        "success": True,
                        "user": {
                            "id": user_id,
                            "username": username,
                            "display_name": display_name,
                        },
                    }
                ),
                201,
            )
    except Exception as e:
        conn.rollback()
        print(f"❌ Lỗi register: {e}")
        return jsonify({"success": False, "error": f"Lỗi hệ thống: {str(e)}"}), 500
