"""Confirmation-gated, allowlisted system actions and Home Assistant lighting."""
import ipaddress
import json
import os
import platform
import re
import secrets
import shutil
import subprocess
import threading
import time
import urllib.request
from urllib.parse import urlsplit
from pathlib import Path
from engine import NoRedirect

SYSTEM = {
    "system_info":"Read OS and CPU architecture",
    "disk_info":"Read free disk space for the current user's home",
    "open_calculator":"Launch the system calculator (if supported)",
}
LIGHT = re.compile(r"light\.[a-z0-9_]+\Z")

class Home:
    def __init__(self):
        self.url=os.environ.get("ASTRA_HA_URL","").rstrip("/")
        self.token=os.environ.get("ASTRA_HA_TOKEN","")
        self.entities=sorted(set(x.strip() for x in os.environ.get("ASTRA_HA_LIGHTS","").split(",") if LIGHT.fullmatch(x.strip())))
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
        if self.url:
            u=urlsplit(self.url)
            if u.scheme not in ("http","https") or u.username or u.password or u.path or u.query or u.fragment:
                raise ValueError("Home Assistant URL must be a private IP origin")
            ip=ipaddress.ip_address(u.hostname)
            if ip.version!=4 or not any(ip in ipaddress.ip_network(net) for net in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16","127.0.0.0/8")):
                raise ValueError("Home Assistant must use a private IPv4 address")
            if not self.token:
                raise ValueError("Home Assistant token missing")

    def choices(self):
        return self.entities if self.url and self.token else []

    def request(self, path, data=None):
        req=urllib.request.Request(self.url+path, data=None if data is None else json.dumps(data).encode(),
            headers={"Authorization":"Bearer "+self.token,"Content-Type":"application/json"})
        try:
            with self.opener.open(req,timeout=5) as res:
                raw=res.read(256*1024+1)
                if len(raw)>256*1024:
                    raise RuntimeError("Home Assistant response too large")
                return json.loads(raw)
        except (OSError,ValueError) as exc:
            raise RuntimeError("Home Assistant request failed") from exc

    def light(self, entity, action):
        if entity not in self.choices() or action not in ("status","on","off"):
            raise ValueError("Light/action not allowed")
        if action=="status":
            result=self.request("/api/states/"+entity)
            return {"entity":entity,"state":result.get("state","unknown")}
        self.request("/api/services/light/turn_"+action,{"entity_id":entity})
        return {"entity":entity,"requested":action,"notice":"Request sent; use status to verify."}

class Actions:
    def __init__(self, home=None, clock=time.monotonic):
        self.home=home or Home()
        self.clock=clock
        self.pending={}
        self.lock=threading.Lock()

    def choices(self):
        return {"system":SYSTEM,"lights":self.home.choices()}

    def propose(self, action, entity=None):
        if not isinstance(action,str) or (entity is not None and not isinstance(entity,str)):
            raise ValueError("Action not allowed")
        if action in SYSTEM and entity is None:
            description=SYSTEM[action]
        elif action in ("status","on","off") and entity in self.home.choices():
            description=f"{action}: {entity}"
        else:
            raise ValueError("Action not allowed")
        with self.lock:
            now=self.clock()
            self.pending={k:v for k,v in self.pending.items() if v[0]>now}
            if len(self.pending)>=32:
                raise ValueError("Too many pending confirmations")
            token=secrets.token_urlsafe(24)
            self.pending[token]=(now+60,action,entity)
        return {"token":token,"description":description,"expires_seconds":60}

    def cancel(self, token):
        """Discard a pending confirmation without executing its action."""
        if not isinstance(token,str):
            raise ValueError("Missing confirmation token")
        with self.lock:
            item = self.pending.pop(token,None)
        return {"cancelled":bool(item and item[0]>self.clock())}

    def execute(self, token):
        if not isinstance(token,str):
            raise ValueError("Missing confirmation token")
        with self.lock:
            item=self.pending.pop(token,None)
        if not item or item[0]<=self.clock():
            raise ValueError("Confirmation expired or already used")
        _,action,entity=item
        if entity is not None:
            return self.home.light(entity,action)
        if action=="system_info":
            return {"os":platform.system(),"release":platform.release(),"architecture":platform.machine(),"cpu_count":os.cpu_count()}
        if action=="disk_info":
            total,used,free=shutil.disk_usage(Path.home())
            return {"total_bytes":total,"used_bytes":used,"free_bytes":free}
        if action=="open_calculator":
            if platform.system()=="Darwin":
                args=["/usr/bin/open","-a","Calculator"]
            elif platform.system()=="Windows":
                root=os.environ.get("SystemRoot",r"C:\Windows")
                args=[str(Path(root)/"System32"/"calc.exe")]
            else:
                args=next(([p] for p in ("/usr/bin/gnome-calculator","/usr/bin/galculator","/usr/bin/kcalc","/usr/bin/xfce4-calculator") if Path(p).is_file()),None)
                if not args:
                    raise RuntimeError("No supported calculator installed")
            try:
                subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            except OSError as exc:
                raise RuntimeError("Calculator could not be launched") from exc
            return {"requested":"open_calculator"}
        raise ValueError("Action not allowed")

    def plan(self, model, question):
        if not isinstance(question,str) or not question.strip() or len(question)>2000:
            raise ValueError("Invalid action request")
        # The model has no authority to run an action. Only an exact allowlisted
        # operation is proposed; the UI must request a second explicit confirmation.
        response=model.chat([{"role":"system","content":"Map the user's request to exactly one allowed action. Return JSON object with action and entity (null for system). If not allowed return {\"action\":null}. Never execute actions."},
            {"role":"user","content":json.dumps({"request":question,"allowed":self.choices(),"light_actions":["status","on","off"]})}])
        try:
            data=json.loads(response)
            if not isinstance(data,dict) or set(data)-{"action","entity"}:
                raise ValueError()
            return self.propose(data.get("action"),data.get("entity"))
        except (ValueError,TypeError):
            raise ValueError("No supported action matched. Use the manual action menu.")
