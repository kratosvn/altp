"""auth_bp = Blueprint('auth', __name__). TODO: B04"""
from flask import Blueprint

auth_bp = Blueprint("auth", __name__)

from backend.domains.auth import register, login, logout, forgotpass

