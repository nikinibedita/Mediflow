import os, sys
sys.path.append(os.path.abspath(r'c:\Users\NIBEDITA\OneDrive\Desktop\Mediflow_updated'))
from dotenv import load_dotenv
load_dotenv()

from app import build_patient

try:
    p = build_patient("Aditi Rao")
    print("Risk Label:", p.get("risk_label"))
    print("Explanation:", p.get("explanation"))
except Exception as e:
    print("Error:", e)
