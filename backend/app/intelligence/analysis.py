"""Transparent evidence matching, not a hiring decision or a validated occupational assessment."""
import re,unicodedata
from .skill_aliases import ALIASES
ACTION=re.compile(r"\b(developed|built|implemented|designed|managed|executed|tested|configured|maintained|analysed|analyzed|deployed|using|used|delivered|performed|wrote|created|led)\b",re.I)
def requirements(raw):
    items=raw if isinstance(raw,list) else re.split(r"[,;\n]+",raw)
    result=[];seen=set()
    for v in items:
        v=v.strip()
        if v and len(v)<=100 and v.casefold() not in seen:
            seen.add(v.casefold());result.append(v)
    return result[:35]
def normalise(text):
    return unicodedata.normalize("NFKC",text).replace("–","-").replace("—","-")
def skill_pattern(skill):
    key=normalise(skill).strip().casefold()
    # Prefer longer aliases; spaces match whitespace, not arbitrary punctuation.
    variants=sorted({key,*ALIASES.get(key,())},key=len,reverse=True)
    return re.compile(r"(?<![A-Za-z0-9+#])(?:"+"|".join(re.escape(v).replace(r"\ ",r"\s+") for v in variants)+r")(?![A-Za-z0-9+#])",re.I)
NEGATION=re.compile(r"(?:\bno\b|\bnot\b|\bwithout\b|\bnever\b|\black(?:s|ing)?\b|\bunfamiliar with\b|\bnot familiar with\b)\s+(?:[\w-]+\s+){0,4}$",re.I)
LEARNING=re.compile(r"\b(learning|studying|interested in|planning to learn|beginner|basic knowledge of|familiar with|coursework in)\b",re.I)
def role_evidence(text,skills):
    if not text.strip():
        return {"score":None,"found":[],"requirements":[], "note":"Resume text unavailable. Extract or paste text before matching."}
    lines=[(l.strip(),normalise(l.strip())) for l in text.splitlines() if l.strip()]
    rows=[]
    for skill in requirements(skills):
        rx=skill_pattern(skill);positive=[];negative=[]
        for original,line in lines:
            for match in rx.finditer(line):
                # Review local phrase context; keep original line as supporting evidence.
                before=line[max(0,match.start()-70):match.start()]
                after=line[match.end():match.end()+28]
                if NEGATION.search(before) or re.match(r"\s+(?:not (?:used|known|learned)|experience: none)",after,re.I):
                    negative.append(original);continue
                # Action context limited to same clause near the match; learning statements are limited.
                clause=re.split(r"[;.!?]",before)[-1]+" "+line[match.start():match.end()]+re.split(r"[;.!?]",after)[0]
                contextual=bool(ACTION.search(clause) and not LEARNING.search(clause))
                positive.append((contextual,original,match.group(0)))
        if positive:
            context,hit,term=max(positive,key=lambda p:p[0])
            status="Evidence found" if context else "Limited evidence"
        elif negative:
            status="Not found";hit=negative[0];term=""
        else:status="Not found";hit="";term=""
        # Keep a verbatim excerpt around the matched term, not an invented explanation.
        term_pos=hit.casefold().find(term.casefold()) if term else 0
        start=max(0,term_pos-110);excerpt=hit[start:start+300]
        rows.append({"skill":skill,"status":status,"evidence":excerpt,"matched_term":term})
    found=[x["skill"] for x in rows if x["status"]!="Not found"]
    return {"score":round(len(found)*100/len(rows)) if rows else None,"found":found,"requirements":rows,"note":"Illustrative requirement mentions, including recognised aliases and nearby context; not verified proficiency, hiring suitability or eligibility."}
def role_recommendations(text,roles,domains):
    ranked=[]
    for role in roles:
        e=role_evidence(text,role["skills"])
        if e["found"]:
            ranked.append({"id":role["id"],"title":role["title"],"domain":role["domain"],"strengths":e["found"],"skills_to_build":[x["skill"] for x in e["requirements"] if x["status"]=="Not found"][:4],"_score":e["score"],"_context":sum(x["status"]=="Evidence found" for x in e["requirements"])})
    ranked.sort(key=lambda x:(-x["_score"],-x["_context"],-len(x["strengths"]),x["title"]))
    preferred=[r for r in ranked if r["domain"] in domains];related=[r for r in ranked if r["domain"] not in domains and len(r["strengths"])>=2]
    def output(x):return {k:v for k,v in x.items() if not k.startswith("_")}
    return {"suggested":[output(x) for x in preferred[:6]],"related":[output(x) for x in (preferred[6:9]+related[:4])[:5]],"note":"Career exploration suggestions based on resume text and starter role requirements. Verify actual employer requirements and qualifications."}
def ats_check(text):
    sections=["education","experience","projects","skills","summary","certifications"]
    checks=[
        ("Readable text",len(text.strip())>=100,"Use a text-based PDF or Word document."),
        ("Contact information",bool(re.search(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b",text)),"Include a professional email address."),
        ("Recognisable headings",sum(bool(re.search(r"(?im)^\s*"+x+r"\b",text)) for x in sections)>=2,"Use standard headings such as Education, Skills and Experience."),
        ("Evidence of impact",bool(re.search(r"\d+(?:%|\s+(?:users|projects|clients|hours|days))",text,re.I)),"Where truthful, add measurable outcomes and accomplishments."),
        ("Concise content",50<=len(text.split())<=1200,"Keep content focused for the target position.")
    ]
    return {"score":round(sum(c[1] for c in checks)*100/len(checks)),"checks":[{"name":n,"met":ok,"advice":"Continue using this practice." if ok else tip} for n,ok,tip in checks],"note":"Basic text-based checklist only. Does not evaluate every ATS or guarantee passage; visual formatting still needs review."}
def jd_match(text,description,roles):
    known={s.casefold():s for r in roles for s in requirements(r["skills"])}
    matched=[s for s in known.values() if skill_pattern(s).search(description)]
    matched.sort(key=lambda x:(description.casefold().find(x.casefold()),x))
    skills=matched[:35]
    if not skills:return {"score":None,"strengths":[],"skills_to_build":[],"note":"Add specific technical or professional requirements to the description to enable catalogue-based comparison."}
    e=role_evidence(text,skills)
    return {"score":e["score"],"strengths":e["found"],"skills_to_build":[x["skill"] for x in e["requirements"] if x["status"]=="Not found"],"note":"Context-aware coverage of job-description terms recognized in the role catalogue; not a prediction of hiring outcome."}
