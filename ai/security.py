"""Non-executing security triage: hashes, URL indicators and file type warnings."""
import hashlib
import ipaddress
import re
from urllib.parse import urlsplit
from media import decode_blob

def scan_url(value):
    if not isinstance(value,str) or not 1<=len(value)<=2000:
        raise ValueError("Invalid URL")
    if any(ord(c)<33 or ord(c)==127 for c in value):
        raise ValueError("URL contains whitespace or control characters")
    try:
        u=urlsplit(value)
        host=u.hostname
        if not host or u.scheme not in ("http","https"):
            raise ValueError("Enter an HTTP or HTTPS URL")
        _=u.port
    except ValueError as exc:
        raise ValueError("Invalid HTTP(S) URL") from exc
    flags=[]
    if u.scheme!="https": flags.append("Unencrypted HTTP")
    if u.username is not None or u.password is not None: flags.append("Embedded credentials can disguise the destination")
    if "xn--" in host or not host.isascii(): flags.append("Internationalized hostname; check for lookalike characters")
    try:
        ipaddress.ip_address(host)
        flags.append("IP address instead of a named domain")
    except ValueError:
        pass
    if len(host.split("."))>4: flags.append("Unusually deep subdomain")
    if re.search(r"(verify|wallet|password|login|urgent|recover)",u.path+"?"+u.query,re.I):
        flags.append("Credential or urgency-related wording; inspect independently")
    if len(value)>300: flags.append("Unusually long URL")
    return {"kind":"url","host":host,"flags":flags,"notice":"Heuristic only; URL was not visited. No flags does not establish safety."}

def scan_file(name, data):
    if not isinstance(name,str) or not name or len(name)>240:
        raise ValueError("Invalid file name")
    raw=decode_blob(data,2*1024*1024)
    flags=[]
    lower=name.lower()
    executable=lower.endswith((".exe",".dll",".msi",".bat",".cmd",".ps1",".scr",".vbs",".sh",".appimage",".jar"))
    if executable: flags.append("Executable or script extension")
    if raw.startswith(b"MZ"): flags.append("Windows executable header")
    if raw.startswith(b"\x7fELF"): flags.append("ELF executable header")
    if re.search(r"\.(pdf|docx?|png|jpe?g|txt)\.(exe|scr|bat|cmd|js|vbs)$",lower):
        flags.append("Deceptive double extension")
    if b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE" in raw: flags.append("EICAR antivirus test signature")
    if lower.endswith((".docm",".xlsm",".pptm")): flags.append("Macro-capable Office file")
    return {"kind":"file","name":name,"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"flags":flags,
            "notice":"Static triage only, not antivirus or a malware verdict. No file was executed."}
