from pydantic import BaseModel, Field
from typing import Literal

class Register(BaseModel):
    email:str=Field(max_length=254)
    name:str=Field(min_length=1,max_length=120)
    password:str=Field(max_length=128)
    role:Literal["js","hr"]
class Login(BaseModel):
    email:str=Field(max_length=254)
    password:str=Field(max_length=128)
    role:Literal["js","hr"]
class EmailRequest(BaseModel): email:str=Field(max_length=254)
class ResetRequest(BaseModel):
    token:str=Field(max_length=200)
    password:str=Field(max_length=128)
class Profile(BaseModel):
    name:str=Field(min_length=1,max_length=120)
    profile:dict=Field(default_factory=dict)
class Preference(BaseModel):
    role_id:int
    location:str=Field(default="Any location",max_length=180)
    employment_type:Literal["Any","Full-time","Internship","Part-time","Contract"]="Any"
class Opening(BaseModel):
    title:str=Field(min_length=1,max_length=160)
    employment_type:Literal["Full-time","Internship","Part-time","Contract"]="Full-time"
    location:str=Field(default="",max_length=200)
    experience:str=Field(default="",max_length=100)
    requirements:list[str]=Field(min_length=1,max_length=35)
    description:str=Field(default="",max_length=8000)
class TextInput(BaseModel): text:str=Field(min_length=1,max_length=100000)
class CareerInput(TextInput):
    domains:list[str]=Field(min_length=1,max_length=11)
class JDInput(TextInput):
    description:str=Field(min_length=1,max_length=20000)
class RoleChoice(BaseModel):
    key:str=Field(max_length=100)
    requirements:list[str]|None=Field(default=None,max_length=35)
class ScreeningInput(BaseModel):
    candidate_ids:list[str]=Field(min_length=1,max_length=25)
    roles:list[RoleChoice]=Field(min_length=1,max_length=30)
class ShortlistInput(BaseModel): role_keys:list[str]=Field(default_factory=list,max_length=40)
class CandidateUpdate(BaseModel):
    name:str=Field(min_length=1,max_length=160)
    text:str|None=Field(default=None,max_length=100000)
class Section(BaseModel):
    id:str=Field(min_length=1,max_length=80)
    title:str=Field(min_length=1,max_length=80)
    text:str=Field(default="",max_length=20000)
    visible:bool=True
class ResumeContent(BaseModel):
    name:str=Field(default="",max_length=150)
    title:str=Field(default="",max_length=150)
    email:str=Field(default="",max_length=254)
    phone:str=Field(default="",max_length=60)
    location:str=Field(default="",max_length=180)
    links:str=Field(default="",max_length=500)
    sections:list[Section]=Field(default_factory=list,max_length=30)
class ResumeFormat(BaseModel):
    source:str=Field(default="India campus / fresher",max_length=160)
    font:Literal["Arial","Calibri","Times New Roman","Georgia","Verdana","Cambria","Courier New"]="Calibri"
    font_size:int=Field(default=11,ge=9,le=16)
    heading_size:int=Field(default=13,ge=10,le=20)
    name_size:int=Field(default=23,ge=16,le=34)
    accent:str=Field(default="#203029",pattern=r"^#[0-9A-Fa-f]{6}$")
    spacing:float=Field(default=1.2,ge=1,le=2)
    section_spacing:int=Field(default=8,ge=3,le=24)
    margin_mm:int=Field(default=15,ge=10,le=30)
    page_size:Literal["A4","Letter"]="A4"
    layout:Literal["single","double"]="single"
    bullet:Literal["dot","dash","none"]="dot"
    heading_bold:bool=True
class ResumePayload(BaseModel):
    title:str=Field(min_length=1,max_length=180)
    content:ResumeContent
    formatting:ResumeFormat=Field(default_factory=ResumeFormat)
    document_id:str|None=None
class TemplateImport(BaseModel): document_id:str
class AIPrompt(BaseModel):
    role:str=Field(min_length=1,max_length=100)
    requirements:list[str]=Field(min_length=1,max_length=20)

class NativeBlock(BaseModel):
    index:int=Field(ge=0,le=100000)
    text:str=Field(max_length=3000)
class NativeTemplateEdit(BaseModel):
    blocks:list[NativeBlock]=Field(max_length=150)
    font:Literal["Arial","Calibri","Times New Roman","Georgia","Verdana","Cambria","Courier New"]|None=None
    font_size:int|None=Field(default=None,ge=9,le=32)
    accent:str|None=Field(default=None,pattern=r"^#[0-9A-Fa-f]{6}$")

class LearningInput(BaseModel):
    role_id:int
    skills:list[str]=Field(default_factory=list,max_length=4)

class AccountDelete(BaseModel):
    password:str=Field(min_length=1,max_length=128)
