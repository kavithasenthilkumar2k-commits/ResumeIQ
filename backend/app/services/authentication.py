import os,smtplib,ssl
from email.message import EmailMessage
from urllib.parse import quote
from fastapi import HTTPException
from ..core.security import *

def create_session(conn,user_id,hours):
    raw=token()
    conn.execute("DELETE FROM sessions WHERE expires_at<=?",(now(),))
    conn.execute("INSERT INTO sessions(token_hash,user_id,expires_at) VALUES(?,?,?)",(fingerprint(raw),user_id,expires(hours)))
    return raw
def mail_enabled(): return bool(os.getenv("RESUMEIQ_SMTP_HOST") and os.getenv("RESUMEIQ_SMTP_FROM"))
def send_reset(email, raw, origin):
    message=EmailMessage()
    message["Subject"]="ResumeIQ password reset"
    message["From"]=os.environ["RESUMEIQ_SMTP_FROM"]
    message["To"]=email
    message.set_content("Open this link within 30 minutes to reset your password:\n"+origin+"/#reset-password?token="+quote(raw)+"\nIf you did not request it, ignore this email.")
    with smtplib.SMTP(os.environ["RESUMEIQ_SMTP_HOST"],int(os.getenv("RESUMEIQ_SMTP_PORT","587")),timeout=15) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        if os.getenv("RESUMEIQ_SMTP_USER"): smtp.login(os.environ["RESUMEIQ_SMTP_USER"],os.environ["RESUMEIQ_SMTP_PASSWORD"])
        smtp.send_message(message)
