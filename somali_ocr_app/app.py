from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_file
from paddleocr import PaddleOCR
from tensorflow.keras.models import load_model
import numpy as np
from PIL import Image
import os
import io
import warnings
import logging
import pdfplumber
from docx import Document
from fpdf import FPDF
import mysql.connector

# ✅ Disable warnings & logs
warnings.filterwarnings("ignore", category=DeprecationWarning)
logging.getLogger('ppocr').setLevel(logging.ERROR)

app = Flask(__name__)
app.secret_key = "secret-key"

# ✅ PaddleOCR setup
ocr = PaddleOCR(use_angle_cls=True, lang='en')

# ✅ Load Somali CNN Model
MODEL_PATH = "D:/Dataset/somali_char_model.keras"
try:
    somali_model = load_model(MODEL_PATH)
    print(f"[INFO] Somali model loaded from {MODEL_PATH}")
except Exception as e:
    somali_model = None
    print(f"[WARNING] Somali model not loaded: {e}")

# ✅ Upload Folder
app.config['UPLOAD_FOLDER'] = 'static/uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ✅ MySQL config
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': '@!Sx4f4qxgEt(jBy',
    'database': 'somali_ocr'
}


def get_db():
    return mysql.connector.connect(**db_config)

# ✅ Example function placeholder for Somali model (not used)


def predict_somali_model_placeholder(image_path):
    """
    Placeholder function for Somali model.
    Currently NOT used in OCR pipeline.
    """
    if somali_model is None:
        return ""
    return ""

# ✅ Login


@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM users WHERE username=%s AND password=%s", (username, password))
        user = cursor.fetchone()
        cursor.close()
        db.close()
        if user:
            session['user_id'] = user['user_id']
            session['user'] = user['username']
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error="Invalid username or password")
    return render_template('login.html')

# ✅ Register


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT * FROM users WHERE username=%s", (username,))
        if cursor.fetchone():
            cursor.close()
            db.close()
            return render_template('register.html', error="Username already exists")
        cursor.execute(
            "INSERT INTO users (username,password) VALUES (%s,%s)", (username, password))
        db.commit()
        cursor.close()
        db.close()
        return redirect(url_for('login'))
    return render_template('register.html')

# ✅ Dashboard


@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM recognized_images WHERE user_id=%s", (session['user_id'],))
    img_count = cursor.fetchone()[0]
    cursor.execute(
        "SELECT COUNT(*) FROM recognized_pdfs WHERE user_id=%s", (session['user_id'],))
    pdf_count = cursor.fetchone()[0]
    cursor.execute(
        "SELECT COUNT(*) FROM saved_docs WHERE user_id=%s", (session['user_id'],))
    text_count = cursor.fetchone()[0]
    cursor.close()
    db.close()
    return render_template('dashboard.html', user=session['user'],
                           img_count=img_count, pdf_count=pdf_count, text_count=text_count)

# ✅ OCR Prediction


@app.route('/predict', methods=['POST'])
def predict():
    file = request.files.get('image')
    if not file:
        return jsonify({'recognized_text': 'No file uploaded'})

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(filepath)

    # Save recognized image
    if 'user_id' in session:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("INSERT INTO recognized_images (user_id,image_path) VALUES (%s,%s)",
                       (session['user_id'], filepath))
        db.commit()
        cursor.close()
        db.close()

    # ✅ PaddleOCR only
    ocr_result = ocr.ocr(filepath, cls=True)
    recognized_text = ""
    if ocr_result and ocr_result[0]:
        for line in ocr_result[0]:
            recognized_text += line[1][0] + " "

    # ✅ Somali Model Placeholder (not used)
    placeholder_msg = predict_somali_model_placeholder(filepath)
    full_text = recognized_text.strip() + "\n" + placeholder_msg

    image_url = url_for('static', filename='uploads/' + file.filename)
    return jsonify({'recognized_text': full_text, 'image_url': image_url})

# ✅ PDF Convert & Save


@app.route('/convert_pdf', methods=['POST'])
def convert_pdf():
    file = request.files.get('pdf')
    if not file:
        return jsonify({'text': 'No PDF uploaded'})
    pdf_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(pdf_path)
    extracted_text = ""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            content = page.extract_text()
            if content:
                extracted_text += content + "\n"
    if 'user_id' in session:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("INSERT INTO recognized_pdfs (user_id,file_name,content) VALUES (%s,%s,%s)",
                       (session['user_id'], file.filename, extracted_text))
        db.commit()
        cursor.close()
        db.close()
    return jsonify({'text': extracted_text})

# ✅ Save Document


@app.route('/save_document', methods=['POST'])
def save_document():
    if 'user_id' not in session:
        return jsonify({'status': 'error'})
    content = request.form.get('content')
    db = get_db()
    cursor = db.cursor()
    cursor.execute("INSERT INTO saved_docs (user_id,content) VALUES (%s,%s)",
                   (session['user_id'], content))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({'status': 'success'})

# ✅ CRUD for Docs


@app.route('/get_documents')
def get_documents():
    if 'user_id' not in session:
        return jsonify([])
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute(
        "SELECT doc_id,content FROM saved_docs WHERE user_id=%s", (session['user_id'],))
    data = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify(data)


@app.route('/update_document/<int:doc_id>', methods=['POST'])
def update_document(doc_id):
    content = request.form.get('content')
    db = get_db()
    cursor = db.cursor()
    cursor.execute("UPDATE saved_docs SET content=%s WHERE doc_id=%s AND user_id=%s",
                   (content, doc_id, session['user_id']))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({'status': 'updated'})


@app.route('/delete_document/<int:doc_id>', methods=['DELETE'])
def delete_document(doc_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("DELETE FROM saved_docs WHERE doc_id=%s AND user_id=%s",
                   (doc_id, session['user_id']))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({'status': 'deleted'})

# ✅ Recognized Images


@app.route('/get_images')
def get_images():
    if 'user_id' not in session:
        return jsonify([])
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute(
        "SELECT img_id,image_path FROM recognized_images WHERE user_id=%s", (session['user_id'],))
    data = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify(data)

# ✅ Recognized PDFs


@app.route('/get_pdfs')
def get_pdfs():
    if 'user_id' not in session:
        return jsonify([])
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute(
        "SELECT pdf_id,file_name,content FROM recognized_pdfs WHERE user_id=%s", (session['user_id'],))
    data = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify(data)


@app.route('/delete_pdf/<int:pdf_id>', methods=['DELETE'])
def delete_pdf(pdf_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("DELETE FROM recognized_pdfs WHERE pdf_id=%s AND user_id=%s",
                   (pdf_id, session['user_id']))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({'status': 'deleted'})

# ✅ Download DOCX/PDF


@app.route('/download_docx', methods=['POST'])
def download_docx():
    content = request.form.get('content')
    doc = Document()
    doc.add_paragraph(content)
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name="text.docx",
                     mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document")


@app.route('/download_pdf', methods=['POST'])
def download_pdf():
    content = request.form.get('content')
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    for line in content.splitlines():
        pdf.multi_cell(0, 10, txt=line)
    buffer = io.BytesIO(pdf.output(dest='S').encode('latin1'))
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name="text.pdf", mimetype="application/pdf")

# ✅ Logout


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
