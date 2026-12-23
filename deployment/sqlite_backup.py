"""Offline SQLite + original-file backup/restore. Stop application first.
Archives contain private data: keep them offline/on encrypted storage.
"""
import argparse,hashlib,json,os,shutil,sqlite3,tempfile,zipfile
from pathlib import Path,PurePosixPath

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()
def backup(root,dest):
    root=Path(root).resolve();dest=Path(dest).resolve()
    db=root/"resumeiq.sqlite3"
    if not db.is_file():raise ValueError("Database not found.")
    if dest.exists():raise ValueError("Backup already exists.")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        staged=Path(tmp)/"resumeiq.sqlite3"
        with sqlite3.connect(str(db)) as src,sqlite3.connect(staged) as dst:src.backup(dst)
        paths=[("resumeiq.sqlite3",staged)]
        originals=root/"private_files"
        if originals.is_dir():
            for f in originals.iterdir():
                if f.is_file() and not f.is_symlink():paths.append(("private_files/"+f.name,f))
        manifest={name:digest(path) for name,path in paths}
        with dest.open("xb") as raw:
            try:os.chmod(dest,0o600)
            except OSError:pass
            with zipfile.ZipFile(raw,"w",zipfile.ZIP_DEFLATED) as archive:
                for name,path in paths:archive.write(path,name)
                archive.writestr("manifest.json",json.dumps(manifest))
    print("Backup created:",dest.name,"(private, unencrypted ZIP; store securely)")
def restore(archive_path,root):
    root=Path(root).resolve()
    if root.exists() and any(root.iterdir()):raise ValueError("Restore requires an empty destination.")
    root.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(archive_path) as archive,tempfile.TemporaryDirectory() as tmp:
        names=archive.namelist()
        if len(names)!=len(set(names)):raise ValueError("Duplicate archive entries.")
        manifest=json.loads(archive.read("manifest.json"))
        if set(names)!=set(manifest)|{"manifest.json"} or "resumeiq.sqlite3" not in manifest:raise ValueError("Backup manifest mismatch.")
        stage=Path(tmp)
        for name,expected in manifest.items():
            path=PurePosixPath(name)
            if name!="resumeiq.sqlite3" and (len(path.parts)!=2 or path.parts[0]!="private_files" or ".." in path.parts or "\\" in name):raise ValueError("Invalid backup path.")
            dest=stage/path;dest.parent.mkdir(parents=True,exist_ok=True)
            with archive.open(name) as src,dest.open("xb") as out:shutil.copyfileobj(src,out)
            if digest(dest)!=expected:raise ValueError("Backup integrity check failed.")
        with sqlite3.connect(stage/"resumeiq.sqlite3") as db:
            if db.execute("PRAGMA integrity_check").fetchone()[0]!="ok":raise ValueError("Database integrity check failed.")
        for name in manifest:
            dest=root/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(stage/name,dest)
            try:os.chmod(dest,0o600)
            except OSError:pass
    print("Restore validated:",root.name)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=["backup","restore"]);p.add_argument("data_dir");p.add_argument("archive");args=p.parse_args()
    if args.action=="backup":backup(args.data_dir,args.archive)
    else:restore(args.archive,args.data_dir)
