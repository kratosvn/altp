"""POST /api/auth/login, GET /api/auth/me, GET /, GET /auth. TODO: B05"""
from flask import jsonify, redirect, render_template, request, session
from backend.core.extensions import get_db
from backend.core.security import check_password, login_required
from . import auth_bp



#1.API ĐĂNG NHẬP: POST /api/auth/login


@auth_bp.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    # [FIX 1] Dùng `or ""` để tránh `None` bị ép thành chuỗi `"None"`, và `.lower()` đồng bộ với register.py
    username = str(data.get("username") or "").strip().lower()
    password = data.get("password") or ""

    if not username or not isinstance(password, str) or not password:
        return jsonify({
            "success": False,
            "error": "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.",
        }), 400

    conn = get_db()
    with conn.cursor() as cur:
        # [FIX 2] Bỏ INNER JOIN user_passwords (bảng không tồn tại), lấy thẳng password_hash từ bảng users
        cur.execute(
            """
            SELECT id, username, display_name, password_hash
            FROM users
            WHERE username = %s;
            """,
            (username,),
        )
        row = cur.fetchone()

    # Kiểm tra cả 2 trường hợp (không có user HOẶC sai mật khẩu) với cùng 1 thông báo
    if not row or not check_password(password, row[3]):
        return jsonify({
            "success": False,
            "error": "Tên đăng nhập hoặc mật khẩu không đúng.",
        }), 401

    user_id, db_username, db_display_name, _ = row
    display_name = db_display_name or db_username

    # Khởi tạo cookie phiên an toàn
    session.clear()
    session["user_id"] = user_id
    session["username"] = db_username
    session["display_name"] = display_name

    return jsonify({
        "success": True,
        "message": "Đăng nhập thành công.",
        "user": {
            "id": user_id,
            "username": db_username,
            "display_name": display_name,
        },
    }), 200



# 2. API KIỂM TRA PHIÊN: GET /api/auth/me

@auth_bp.route("/api/auth/me", methods=["GET"])
def get_current_user():
    """Frontend gọi khi tải trang để kiểm tra trạng thái đăng nhập (không gắn @login_required)."""
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({
            "logged_in": False,
            "user": None,
        }), 200

    return jsonify({
        "logged_in": True,
        "user": {
            "id": user_id,
            "username": session.get("username"),
            "display_name": session.get("display_name") or session.get("username"),
        },
    }), 200


# 3. ROUTE GIAO DIỆN: GET / & GET /auth

@auth_bp.route("/", methods=["GET"])
@login_required
def home_page():
    """Trang chủ trò chơi — chỉ cho phép vào khi đã có session hợp lệ."""
    return render_template(
        "index.html",
        username=session.get("username"),
        display_name=session.get("display_name"),
    )


@auth_bp.route("/auth", methods=["GET"])
def auth_page():
    """Trang đăng nhập/đăng ký — nếu đã đăng nhập sẵn thì đẩy thẳng về trang chủ."""
    if session.get("user_id"):
        return redirect("/")
    return render_template("auth.html")