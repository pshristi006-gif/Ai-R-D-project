from flask import Flask, render_template, jsonify

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/admin")
def admin():
    return render_template("admin.html")

@app.route("/researcher")
def researcher():
    return render_template("researcher.html")

if __name__ == "__main__":
    print("AI R&D Platform Backend Running")
    app.run(debug=True)