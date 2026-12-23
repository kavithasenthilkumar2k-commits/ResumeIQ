"""Bounded, local OCR of image-only PDF pages. No remote data transfer."""
import os,re,shutil,subprocess,tempfile
from pathlib import Path

def ocr_available():
    return bool(shutil.which(os.getenv("RESUMEIQ_TESSERACT","tesseract")) and shutil.which(os.getenv("RESUMEIQ_PDFTOPPM","pdftoppm")))

def ocr_page(pdf_path,page,folder,timeout=8):
    if not ocr_available():return ""
    prefix=str(Path(folder)/f"ocr-{page}")
    lang=os.getenv("RESUMEIQ_OCR_LANG","eng")
    if not re.fullmatch(r"[A-Za-z0-9_+\-]{1,50}",lang):lang="eng"
    try:
        subprocess.run([os.getenv("RESUMEIQ_PDFTOPPM","pdftoppm"),"-f",str(page),"-l",str(page),"-scale-to","2300","-png","-singlefile",str(pdf_path),prefix],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=timeout)
        completed=subprocess.run([os.getenv("RESUMEIQ_TESSERACT","tesseract"),prefix+".png","stdout","-l",lang,"--psm","3"],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,check=True,timeout=timeout,env={**os.environ,"OMP_THREAD_LIMIT":"1"})
        return completed.stdout.decode("utf-8",errors="replace").strip()[:30000]
    except (OSError,subprocess.SubprocessError):return ""
