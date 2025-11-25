from flask import Flask, render_template, request
import os

app = Flask(__name__)

# Home page
# ...existing code...

@app.route("/")
def home():
    return "<h1>AI R&D Platform Backend Running</h1>"

# ...existing code...

# Admin login page
@app.route('/admin')
def admin_login():
    return render_template('admin_login.html')

# Researcher login page
@app.route('/researcher')
def researcher_login():
    return render_template('researcher_login.html')

@app.route('/signup')
def signup():
    return render_template('signup.html')

@app.route('/login')
def login():
    return render_template('login.html')

@app.route('/chatbot')
def chatbot():
    return render_template('chatbot.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        file = request.files['file']
        if file:
            if not os.path.exists('uploads'):
                os.makedirs('uploads')
            file.save("uploads/" + file.filename)
            return "✅ File Uploaded Successfully!"
    return render_template('upload.html')

if __name__ == '__main__':
    app.run(debug=True)
