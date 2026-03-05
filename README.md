# ✨ Smart Article Rephraser

A lightweight Flask web app that rephrases and analyzes uploaded or online articles using an advanced T5 paraphrasing model.  
It can fetch online articles, extract text from documents, generate rewritten versions, and save everything for future analysis.

Prefered to use txt for better result 

---

## 🚀 Features

- 🧾 Upload `.txt`, `.pdf`, or `.docx` files  
- 🌐 Fetch and rephrase online articles directly from a URL  
- 🧠 Generate high-quality paraphrases using the **Vamsi/T5_Paraphrase_Paws** model  
- 📊 Display SEO stats (word, sentence, and character count)  
- 🗂️ Automatically save all article text for dataset building  
- ⚡ Simple web interface built with HTML, CSS, and JavaScript  

---

## 🧩 Project Structure

project/
│
├── app.py # Main Flask app
├── model.py # Rephrasing model logic
├── fetch_article.py # Downloads and extracts article text from URLs
│
├── templates/
│ └── index.html # Frontend page
│
├── static/
│ └── style.css # Page styling
│
├── uploads/ # Uploaded files are stored here
|
|── downloads / # here link article saved which was not uploaded yet 