from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import requests , os
import shutil

from pydantic import BaseModel

# Local app imports
from app.resume_parser import parse_resume
from app.resume_matcher import compute_match_score
from app.interview_analysis import analyze_interview
from app.face_check import compare_faces as compare_faces
from app.report_generator import generate_candidate_report

# Google Sheet imports
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from dotenv import load_dotenv

# ✅ Initialize FastAPI
app = FastAPI()

UPLOAD_DIR = "temp_uploads"
REPORTS_DIR = "reports"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)

# ✅ Load env vars
load_dotenv()
SHEET_ID = os.getenv("SHEET_ID")
CREDS_PATH = os.getenv("GOOGLE_CREDENTIALS")

# ✅ Google Sheet connect
def get_google_sheet():
    try:
        scope = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/drive"
        ]
        creds = ServiceAccountCredentials.from_json_keyfile_name(CREDS_PATH, scope)
        client = gspread.authorize(creds)
        return client.open_by_key(SHEET_ID).sheet1
    except Exception as e:
        print("Google Sheet Error:", e)
        return None


# ✅ Resume Upload API
@app.post("/upload_resume/")
async def upload_resume(file: UploadFile = File(...)):
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    parsed_data = parse_resume(file_path)
    return JSONResponse(content={"parsed_data": parsed_data})


# # ✅ Resume Match API (ONLY score, email handled in App Script)
# @app.post("/match_resume/")
# async def match_resume(
#     name: str = Form(...),
#     email: str = Form(...),
#     resume_text: str = Form(...),
#     job_description: str = Form(...)
# ):
#     score = compute_match_score(resume_text, job_description)

#     # Save to Google Sheet
#     sheet = get_google_sheet()
#     if sheet:
#         try:
#             sheet.append_row([name, email, job_description, score])
#         except Exception as e:
#             print("Sheet Append Error:", e)

#     # Only return score
#     return {"match_score": score}

class ResumeRequest(BaseModel):
    name: str
    email: str
    resume_link: str

@app.post("/match_resume/")
async def match_resume(req: ResumeRequest):
    # Download resume from Google Drive
    file_id = req.resume_link.split("id=")[-1]
    download_url = f"https://drive.google.com/uc?export=download&id={file_id}"
    file_path = os.path.join(UPLOAD_DIR, f"{req.name}_resume.pdf")

    r = requests.get(download_url)
    with open(file_path, "wb") as f:
        f.write(r.content)

    # Parse resume
    parsed_data = parse_resume(file_path)
    resume_text = " ".join([
        parsed_data.get("name", ""),
        " ".join(parsed_data.get("education", [])),
        " ".join(parsed_data.get("experience", [])),
        " ".join(parsed_data.get("skills", []))
    ])

    # Hardcoded JD
    job_description = """
    We are looking for a Software Engineer with experience in Python,
    Machine Learning, and SQL. Good communication skills are a must.
    """

    # Match score
    score = compute_match_score(resume_text, job_description)

    return {"name": req.name, "email": req.email, "match_score": score}


# ✅ Interview Analysis API
@app.post("/analyze_interview/")
async def analyze_interview_video(file: UploadFile = File(...)):
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    result = analyze_interview(file_path)
    return result


# ✅ Face Verification API
@app.post("/verify_identity/")
async def verify_identity(photo1: UploadFile = File(...), photo2: UploadFile = File(...)):
    path1 = os.path.join(UPLOAD_DIR, photo1.filename)
    path2 = os.path.join(UPLOAD_DIR, photo2.filename)

    with open(path1, "wb") as f1:
        shutil.copyfileobj(photo1.file, f1)
    with open(path2, "wb") as f2:
        shutil.copyfileobj(photo2.file, f2)

    result = compare_faces(path1, path2)
    return result


# ✅ Report Generation API
@app.post("/generate_report/")
async def generate_report(
    candidate_name: str = Form(...),
    resume_score: float = Form(...),
    interview_transcript: str = Form(...),
    interview_sentiment: str = Form(...),
    interview_confidence: float = Form(...),
    face_match: bool = Form(...),
    face_message: str = Form(...),
    face_distance: float = Form(...)
):
    interview = {
        "transcript": interview_transcript,
        "sentiment": interview_sentiment,
        "confidence": interview_confidence
    }
    face = {
        "match": face_match,
        "message": face_message,
        "distance": face_distance
    }

    report_path = os.path.join(REPORTS_DIR, f"{candidate_name}_report.pdf")
    generate_candidate_report(report_path, candidate_name, resume_score, interview, face)

    return {"message": "Report generated", "report_path": report_path}


# ✅ Root API
@app.get("/")
async def root():
    return {"message": "SmartHireAI API is running."}
