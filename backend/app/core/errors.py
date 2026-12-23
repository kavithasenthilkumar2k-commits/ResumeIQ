from fastapi import HTTPException
def not_found(): return HTTPException(404,"Record not found.")
def invalid(message): return HTTPException(422,message)
