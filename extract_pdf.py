import sys
import subprocess

def install_and_import(package):
    try:
        __import__(package)
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])

install_and_import('PyPDF2')
import PyPDF2

pdf_path = r"c:\Users\NIBEDITA\OneDrive\Desktop\project\An Explainable Multi-Agent AI Framework for Intelligent Medical Form Filling and Patient Risk Assessment (1).pdf"
txt_path = r"c:\Users\NIBEDITA\OneDrive\Desktop\project\extracted_data.txt"

try:
    with open(pdf_path, 'rb') as file:
        reader = PyPDF2.PdfReader(file)
        text = []
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text.append(extracted)
    
    with open(txt_path, 'w', encoding='utf-8') as file:
        file.write('\n'.join(text))
    print(f"Extraction successful. Saved to {txt_path}")
except Exception as e:
    print(f"Error during extraction: {e}")
