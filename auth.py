
import streamlit as st
import hashlib
import requests


# ==========================================
# 1. CẤU HÌNH API ĐĂNG NHẬP
# ==========================================

API_LOGIN_URL = "https://nckh-api-x62w.onrender.com/api/dang-nhap"


# ==========================================
# 2. MÃ HÓA MẬT KHẨU (DÙNG CHO QUẢN LÝ LOCAL)
# ==========================================

def hash_password(password):
    return hashlib.sha256(
        password.encode("utf-8")
    ).hexdigest()


# ==========================================
# 3. KHỞI TẠO TÀI KHOẢN LOCAL
# ==========================================

def init_accounts():

    if "accounts" not in st.session_state:

        st.session_state["accounts"] = {
            "admin": {
                "password": hash_password("admin123"),
                "role": "Admin"
            },
            "user": {
                "password": hash_password("user123"),
                "role": "User"
            }
        }


# ==========================================
# 4. GỌI API ĐĂNG NHẬP
# ==========================================

def api_login(username, password):

    payload = {
        "tai_khoan": username,
        "mat_khau": password
    }

    try:
        response = requests.post(
            API_LOGIN_URL,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=20
        )

        try:
            data = response.json()
        except ValueError:
            return False, None, "API trả về dữ liệu không hợp lệ."

        if response.status_code == 200:

            if data.get("trang_thai") != "thanh_cong":
                return False, None, data.get(
                    "thong_bao",
                    "Đăng nhập không thành công."
                )

            api_role = str(data.get("quyen", "")).strip().lower()

            if api_role == "admin":
                role = "Admin"
            elif api_role == "user":
                role = "User"
            else:
                return False, None, "API trả về quyền không hợp lệ."

            return True, role, data.get(
                "thong_bao",
                "Đăng nhập thành công."
            )

        if response.status_code == 401:
            return False, None, data.get(
                "detail",
                "Sai tên đăng nhập hoặc mật khẩu."
            )

        return False, None, data.get(
            "detail",
            f"Lỗi API: HTTP {response.status_code}"
        )

    except requests.exceptions.Timeout:
        return False, None, "Máy chủ phản hồi quá lâu. Vui lòng thử lại."

    except requests.exceptions.ConnectionError:
        return False, None, "Không thể kết nối máy chủ API."

    except requests.exceptions.RequestException as e:
        return False, None, f"Lỗi kết nối API: {e}"


# ==========================================
# 5. CHỨC NĂNG ĐĂNG NHẬP
# ==========================================

def render_login():

    init_accounts()

    if "logged_in" not in st.session_state:
        st.session_state["logged_in"] = False

    if "user_role" not in st.session_state:
        st.session_state["user_role"] = None

    if "username" not in st.session_state:
        st.session_state["username"] = None

    if "show_admin" not in st.session_state:
        st.session_state["show_admin"] = False

    # Nếu đã đăng nhập
    if st.session_state["logged_in"]:

        st.sidebar.success(
            f"Đang đăng nhập: {st.session_state['username']}"
        )

        st.sidebar.caption(
            f"Quyền: {st.session_state['user_role']}"
        )

        if st.sidebar.button("Đăng xuất"):

            st.session_state["logged_in"] = False
            st.session_state["user_role"] = None
            st.session_state["username"] = None
            st.session_state["show_admin"] = False

            st.rerun()

        return st.session_state["user_role"]

    # Form đăng nhập
    with st.sidebar.expander("🔐 ĐĂNG NHẬP", expanded=True):

        with st.form("login_form"):

            username = st.text_input("Tên đăng nhập")

            password = st.text_input(
                "Mật khẩu",
                type="password"
            )

            submitted = st.form_submit_button(
                "Đăng nhập",
                use_container_width=True
            )

            if submitted:

                if not username.strip() or not password:
                    st.error("Vui lòng nhập đầy đủ tài khoản và mật khẩu.")

                else:
                    with st.spinner("Đang xác thực tài khoản..."):

                        success, role, message = api_login(
                            username.strip(),
                            password
                        )

                    if success:

                        st.session_state["logged_in"] = True
                        st.session_state["username"] = username.strip()
                        st.session_state["user_role"] = role
                        st.session_state["show_admin"] = (
                            role == "Admin"
                        )

                        st.rerun()

                    else:
                        st.error(message)

    return None


# ==========================================
# 6. KIỂM TRA QUYỀN ADMIN
# ==========================================

def is_admin():

    return (
        st.session_state.get("logged_in", False)
        and st.session_state.get("user_role") == "Admin"
    )


# ==========================================
# 7. KIỂM TRA ĐĂNG NHẬP
# ==========================================

def is_logged_in():

    return st.session_state.get("logged_in", False)


# ==========================================
# 8. LẤY DANH SÁCH TÀI KHOẢN LOCAL
# ==========================================

def get_accounts():

    init_accounts()

    return [
        {
            "Tên đăng nhập": username,
            "Vai trò": account["role"]
        }
        for username, account in st.session_state["accounts"].items()
    ]


# ==========================================
# 9. THÊM TÀI KHOẢN LOCAL
# ==========================================

def add_account(username, password, role="User"):

    init_accounts()

    username = username.strip()

    if not username or not password:
        return False, "Vui lòng nhập đầy đủ thông tin."

    if username in st.session_state["accounts"]:
        return False, "Tên đăng nhập đã tồn tại."

    if role not in ["Admin", "User"]:
        return False, "Vai trò không hợp lệ."

    st.session_state["accounts"][username] = {
        "password": hash_password(password),
        "role": role
    }

    return True, "Thêm tài khoản thành công."


# ==========================================
# 10. XÓA TÀI KHOẢN LOCAL
# ==========================================

def delete_account(username):

    init_accounts()

    accounts = st.session_state["accounts"]

    if username not in accounts:
        return False, "Tài khoản không tồn tại."

    if accounts[username]["role"] == "Admin":
        return False, "Không thể xóa tài khoản Admin."

    if username == st.session_state.get("username"):
        return False, "Không thể tự xóa tài khoản đang đăng nhập."

    del accounts[username]

    return True, "Đã xóa tài khoản thành công."
