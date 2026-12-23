"""Separate parsing process with bounded execution and (POSIX) memory/CPU."""
import json,sys
from pathlib import Path

def limits():
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU,(45,50))
        resource.setrlimit(resource.RLIMIT_AS,(1024*1024*1024,1024*1024*1024))
        resource.setrlimit(resource.RLIMIT_FSIZE,(80*1024*1024,80*1024*1024))
    except (ImportError,OSError,ValueError):pass

def main():
    limits()
    from .resume_parser import extract_document
    src=Path(sys.argv[1]);dest=Path(sys.argv[2])
    text,note=extract_document(src.read_bytes(),src.suffix,src)
    dest.write_text(json.dumps({"text":text,"note":note}),encoding="utf-8")
if __name__=="__main__":main()
