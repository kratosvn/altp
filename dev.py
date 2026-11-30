"""Script chạy tạm Flask server để test API trên Postman trước Buổi B06 (create_app)."""
from flask import Flask
from backend.config import Config
from backend.core.extensions import init_db_schema, init_extensions
from backend.domains.auth import auth_bp

app = Flask(__name__)
app.config.from_object(Config)
init_db_schema()
init_extensions(app)
app.register_blueprint(auth_bp)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5002, debug=True)
