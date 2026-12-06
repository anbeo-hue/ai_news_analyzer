"""/api/auth/*: đăng ký, đăng nhập, xem và sửa hồ sơ, đổi mật khẩu."""
from fastapi import APIRouter, Depends

from .. import deps
from ..schemas import LoginRequest, PasswordChange, ProfileUpdate, RegisterRequest
from ..services import auth

router = APIRouter(prefix="/api/auth", tags=["Đăng nhập"])


@router.post("/register", status_code=201)
def register(req: RegisterRequest, conn=Depends(deps.get_conn)):
    user = auth.register(conn, req.full_name, req.email, req.password)
    return {"token": auth.make_token(user["user_id"], deps.settings), "user": user}


@router.post("/login")
def login(req: LoginRequest, conn=Depends(deps.get_conn)):
    user = auth.login(conn, req.email, req.password)
    return {"token": auth.make_token(user["user_id"], deps.settings), "user": user}


@router.get("/me")
def me(user: dict = Depends(deps.current_user)):
    return {"user": user}


@router.put("/me")
def update_me(req: ProfileUpdate, user: dict = Depends(deps.current_user), conn=Depends(deps.get_conn)):
    """Chỉ sửa họ tên và avatar (đổi email, quyền, trạng thái không đi qua đây)."""
    return {"user": auth.update_profile(conn, user["user_id"], req.full_name, req.avatar or None)}


@router.put("/password")
def change_password(req: PasswordChange, user: dict = Depends(deps.current_user), conn=Depends(deps.get_conn)):
    auth.change_password(conn, user["user_id"], req.old_password, req.new_password)
    return {"ok": True}
