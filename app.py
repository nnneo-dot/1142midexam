from flask import Flask, render_template, request, redirect, url_for, session
import json
import os

app = Flask(__name__)
app.secret_key = "secret123"

FILE_PATH = "users.json"


def init_json_file(file_path):
    if not os.path.exists(file_path):
        data = {
            "users": [
                {
                    "username": "admin",
                    "email": "admin@example.com",
                    "password": "admin123",
                    "phone": "0912345678",
                    "birthdate": "1990-01-01"
                }
            ]
        }
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


def read_users(file_path):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"users": []}


def save_users(file_path, data):
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except:
        return False


def validate_register(form_data, users):
    username = form_data.get("username", "").strip()
    email = form_data.get("email", "").strip()
    password = form_data.get("password", "").strip()
    phone = form_data.get("phone", "").strip()
    birthdate = form_data.get("birthdate", "").strip()

    if not username or not email or not password or not birthdate:
        return {"success": False, "error": "帳號、Email、密碼、出生日期為必填"}

    if "@" not in email or "." not in email:
        return {"success": False, "error": "Email 格式錯誤"}

    if len(password) < 6 or len(password) > 16:
        return {"success": False, "error": "密碼長度需為 6~16 字元"}

    if phone != "":
        if len(phone) != 10 or not phone.isdigit() or not phone.startswith("09"):
            return {"success": False, "error": "電話需為 10 碼數字且以 09 開頭"}

    for u in users:
        if u["username"] == username:
            return {"success": False, "error": "帳號已被使用"}
        if u["email"] == email:
            return {"success": False, "error": "Email 已被使用"}

    return {
        "success": True,
        "data": {
            "username": username,
            "email": email,
            "password": password,
            "phone": phone,
            "birthdate": birthdate
        }
    }


def verify_login(email, password, users):
    for u in users:
        if u["email"] == email and u["password"] == password:
            return {"success": True, "data": u}
    return {"success": False, "error": "帳號或密碼錯誤"}


@app.template_filter("mask_phone")
def mask_phone(phone):
    if not phone or len(phone) < 6:
        return phone
    return phone[:4] + "*" * (len(phone) - 6) + phone[-2:]


@app.template_filter("format_tw_date")
def format_tw_date(date_str):
    try:
        parts = date_str.split("-")
        year = int(parts[0]) - 1911
        month = parts[1]
        day = parts[2]
        return f"民國{year}年{month}月{day}日"
    except:
        return date_str


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register_route():
    if request.method == "POST":
        data = read_users(FILE_PATH)
        result = validate_register(request.form, data["users"])
        if result["success"]:
            data["users"].append(result["data"])
            save_users(FILE_PATH, data)
            return redirect(url_for("login_route"))
        else:
            return redirect(url_for("error_route", message=result["error"]))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login_route():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()
        data = read_users(FILE_PATH)
        result = verify_login(email, password, data["users"])
        if result["success"]:
            session["username"] = result["data"]["username"]
            session["is_admin"] = (result["data"]["username"] == "admin")
            return redirect(url_for("announcement"))
        else:
            return redirect(url_for("error_route", message=result["error"]))
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/announcement")
def announcement():
    if "username" not in session:
        return redirect(url_for("error_route", message="請先登入"))
    return render_template("announcement.html")


@app.route("/profile", methods=["GET", "POST"])
def profile():
    if "username" not in session:
        return redirect(url_for("error_route", message="請先登入"))

    data = read_users(FILE_PATH)
    current_user = None
    for u in data["users"]:
        if u["username"] == session["username"]:
            current_user = u
            break

    if not current_user:
        return redirect(url_for("error_route", message="找不到使用者"))

    if request.method == "POST":
        new_email = request.form.get("email", "").strip()
        new_phone = request.form.get("phone", "").strip()
        new_birthdate = request.form.get("birthdate", "").strip()
        new_password = request.form.get("password", "").strip()

        if not new_email or "@" not in new_email or "." not in new_email:
            return redirect(url_for("error_route", message="Email 格式錯誤"))

        if new_phone != "":
            if len(new_phone) != 10 or not new_phone.isdigit() or not new_phone.startswith("09"):
                return redirect(url_for("error_route", message="電話需為 10 碼數字且以 09 開頭"))

        for u in data["users"]:
            if u["email"] == new_email and u["username"] != session["username"]:
                return redirect(url_for("error_route", message="Email 已被其他人使用"))

        if new_password != "" and (len(new_password) < 6 or len(new_password) > 16):
            return redirect(url_for("error_route", message="密碼長度需為 6~16 字元"))

        for u in data["users"]:
            if u["username"] == session["username"]:
                u["email"] = new_email
                u["phone"] = new_phone
                u["birthdate"] = new_birthdate
                if new_password != "":
                    u["password"] = new_password
                break

        save_users(FILE_PATH, data)
        return redirect(url_for("profile"))

    return render_template("profile.html", user=current_user)


@app.route("/users")
def users_list_route():
    if "username" not in session:
        return redirect(url_for("error_route", message="請先登入"))
    if not session.get("is_admin"):
        return redirect(url_for("error_route", message="沒有權限"))

    data = read_users(FILE_PATH)
    return render_template("users.html", users=data["users"])


@app.route("/users/<username>/edit", methods=["GET", "POST"])
def edit_user_route(username):
    if "username" not in session:
        return redirect(url_for("error_route", message="請先登入"))
    if not session.get("is_admin"):
        return redirect(url_for("error_route", message="沒有權限"))

    data = read_users(FILE_PATH)
    target = None
    for u in data["users"]:
        if u["username"] == username:
            target = u
            break

    if not target:
        return redirect(url_for("error_route", message="找不到該會員"))

    if request.method == "POST":
        new_phone = request.form.get("phone", "").strip()
        new_birthdate = request.form.get("birthdate", "").strip()
        new_password = request.form.get("password", "").strip()

        if new_phone != "":
            if len(new_phone) != 10 or not new_phone.isdigit() or not new_phone.startswith("09"):
                return redirect(url_for("error_route", message="電話需為 10 碼數字且以 09 開頭"))

        if new_password != "" and (len(new_password) < 6 or len(new_password) > 16):
            return redirect(url_for("error_route", message="密碼長度需為 6~16 字元"))

        for u in data["users"]:
            if u["username"] == username:
                u["phone"] = new_phone
                u["birthdate"] = new_birthdate
                if new_password != "":
                    u["password"] = new_password
                break

        save_users(FILE_PATH, data)
        return redirect(url_for("users_list_route"))

    return render_template("edit_user.html", user=target)


@app.route("/users/<username>/delete", methods=["POST"])
def delete_user_route(username):
    if "username" not in session:
        return redirect(url_for("error_route", message="請先登入"))
    if not session.get("is_admin"):
        return redirect(url_for("error_route", message="沒有權限"))
    if username == "admin":
        return redirect(url_for("error_route", message="不能刪除 admin 帳號"))
    if username == session["username"]:
        return redirect(url_for("error_route", message="不能刪除自己"))

    data = read_users(FILE_PATH)
    new_list = []
    for u in data["users"]:
        if u["username"] != username:
            new_list.append(u)
    data["users"] = new_list
    save_users(FILE_PATH, data)
    return redirect(url_for("users_list_route"))


@app.route("/error")
def error_route():
    message = request.args.get("message", "發生錯誤")
    return render_template("error.html", message=message)


if __name__ == "__main__":
    init_json_file(FILE_PATH)
    app.run(debug=True)
