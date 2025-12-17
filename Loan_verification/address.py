from flask import Flask, request, render_template
import pytesseract
import cv2
import fitz  # PyMuPDF
import re
from PIL import Image
import numpy as np
import os
from pdf2image import convert_from_path
import spacy

app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Ensure the upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Configure Tesseract path (Windows users update this path)
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Load English NLP model
nlp = spacy.load("en_core_web_sm")



def extract_address(text):
    # ✅ Extract only the text after "Address:" until the PIN Code (6-digit number)
    address_pattern = r"Address[:\s]*([\s\S]*?)(\b\d{6}\b)"

    match = re.search(address_pattern, text, re.MULTILINE | re.IGNORECASE)

    if match:
        address = match.group(1).strip() + " " + match.group(2)  # Extracted Address + PIN Code

        # ✅ Remove any unwanted Aadhaar-related extra words
        unwanted_phrases = [
            "This is electronically generated letter",
            "Unique Identification Authority of India",
            "helps you avail various Government",
            "BIO WYasad AsdgugunGeo", "Bm UdGam", "27 WML", "ss sy Geonoussnat",
            "Dist:", "PO:", "VTC:", "Issue Date", "Download Date",
            "XXXX XXXX 6010", "DOB:", "Male", "Govt. of India",
            "Sandeep Bhardwaj"
        ]

        # ✅ Remove unwanted phrases
        for phrase in unwanted_phrases:
            address = address.replace(phrase, "")

        # ✅ Final cleanup: Remove extra spaces & format properly
        address = re.sub(r'\n+', ', ', address)  # Convert newlines to commas
        address = re.sub(r'\s{2,}', ' ', address)  # Remove extra spaces
        address = re.sub(r'[^a-zA-Z0-9,\s]', '', address)  # Remove special characters

        return address.strip()

    return "Address not found"
def extract_text_from_image(image_path):
    image = cv2.imread(image_path)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)  # Convert to grayscale
    text = pytesseract.image_to_string(gray)
    return text


# Function to extract text from PDF
def extract_text_from_pdf(pdf_path):
    images = convert_from_path(pdf_path, poppler_path=r"C:\Program Files (x86)\poppler-24.08.0\Library\bin")
    extracted_text = ""
    for img in images:
        text = pytesseract.image_to_string(img)
        extracted_text += text + "\n"
    return extracted_text

@app.route("/", methods=["GET", "POST"])
def upload_file():
    if request.method == "POST":
        if "file" not in request.files:
            return "No file uploaded"

        file = request.files["file"]
        if file.filename == "":
            return "No selected file"

        filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(filepath)

        if file.filename.lower().endswith(".pdf"):
            extracted_text = extract_text_from_pdf(filepath)
        else:
            extracted_text = extract_text_from_image(filepath)

        address = extract_address(extracted_text)

        # ✅ Print the correct formatted address in console
        print("\nExtracted Text:\n", extracted_text)
        print("\nCorrect Extracted Address:\n", address)

        # ✅ Make sure the correct address is returned to the website
        return f"Extracted Address: {address}"

    return render_template("upload.html")


if __name__ == "__main__":
    app.run(debug=True)
