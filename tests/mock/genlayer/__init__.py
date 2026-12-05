# Local mock of the GenLayer SDK - only for running tests/run_local_regression.py offline.
# The fake "model" reads the fixture pages; strict_eq runs each judge twice and requires equal results.
import re, json, os
BASE = "https://prizevault-regression.vercel.app/"
_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(_HERE, "..", "..", "..", "prizevault-regression") + "/"
LATER = os.path.join(_HERE, "..", "..", "..", "prizevault-regression-later") + "/"
A = "0xaed00d6312a143c0871d9c1fbef1550c8ff14813"
B = "0x2db8d357e9576cc4ddb20e9136963f1d18d30102"
STATE = {"later": False, "down": False, "garbage_ai": False, "ai_calls": 0}
SENT = []

class u256(int): pass
class Address:
    def __init__(self, h): self.h = h.lower()
    @property
    def as_hex(self): return self.h
class TreeMap(dict): pass

def _page(url):
    if STATE["down"]: raise Exception("network down")
    assert url.startswith(BASE), url
    rel = url[len(BASE):]
    for root in ([ROOT, LATER] if STATE["later"] else [ROOT]):
        p = root + rel
        if os.path.isfile(p):
            return open(p).read().replace("__WALLET_A__", A).replace("__WALLET_B__", B)
    return "<html><body><h1>404: NOT_FOUND</h1><p>Code: NOT_FOUND ID: bom1::xyz</p></body></html>"

def _fake_ai(prompt):
    STATE["ai_calls"] += 1
    if STATE["garbage_ai"]: return "sorry I cannot"
    page = prompt.split("<<<")[1].split(">>>")[0]
    ok = "404" not in page and "NOT_FOUND" not in page
    if "final winners" in prompt and "winner_links" not in prompt:
        return json.dumps({"page_ok": ok, "published": "Final Results" in page})
    if "winner_links" in prompt:
        place = int(re.search(r"Place asked: (\d+)", prompt).group(1))
        label = {1: "1st Place", 2: "2nd Place"}[place]
        links = []
        lines = page.split("\n")
        for i, ln in enumerate(lines):
            if ln.startswith(label):
                links = re.findall(r"\[(https://[^\]]+)\]", lines[i+1])
        return "```json\n" + json.dumps({"page_ok": ok, "published": "Final Results" in page, "winner_links": links}) + "\n```"
    return json.dumps({"page_ok": ok, "real": "DemoHack 2026" in page and "What it does" in page})

class _Msg:
    value = 0
    sender_address = Address(A)
class _Web:
    @staticmethod
    def render(url, mode="text"):
        assert mode == "html"
        return _page(url)
class _Nondet:
    web = _Web
    @staticmethod
    def exec_prompt(p): return _fake_ai(p)
class _Eq:
    @staticmethod
    def strict_eq(fn):
        a = fn(); b = fn()
        assert a == b
        return a
class _Public:
    class write:
        def __new__(cls, f): return f
        @staticmethod
        def payable(f): return f
    @staticmethod
    def view(f): return f
class _Wal:
    def __init__(self, to): self.to = to
    def emit_transfer(self, value): SENT.append((self.to.h, int(value)))
class _Evm:
    @staticmethod
    def contract_interface(c): return _Wal
class gl:
    Contract = object
    message = _Msg
    message_raw = {"datetime": "2026-12-05T00:00:00Z"}
    nondet = _Nondet
    eq_principle = _Eq
    public = _Public
    evm = _Evm
