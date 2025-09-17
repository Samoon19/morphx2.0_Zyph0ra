from flask import (
    Flask, render_template, request, redirect,
    url_for, session, jsonify, flash
)
from uuid import uuid4
from supabase import create_client, Client
from config import Config

# ── Flask Setup ─────────────────────────────────────────────
app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = app.config['SECRET_KEY']      # ✅ fixed key name

# ── Supabase Client ─────────────────────────────────────────
supabase: Client = create_client(
    app.config['SUPABASE_URL'],
    app.config['SUPABASE_KEY']
)

# ── Helpers ─────────────────────────────────────────────────
def fetch_posts():
    """Return all resources with their latest status + upvotes."""
    try:
        resources = supabase.table("resources").select("*").execute().data or []
        posts = []
        for r in resources:
            # Latest status
            status = supabase.table("status_updates") \
                .select("*") \
                .eq("resource_id", r["id"]) \
                .order("created_at", desc=True) \
                .limit(1).execute().data
            status = status[0] if status else {}

            # Upvote count
            upvotes = supabase.table("upvotes") \
                .select("id", count="exact") \
                .eq("resource_id", r["id"]).execute()
            upvote_count = getattr(upvotes, "count", len(upvotes.data or []))

            posts.append({
                "id": r["id"],
                "title": r["name"],
                "image_url": r.get("image_url", ""),
                "description": status.get("status_message", ""),
                "upvotes": upvote_count,
                "crowd": status.get("crowd_level", ""),
                "chips": status.get("chips_available", ""),
                "queue": status.get("queue_length", "")
            })
        return sorted(posts, key=lambda x: x["upvotes"], reverse=True)
    except Exception as e:
        print("fetch_posts error:", e)
        return []

def login_required(view):
    def wrapper(*a, **kw):
        if "username" not in session:
            flash("Please log in first.")
            return redirect(url_for("login"))
        return view(*a, **kw)
    wrapper.__name__ = view.__name__
    return wrapper

def admin_required(view):
    def wrapper(*a, **kw):
        if not session.get("is_admin"):
            flash("Admin access required.")
            return redirect(url_for("index"))
        return view(*a, **kw)
    wrapper.__name__ = view.__name__
    return wrapper


# __
# ── Routes ──────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html",
                           posts=fetch_posts(),
                           username=session.get("username"))

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["username"]
        password = request.form["password"]
        try:
            user = supabase.auth.sign_in_with_password(
                {"email": email, "password": password}
            )
            if user and getattr(user, "user", None):
                session["username"] = email
                session["user_id"] = user.user.id
                session["is_admin"] = False
                return redirect(url_for("profile"))
            flash("Invalid credentials.")
        except Exception as e:
            flash(str(e))
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["username"]
        password = request.form["password"]
        try:
            user = supabase.auth.sign_up(
                {"email": email, "password": password}
            )
            if user and getattr(user, "user", None):
                session["username"] = email
                session["user_id"] = user.user.id
                return redirect(url_for("profile"))
            flash("Registration failed.")
        except Exception as e:
            flash(str(e))
    return render_template("register.html")

@app.route("/profile")
@login_required
def profile():
    return render_template("profile.html", username=session["username"])

@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("Logged out.")
    return redirect(url_for("index"))

@app.route("/upvote", methods=["POST"])
@login_required
def upvote():
    resource_id = request.json.get("resource_id")
    user_id = session.get("user_id")
    try:
        # Prevent double upvote
        exists = supabase.table("upvotes") \
            .select("*").eq("resource_id", resource_id) \
            .eq("user_id", user_id).execute().data
        if exists:
            return jsonify({"error": "Already upvoted"}), 409

        supabase.table("upvotes").insert({
            "id": str(uuid4()),
            "resource_id": resource_id,
            "user_id": user_id
        }).execute()

        count = supabase.table("upvotes") \
            .select("id", count="exact") \
            .eq("resource_id", resource_id).execute()
        upvotes = getattr(count, "count", len(count.data or []))
        return jsonify({"success": True, "upvotes": upvotes})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/create_post", methods=["GET", "POST"])
@login_required
def create_post():
    if request.method == "POST":
        title = request.form["title"]
        description = request.form["description"]
        crowd = request.form["crowd"]
        chips = request.form["chips"]
        queue = request.form["queue"]

        rid = str(uuid4())
        try:
            supabase.table("resources").insert({
                "id": rid,
                "name": title
            }).execute()
            supabase.table("status_updates").insert({
                "id": str(uuid4()),
                "resource_id": rid,
                "status_message": description,
                "crowd_level": crowd,
                "chips_available": chips,
                "queue_length": queue
            }).execute()
            return redirect(url_for("index"))
        except Exception as e:
            flash(str(e))
    return render_template("create_post.html")

@app.route("/update_post/<post_id>", methods=["POST"])
@login_required
def update_post(post_id):
    desc = request.form["description"]
    crowd = request.form["crowd"]
    chips = request.form["chips"]
    queue = request.form["queue"]
    try:
        existing = supabase.table("status_updates") \
            .select("*").eq("resource_id", post_id).execute().data
        if existing:
            supabase.table("status_updates").update({
                "status_message": desc,
                "crowd_level": crowd,
                "chips_available": chips,
                "queue_length": queue
            }).eq("resource_id", post_id).execute()
        else:
            supabase.table("status_updates").insert({
                "id": str(uuid4()),
                "resource_id": post_id,
                "status_message": desc,
                "crowd_level": crowd,
                "chips_available": chips,
                "queue_length": queue
            }).execute()
        return redirect(url_for("index"))
    except Exception as e:
        flash(str(e))
        return redirect(url_for("index"))

@app.route("/admin")
@admin_required
def admin():
    return render_template("admin.html")

#admin-perms 

@app.route("/admin/delete_post/<post_id>", methods=["POST"])
@admin_required
def delete_post(post_id):
    try:
        supabase.table("status_updates").delete().eq("resource_id", post_id).execute()
        supabase.table("resources").delete().eq("id", post_id).execute()
        flash("Post deleted successfully.")
    except Exception as e:
        flash(str(e))
    return redirect(url_for("admin"))

@app.route("/admin/edit_post/<post_id>", methods=["GET", "POST"])
@admin_required
def edit_post(post_id):
    post = supabase.table("resources").select("*").eq("id", post_id).execute().data[0]
    status = supabase.table("status_updates").select("*").eq("resource_id", post_id).execute().data[0]

    if request.method == "POST":
        title = request.form["title"]
        desc = request.form["description"]
        crowd = request.form["crowd"]
        chips = request.form["chips"]
        queue = request.form["queue"]

        supabase.table("resources").update({"name": title}).eq("id", post_id).execute()
        supabase.table("status_updates").update({
            "status_message": desc,
            "crowd_level": crowd,
            "chips_available": chips,
            "queue_length": queue
        }).eq("resource_id", post_id).execute()
        flash("Post updated successfully.")
        return redirect(url_for("admin"))

    return render_template("edit_post.html", post=post, status=status)

#
# ── Main ────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)  # 🔒 no debug in prod
