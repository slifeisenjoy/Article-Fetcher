from flask import Flask, request, jsonify, render_template, send_file
import os
from werkzeug.utils import secure_filename
import PyPDF2
import docx
from model import smart_rephrase
from sentence_transformers import SentenceTransformer, util
from fetch_article import fetch_and_clean
import re
from collections import Counter
from utils import is_valid_url, clean_text, trim_text, extract_domain
import io
from datetime import datetime
import json

# -----------------------------------------------------------
# ✅ Config
# -----------------------------------------------------------
UPLOAD_FOLDER = "uploads"
HISTORY_FOLDER = "history"
ALLOWED_EXTENSIONS = {'pdf', 'txt', 'doc', 'docx'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "supersecretkey_change_in_production")
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(HISTORY_FOLDER, exist_ok=True)

similarity_model = SentenceTransformer('all-MiniLM-L6-v2')

# -----------------------------------------------------------
# ✅ Helpers
# -----------------------------------------------------------
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def extract_text(file_path):
    """Extract text safely from pdf, docx, txt."""
    ext = file_path.rsplit('.', 1)[1].lower()
    text = ""
    try:
        if ext == "pdf":
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        elif ext in ["doc", "docx"]:
            doc = docx.Document(file_path)
            for para in doc.paragraphs:
                text += para.text + "\n"
        elif ext == "txt":
            with open(file_path, "r", encoding="utf-8") as f:
                text = f.read()
    except Exception as e:
        print(f"⚠️ Extraction error: {e}")
    return text.strip()


def generate_keywords(text, top_n=10):
    """Extract top keywords from text."""
    words = re.findall(r'\b[a-zA-Z]{4,}\b', text.lower())
    # Remove common stop words
    stop_words = {'that', 'this', 'with', 'from', 'have', 'been', 'were', 
                  'they', 'their', 'would', 'could', 'should', 'about', 'which'}
    words = [w for w in words if w not in stop_words]
    common = Counter(words).most_common(top_n)
    return [w for w, _ in common]


def advanced_seo_summary(text):
    """Enhanced SEO analysis with more metrics."""
    sentences = [s.strip() for s in text.split('.') if s.strip()]
    words = text.split()
    chars = len(text)
    
    # Calculate average sentence length
    avg_sentence_length = len(words) / len(sentences) if sentences else 0
    
    # Calculate readability score (simple version)
    avg_word_length = sum(len(w) for w in words) / len(words) if words else 0
    readability_score = 206.835 - 1.015 * avg_sentence_length - 84.6 * (avg_word_length / 5)
    
    # Determine reading level
    if readability_score >= 90:
        reading_level = "Very Easy (5th grade)"
    elif readability_score >= 70:
        reading_level = "Easy (7th grade)"
    elif readability_score >= 50:
        reading_level = "Moderate (10th-12th grade)"
    else:
        reading_level = "Difficult (College level)"
    
    return {
        "char_count": chars,
        "sentence_count": len(sentences),
        "word_count": len(words),
        "avg_sentence_length": round(avg_sentence_length, 1),
        "readability_score": round(readability_score, 1),
        "reading_level": reading_level,
        "estimated_reading_time": f"{len(words) // 200} min" if words else "0 min"
    }


def meaning_similarity(a, b):
    """Calculate semantic similarity between two texts."""
    emb1 = similarity_model.encode(a, convert_to_tensor=True)
    emb2 = similarity_model.encode(b, convert_to_tensor=True)
    return float(util.cos_sim(emb1, emb2))


def get_text_diff(original, rephrased):
    """Get word-level differences between texts."""
    original_words = set(original.lower().split())
    rephrased_words = set(rephrased.lower().split())
    
    words_removed = len(original_words - rephrased_words)
    words_added = len(rephrased_words - original_words)
    words_kept = len(original_words & rephrased_words)
    
    change_percentage = ((words_removed + words_added) / len(original_words) * 100) if original_words else 0
    
    return {
        "words_removed": words_removed,
        "words_added": words_added,
        "words_kept": words_kept,
        "change_percentage": round(change_percentage, 1)
    }


def save_to_history(original, rephrased, metadata):
    """Save rephrasing to history."""
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"history_{timestamp}.json"
        filepath = os.path.join(HISTORY_FOLDER, filename)
        
        data = {
            "timestamp": timestamp,
            "original": original[:1000],  # Save first 1000 chars
            "rephrased": rephrased[:1000],
            "metadata": metadata
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"⚠️ Failed to save history: {e}")


def create_docx_download(text, filename="rephrased_article.docx"):
    """Create a downloadable DOCX file."""
    doc = docx.Document()
    doc.add_heading('Rephrased Article', 0)
    doc.add_paragraph(text)
    
    # Save to BytesIO
    file_stream = io.BytesIO()
    doc.save(file_stream)
    file_stream.seek(0)
    
    return file_stream


# -----------------------------------------------------------
# ✅ Routes
# -----------------------------------------------------------

@app.route('/')
def home():
    return render_template('index.html')


@app.route('/fetch_url', methods=['POST'])
def fetch_article_route():
    """Enhanced URL fetching with better error handling."""
    try:
        data = request.get_json()
        url = data.get("url")
        style = data.get("style", "default")  # New: rephrasing style

        if not url or not is_valid_url(url):
            return jsonify({"error": "❌ Invalid or missing URL"}), 400

        text = fetch_and_clean(url)
        if not text:
            return jsonify({"error": "⚠️ Could not extract article text from this URL"}), 400

        text = trim_text(clean_text(text), 4000)
        
        # Rephrase with style
        rephrased = clean_text(smart_rephrase(text, style=style))

        # Calculate metrics
        keywords = generate_keywords(rephrased)
        seo = advanced_seo_summary(rephrased)
        similarity = meaning_similarity(text, rephrased)
        diff = get_text_diff(text, rephrased)

        # Save to history
        metadata = {
            "source": "url",
            "url": url,
            "style": style,
            "similarity": round(similarity, 3)
        }
        save_to_history(text, rephrased, metadata)

        return jsonify({
            "success": True,
            "domain": extract_domain(url),
            "original": text,
            "rephrased": rephrased,
            "keywords": keywords,
            "seo": seo,
            "similarity": round(similarity, 3),
            "diff": diff,
            "reliable": similarity >= 0.85
        })

    except Exception as e:
        print(f"Error in fetch_url: {e}")
        return jsonify({"error": f"❌ Server error: {str(e)}"}), 500


@app.route('/process', methods=['POST'])
def process_file():
    """Enhanced file processing with better features."""
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file uploaded"}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400

        if not allowed_file(file.filename):
            return jsonify({"error": "Unsupported file type. Use: PDF, TXT, DOCX"}), 400

        # Get rephrasing style from form
        style = request.form.get('style', 'default')

        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)

        # Extract text
        text = extract_text(file_path)
        os.remove(file_path)  # Clean up uploaded file

        if not text:
            return jsonify({"error": "Could not extract text from file"}), 400

        # Trim if too long
        text = trim_text(clean_text(text), 5000)

        # Rephrase with style
        rephrased = smart_rephrase(text, style=style)
        
        # Calculate all metrics
        similarity = meaning_similarity(text, rephrased)
        keywords = generate_keywords(rephrased)
        seo = advanced_seo_summary(rephrased)
        diff = get_text_diff(text, rephrased)

        # Save to history
        metadata = {
            "source": "file",
            "filename": filename,
            "style": style,
            "similarity": round(similarity, 3)
        }
        save_to_history(text, rephrased, metadata)

        return jsonify({
            "success": True,
            "original": text,
            "rephrased": rephrased,
            "keywords": keywords,
            "seo": seo,
            "similarity": round(similarity, 3),
            "diff": diff,
            "reliable": similarity >= 0.85,
            "filename": filename
        })

    except Exception as e:
        print(f"⚠️ Processing error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/download_docx', methods=['POST'])
def download_docx():
    """Download rephrased text as DOCX."""
    try:
        data = request.get_json()
        text = data.get('text', '')
        
        if not text:
            return jsonify({"error": "No text provided"}), 400
        
        file_stream = create_docx_download(text)
        
        return send_file(
            file_stream,
            as_attachment=True,
            download_name='rephrased_article.docx',
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/download_txt', methods=['POST'])
def download_txt():
    """Download rephrased text as TXT."""
    try:
        data = request.get_json()
        text = data.get('text', '')
        
        if not text:
            return jsonify({"error": "No text provided"}), 400
        
        file_stream = io.BytesIO(text.encode('utf-8'))
        file_stream.seek(0)
        
        return send_file(
            file_stream,
            as_attachment=True,
            download_name='rephrased_article.txt',
            mimetype='text/plain'
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/compare', methods=['POST'])
def compare_texts():
    """Compare original and rephrased text side by side."""
    try:
        data = request.get_json()
        original = data.get('original', '')
        rephrased = data.get('rephrased', '')
        
        if not original or not rephrased:
            return jsonify({"error": "Both texts required"}), 400
        
        similarity = meaning_similarity(original, rephrased)
        diff = get_text_diff(original, rephrased)
        
        return jsonify({
            "similarity": round(similarity, 3),
            "diff": diff,
            "status": "excellent" if similarity >= 0.9 else "good" if similarity >= 0.85 else "needs_review"
        })
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for deployment monitoring."""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "2.0.0"
    })


# -----------------------------------------------------------
# ✅ Error Handlers
# -----------------------------------------------------------

@app.errorhandler(413)
def too_large(e):
    return jsonify({"error": "File too large. Maximum size is 10MB."}), 413


@app.errorhandler(500)
def internal_error(e):
    return jsonify({"error": "Internal server error. Please try again."}), 500


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Endpoint not found"}), 404


# -----------------------------------------------------------
# ✅ Run
# -----------------------------------------------------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("DEBUG", "True") == "True"
    app.run(debug=debug, host="0.0.0.0", port=port)