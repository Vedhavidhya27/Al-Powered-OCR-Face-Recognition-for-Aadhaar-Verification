from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField, FileField, SubmitField
from wtforms.validators import DataRequired, Email
import pytesseract
import cv2
import re
from PIL import Image
import os
from pdf2image import convert_from_path
import spacy
from geopy.geocoders import Nominatim

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key'
UPLOAD_FOLDER = 'uploads'
UTILITY_BILL_FOLDER = os.path.join(UPLOAD_FOLDER, 'utility_bills')

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(UTILITY_BILL_FOLDER, exist_ok=True)

# ✅ Set Poppler Path for PDF Processing
POPPLER_PATH = r"C:\Program Files (x86)\poppler-24.08.0\Library\bin"

# ✅ Configure Tesseract OCR Path
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# ✅ Load NLP Model
nlp = spacy.load("en_core_web_sm")


# ✅ Loan Application Form
class LoanApplicationForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired()])
    dob = StringField("Date of Birth", validators=[DataRequired()])
    aadhaar_number = StringField("Aadhaar Number", validators=[DataRequired()])
    mobile = StringField("Mobile Number", validators=[DataRequired()])
    email = StringField("Email ID", validators=[Email()])
    address = StringField("Address", validators=[DataRequired()])
    aadhaar_upload = FileField("Upload Aadhaar Card", validators=[DataRequired()])
    loan_amount = IntegerField("Loan Amount Requested", validators=[DataRequired()])
    loan_purpose = StringField("Purpose of Loan", validators=[DataRequired()])
    submit = SubmitField("Submit Application")


# ✅ Convert GPS Coordinates to Address
def get_address_from_coordinates(lat, lon):
    geolocator = Nominatim(user_agent="geo_verification")
    try:
        print(f"\n📍 Fetching GPS Address for Coordinates: {lat}, {lon}")  # Debugging line
        location = geolocator.reverse((lat, lon), exactly_one=False)  # Get multiple results
        if location:
            print(f"📍 Matched Address: {location[0].address}")  # Debugging line
            return location[0].address  # Pick the first address (most relevant)
    except Exception as e:
        print("❌ Error fetching GPS address:", str(e))  # Debugging line
        return "Unable to fetch address"



# ✅ Function to Extract Key Area Names from Address
def extract_area_from_address(address):
    if not address:
        return set()

    # Remove punctuation and convert to lowercase
    address = re.sub(r'[^a-zA-Z0-9\s]', '', address).lower()

    # Split into words
    words = address.split()

    # Ignore common words like "street", "road", "district", etc.
    common_words = {"street", "road", "town", "city", "district", "state", "village", "india", "backside", "central",
                    "314", "jail"}

    # Remove common words
    filtered_words = {word for word in words if word not in common_words and len(word) > 2}

    return filtered_words


# ✅ Function to Extract Text from Aadhaar Image
def extract_text_from_image(image_path):
    image = cv2.imread(image_path)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)  # Convert to grayscale
    text = pytesseract.image_to_string(gray)
    return text


# ✅ Function to Extract Text from Aadhaar PDF
def extract_text_from_pdf(pdf_path):
    images = convert_from_path(pdf_path, poppler_path=POPPLER_PATH)
    extracted_text = ""
    for img in images:
        text = pytesseract.image_to_string(img)
        extracted_text += text + "\n"
    return extracted_text


# ✅ Function to Extract Address from Aadhaar OCR Text
def extract_address(text):
    """
    Extracts the address from Aadhaar OCR text.
    Removes unwanted lines and ensures proper formatting.
    """

    # ✅ Improved regex to detect address correctly
    address_pattern = r"To\s*\n([\s\S]*?)\n\s*(?:Mobile|Signature)"

    match = re.search(address_pattern, text, re.MULTILINE | re.IGNORECASE)

    if match:
        address = match.group(1).strip()

        # ✅ Remove incorrect OCR words
        incorrect_words = ["Cougs allswit CF ov", "DO", "CF", "ov"]
        for word in incorrect_words:
            address = address.replace(word, "")

        # ✅ Remove extra spaces, newlines, and repeated commas
        address = re.sub(r'\n+', ', ', address)  # Convert newlines to commas
        address = re.sub(r'\s{2,}', ' ', address)  # Remove extra spaces
        address = re.sub(r',+', ',', address)  # Remove repeated commas
        address = re.sub(r'[^a-zA-Z0-9,/:\s]', '', address)  # Remove special characters

        # ✅ Remove leading comma if present
        if address.startswith(","):
            address = address[1:].strip()

        return address.strip()

    return "Address not found"


# ✅ Route for Loan Application Form
@app.route("/", methods=["GET", "POST"])
def loan_form():
    form = LoanApplicationForm()
    return render_template("loan_form.html", form=form)


# ✅ Route for Aadhaar Upload & Address Extraction
# ✅ Route for Aadhaar Upload & Address Extraction
@app.route("/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    # ✅ Check file extension (Allow only PDFs and images)
    allowed_extensions = {"pdf", "jpg", "jpeg", "png"}
    file_extension = file.filename.rsplit(".", 1)[-1].lower()

    if file_extension not in allowed_extensions:
        return jsonify({"error": "Invalid file type. Please upload a PDF, JPG, or PNG file."}), 400

    # ✅ Save the uploaded file
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(filepath)

    # ✅ Extract text from file (PDF or Image)
    if file_extension == "pdf":
        extracted_text = extract_text_from_pdf(filepath)
    else:
        extracted_text = extract_text_from_image(filepath)

    # ✅ Extract Aadhaar Address
    aadhaar_address = extract_address(extracted_text)

    print("\n📌 Extracted Aadhaar Address:", aadhaar_address)

    return jsonify({"aadhaar_address": aadhaar_address})

# ✅ Route for GPS Verification
@app.route("/verify-location", methods=["POST"])
def verify_location():
    data = request.json
    user_lat = data.get("latitude")
    user_lon = data.get("longitude")
    aadhaar_address = data.get("aadhaar_address")

    if not user_lat or not user_lon:
        return jsonify({"error": "GPS coordinates missing"}), 400

    # Convert GPS Coordinates to Address
    gps_address = get_address_from_coordinates(user_lat, user_lon)

    if gps_address == "Unable to fetch address":
        return jsonify({"error": "Failed to get location details"}), 500

    print("\n🔍 Extracted Aadhaar Address:", aadhaar_address)
    print("📍 User's GPS Address:", gps_address)

    # ✅ Extract areas from both Aadhaar and GPS Address
    aadhaar_area = extract_area_from_address(aadhaar_address)
    gps_area = extract_area_from_address(gps_address)

    print("📌 Aadhaar Area Extracted:", aadhaar_area)
    print("📌 GPS Area Extracted:", gps_area)

    # ✅ Remove general words before comparison
    general_words = {"salem", "tamil", "636007", "nadu"}  # Too broad, not enough to verify address
    aadhaar_area_filtered = aadhaar_area - general_words
    gps_area_filtered = gps_area - general_words

    print("📌 Aadhaar Area After Filtering:", aadhaar_area_filtered)
    print("📌 GPS Area After Filtering:", gps_area_filtered)

    # ✅ Compare extracted area names
    matched_areas = aadhaar_area_filtered & gps_area_filtered  # Check intersection of both sets

    # ✅ Require at least 2 strong matches (excluding general words)
    if len(matched_areas) >= 2:
        return jsonify({
            "status": "Matched",
            "message": "✅ Address Verified!",
            "matched_areas": list(matched_areas),
            "gps_address": gps_address
        })
    else:
        return jsonify({
            "status": "Mismatch",
            "message": "⚠ Address Mismatch! Please upload a Utility Bill.",
            "gps_address": gps_address
        })


# ✅ Route for Utility Bill Upload
@app.route("/upload-utility-bill", methods=["POST"])
def upload_utility_bill():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    filepath = os.path.join(UTILITY_BILL_FOLDER, file.filename)
    file.save(filepath)

    print("\n📄 Utility Bill Uploaded:", file.filename)

    return jsonify({"message": "✅ Utility Bill Uploaded Successfully!"})

@app.route("/verify-utility-bill", methods=["POST"])
def verify_utility_bill():
    data = request.json
    aadhaar_address = data.get("aadhaar_address")
    utility_address = data.get("utility_address")

    if not aadhaar_address or not utility_address:
        return jsonify({"error": "Missing address data"}), 400

    # ✅ Extract key area names from both addresses
    aadhaar_area = extract_area_from_address(aadhaar_address)
    utility_area = extract_area_from_address(utility_address)

    print("📌 Aadhaar Address Extracted Areas:", aadhaar_area)
    print("📌 Utility Bill Address Extracted Areas:", utility_area)

    # ✅ Require at least 2 strong matches to consider them similar
    matched_areas = aadhaar_area & utility_area

    if len(matched_areas) >= 2:
        return jsonify({
            "status": "Matched",
            "message": "✅ Utility Bill Address Verified! You can submit the form.",
            "matched_areas": list(matched_areas)
        })
    else:
        return jsonify({
            "status": "Mismatch",
            "message": "⚠ Address Mismatch! Utility Bill does not match Aadhaar Address.",
        })


def extract_utility_bill_address(text):
    """
    Extracts the address from a Utility Bill OCR text.
    Ensures proper formatting and removes unwanted text.
    """

    # ✅ Debugging: Print raw extracted text from Utility Bill
    print("\n📄 Raw Extracted Text from Utility Bill:\n", text)

    # ✅ Improved regex to detect address correctly in Utility Bill
    address_patterns = [
        r"(?:(?:Address|Billing Address|Customer Address|Service Address)[:\s]*)([\s\S]+?)"
        r"\n\s*(?:Consumer|Meter|Bill No|Account|Tax|Order Type|Booking|Invoice|Payment)",  # Extract if labeled "Address"
        r"(\d{1,4}[,/.\-\s]*[A-Za-z\s]+\n?.*?SEELANAICKEN PATTY[\s\S]*?(?:\d{6}))",  # Matches standard address format
        r"(\d{1,4}[A-Za-z\s,/-]+(?:Tamil Nadu|TAMILNADU)[\s\S]*?(?:\d{6}))"  # Tamil Nadu-based address format
    ]

    for pattern in address_patterns:
        match = re.search(pattern, text, re.MULTILINE | re.IGNORECASE)
        if match:
            address = match.group(1).strip()

            # ✅ Remove incorrect OCR words
            incorrect_words = [
                "Tax", "Invoice", "Due Date", "Payment", "Reference", "Charge", "Amount",
                "Category", "Order", "Booking", "Consumer", "S/O", "Domestic", "AdvanceLoan", "Quota",
                "Online", "Loyalty", "Cash", "Equipment", "HSN", "Booking No", "Booking Date",
                "SGST", "CGST", "Net Payable", "Area", "PaidRs", "Qty", "kg", "Landmark", "000"
            ]
            for word in incorrect_words:
                address = re.sub(rf'\b{word}\b', '', address, flags=re.IGNORECASE)

            # ✅ Remove extra spaces, newlines, and repeated commas
            address = re.sub(r'\n+', ', ', address)  # Convert newlines to commas
            address = re.sub(r'\s{2,}', ' ', address)  # Remove extra spaces
            address = re.sub(r',+', ',', address)  # Remove repeated commas
            address = re.sub(r'[^a-zA-Z0-9,/:\s-]', '', address)  # Remove special characters

            # ✅ Remove leading and trailing unnecessary text
            address = re.sub(r'^[,.\s]+|[,.\s]+$', '', address)

            return address.strip()

    return "Address not found"



@app.route("/extract-utility-address", methods=["POST"])
def extract_utility_address():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    # ✅ Check file extension (Allow only PDFs and images)
    allowed_extensions = {"pdf", "jpg", "jpeg", "png"}
    file_extension = file.filename.rsplit(".", 1)[-1].lower()

    if file_extension not in allowed_extensions:
        return jsonify({"error": "Invalid file type. Please upload a PDF, JPG, or PNG file."}), 400

    # ✅ Save the uploaded file
    filepath = os.path.join(UTILITY_BILL_FOLDER, file.filename)
    file.save(filepath)

    # ✅ Extract text from file (PDF or Image)
    if file_extension == "pdf":
        extracted_text = extract_text_from_pdf(filepath)
    else:
        extracted_text = extract_text_from_image(filepath)

    # ✅ Debugging: Print raw extracted text
    print("\n📄 Raw Extracted Text from Utility Bill:\n", extracted_text)

    # ✅ Extract Address from Utility Bill
    utility_address = extract_utility_bill_address(extracted_text)

    print("\n📌 Extracted Utility Bill Address:", utility_address)

    return jsonify({"utility_address": utility_address})


if __name__ == "__main__":
    app.run(debug=True)