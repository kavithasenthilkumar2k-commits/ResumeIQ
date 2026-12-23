"""Optional generic JD generation; no candidate files or applicant personal information sent."""
import os,httpx
def generate_job_description(title,skills):
    key=os.getenv("RESUMEIQ_AI_API_KEY","");model=os.getenv("RESUMEIQ_AI_MODEL","")
    if not key or not model:
        return {"text":f"Role: {title}\n\nResponsibilities\n- Perform role-relevant work and document outcomes.\n- Collaborate with the team on quality, delivery and continuous improvement.\n\nRequirements\n"+ "\n".join("- "+s for s in skills)+"\n\nReview and add actual responsibilities, qualifications and conditions before publishing.","source":"Local structured draft"}
    base=os.getenv("RESUMEIQ_AI_BASE_URL","https://api.openai.com/v1").rstrip("/")
    prompt=f"Draft a neutral, concise job description for the role {title}. Requirement list: {', '.join(skills)}. Do not invent company details, benefits or qualifications not supplied. Avoid protected trait criteria. Return plain text."
    with httpx.Client(timeout=30) as client:
        response=client.post(base+"/chat/completions",headers={"Authorization":"Bearer "+key},json={"model":model,"messages":[{"role":"user","content":prompt}]})
        response.raise_for_status();text=response.json()["choices"][0]["message"]["content"]
    return {"text":str(text)[:8000],"source":"Configured AI provider"}

def learning_guidance(role,skills):
    """Provider receives only controlled public catalogue labels, never resume text or personal details."""
    key=os.getenv("RESUMEIQ_AI_API_KEY","");model=os.getenv("RESUMEIQ_AI_MODEL","")
    template="Suggested practice: "+ "; ".join("Build a small practical exercise for "+s for s in skills[:4])+". Document what you actually did and review the requirements of real job descriptions."
    if not skills:return {"text":"Continue practising and documenting demonstrated skills; review actual job descriptions for this role.","source":"Local guidance"}
    if not key or not model:return {"text":template,"source":"Local guidance"}
    base=os.getenv("RESUMEIQ_AI_BASE_URL","https://api.openai.com/v1").rstrip("/")
    prompt="Create a concise, realistic practice plan for someone exploring the job role "+role+". Cover only these catalogue skills: "+", ".join(skills)+". Suggest learning exercises, not claims of existing qualifications. Do not make hiring decisions. Plain text, maximum 150 words."
    try:
        with httpx.Client(timeout=20) as client:
            response=client.post(base+"/chat/completions",headers={"Authorization":"Bearer "+key},json={"model":model,"messages":[{"role":"user","content":prompt}]})
            response.raise_for_status()
            answer=response.json()["choices"][0]["message"]["content"]
        if not isinstance(answer,str) or not answer.strip():raise ValueError("Empty response.")
        return {"text":answer.strip()[:1800],"source":"Configured AI provider"}
    except (httpx.HTTPError,ValueError,KeyError,IndexError,TypeError):
        return {"text":template,"source":"Local guidance (AI provider unavailable)"}
