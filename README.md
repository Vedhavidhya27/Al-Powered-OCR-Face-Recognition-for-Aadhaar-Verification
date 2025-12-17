🆔 Aadhaar Address Extraction & Geo-Verification System

📌 Project Overview

This project is a Flask-based web application that performs OCR-based Aadhaar address extraction and location verification using AI and geospatial techniques.

It is designed for government and financial use cases, such as loan verification and fraud prevention.

The system verifies whether a user’s current GPS location matches the Aadhaar address, and if not, requests a utility bill for secondary verification.

🛠️ Technologies Used

Python

Flask

Tesseract OCR

OpenCV

spaCy (NLP)

PDF2Image & PyMuPDF

Geopy (GPS reverse geocoding)

⚙️ Key Features

📄 Upload Aadhaar card (Image / PDF)

🔍 OCR-based text extraction using Tesseract

🏠 Intelligent Aadhaar address extraction using regex + NLP

📍 GPS-based location verification

🔁 Address matching using area-name comparison

📄 Utility bill upload for secondary verification

✅ REST API responses (JSON-based)


🔄 Application Workflow

User uploads Aadhaar card (PDF/Image)

OCR extracts text from document

Address is cleaned and extracted

User’s GPS coordinates are captured

GPS address is reverse-geocoded

Aadhaar address vs GPS address comparison

If mismatch → utility bill verification required

🧹 Data Processing & AI Logic

Noise removal from OCR text

Regex-based address boundary detection

NLP-based area keyword extraction

Elimination of common and non-unique words

Threshold-based address matching logic

🎯 Use Cases

Government loan verification

Aadhaar-based identity validation

Fraud detection systems

Address authentication for rural banking

🚀 Future Enhancements

Face + liveness detection

Multi-language OCR support

Deepfake document detection

Aadhaar QR-based offline verification

React / PWA frontend integration

👤 Author

Vedha Vidhya S L

AI & Data Science|Aspiring Data Analyst 
