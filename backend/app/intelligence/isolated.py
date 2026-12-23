"""Parsing is isolated from the request worker; terminate stalled parsers."""
import json,os,signal,subprocess,sys,tempfile
from pathlib import Path
from ..core.config import ROOT

def extract_isolated(data,ext):
    with tempfile.TemporaryDirectory(prefix="resumeiq-parse-") as folder:
        src=Path(folder)/("resume"+ext);out=Path(folder)/"result.json"
        src.write_bytes(data)
        proc=None
        try:
            kwargs={"start_new_session":True} if os.name=="posix" else {"creationflags":getattr(subprocess,"CREATE_NEW_PROCESS_GROUP",0)}
            proc=subprocess.Popen([sys.executable,"-m","backend.app.intelligence.extraction_worker",str(src),str(out)],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,**kwargs)
            proc.wait(timeout=65)
            if proc.returncode==0 and out.is_file() and out.stat().st_size<1_500_000:
                result=json.loads(out.read_text(encoding="utf-8"))
                return str(result["text"])[:100000],str(result["note"])[:1000]
        except (OSError,subprocess.SubprocessError,ValueError,KeyError):
            pass
        finally:
            if proc and proc.poll() is None:
                if os.name=="posix":
                    try:os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                else:proc.kill()
                proc.wait()
        return "","Document processing timed out or failed. Review the original and paste text manually."
