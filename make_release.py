"""Build a deterministic allowlisted ZIP. No network or credentials."""
import argparse,hashlib,io,json,zipfile
from pathlib import Path
VERSION="0.1.0-alpha.3";BASENAME=f"ai-runway-connector-v{VERSION}"
FILES=("ANTIGRAVITY.md","collect_antigravity.py","test_collect_antigravity.py","CONTRIBUTING.md","LICENSE","QUICKSTART.md","README.md","SECURITY.md","VERSION","collect_codex.py","events_transport.py","fixture.json","make_release.py","normalize.py","quickstart.py","server.py","setup_connector.py","subscription_normalize.py","statusline.py","test_statusline.py","test_events_transport.py","test_normalize.py","test_quickstart.py","test_release.py","test_server.py","test_setup.py","test_subscription.py")
MAX_FILE=1024*1024
def sha(data):return hashlib.sha256(data).hexdigest()
def read_files(root):
    result={}
    for name in FILES:
        p=root/name
        if p.is_symlink() or not p.is_file() or p.stat().st_size>MAX_FILE:raise ValueError("Invalid allowlisted file: "+name)
        data=p.read_bytes()
        if len(data)>MAX_FILE:raise ValueError("Oversized file")
        result[name]=data
    return result
def archive(files):
    if set(files)!=set(FILES) or not all(isinstance(x,bytes) and len(x)<=MAX_FILE for x in files.values()):raise ValueError("Non-allowlisted or invalid inputs")
    if files["VERSION"].decode("ascii").strip()!=VERSION:raise ValueError("Version mismatch")
    manifest={"release_version":VERSION,"license":"MIT","files":{name:{"size_bytes":len(data),"sha256":sha(data)} for name,data in sorted(files.items())}}
    data={**files,"RELEASE-MANIFEST.json":(json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode()}
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,content in sorted(data.items()):
            info=zipfile.ZipInfo(BASENAME+"/"+name,date_time=(2026,12,25,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,content,compresslevel=9)
    return b.getvalue()
def verify(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        expected={BASENAME+"/"+n for n in FILES}|{BASENAME+"/RELEASE-MANIFEST.json"}
        if set(z.namelist())!=expected or len(z.namelist())!=len(expected) or z.testzip() is not None:raise ValueError("Invalid archive")
        m=json.loads(z.read(BASENAME+"/RELEASE-MANIFEST.json"))
        if m["release_version"]!=VERSION or m["license"]!="MIT" or set(m["files"])!=set(FILES):raise ValueError("Invalid manifest")
        for name,record in m["files"].items():
            content=z.read(BASENAME+"/"+name)
            if record!={"size_bytes":len(content),"sha256":sha(content)}:raise ValueError("Checksum mismatch")
    return True
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--output-dir",type=Path);args=p.parse_args()
    raw=archive(read_files(Path(__file__).resolve().parent));verify(raw);digest=sha(raw);filename=BASENAME+".zip"
    print(filename,len(raw),"bytes",digest)
    if args.output_dir:
        dest=args.output_dir.resolve(strict=True);zip_path=dest/filename;hash_path=dest/(filename+".sha256.txt")
        if not dest.is_dir() or zip_path.exists() or hash_path.exists():raise ValueError("Existing release or invalid destination")
        with zip_path.open("xb") as f:f.write(raw)
        with hash_path.open("x",encoding="ascii",newline="\n") as f:f.write(digest+"  "+filename+"\n")
        print("Created versioned ZIP and SHA-256 sidecar. Nothing uploaded.")
if __name__=="__main__":main()
