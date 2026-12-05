# Offline regression run of contract/prize_vault.py against the fixture pages,
# with a mocked GenLayer SDK. Usage (from the repo root):  python tests/run_local_regression.py
import sys, os, json, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "mock"))
import genlayer as G
import importlib.util
spec = importlib.util.spec_from_file_location("pv", os.path.join(HERE, "..", "contract", "prize_vault.py"))
pv = importlib.util.module_from_spec(spec); spec.loader.exec_module(pv)
A, B = G.A, G.B
BASE = G.BASE
T0 = datetime.datetime(2026, 12, 5, tzinfo=datetime.timezone.utc).timestamp()
t = [0]
def at(minutes):
    t[0] = minutes
    G.gl.message_raw["datetime"] = datetime.datetime.fromtimestamp(T0 + minutes*60, datetime.timezone.utc).isoformat()
def as_(who, value=0):
    G.gl.message.sender_address = G.Address(who); G.gl.message.value = value
def call(fn, *a):
    try: return fn(*a)
    except Exception as e: return "ERROR: " + str(e)
GEN = 10**18
c = pv.PrizeVault(True)
for f in ["vaults","entries","url_taken","groups"]: setattr(c, f, {})
log = lambda *x: print(f"[t+{t[0]:>5}m]", *x)

print("=== VAULT 1: impersonation ===")
at(0); as_(A, 5*GEN)
v1 = c.create_vault("DemoHack 2026", BASE+"results_final.html", BASE+"gallery.html", BASE+"subs/", "6000,4000", 8, 30, 15); log("create", v1)
as_(B); log("B squat aurora.html FIRST", c.register(v1, "Aurora Pay", BASE+"subs/aurora.html"))
as_(A); log("A register aurora", c.register(v1, "Aurora Pay", BASE+"subs/aurora.html"))
as_(B)
log("B wrong host", call(c.register, v1, "Aurora Pay", "https://evil.example.com/subs/aurora.html"))
log("B register copy", c.register(v1, "Aurora Pay", BASE+"subs/aurora-copy.html"))
log("B register again", call(c.register, v1, "X Y", BASE+"subs/nova-dup.html"))
at(9); log("check", c.check_results(v1))
as_(B); log("B claim 1", c.claim_prize(v1, 1)); log("B claim 2", c.claim_prize(v1, 2))
as_(A); log("A claim 2 (wrong place)", c.claim_prize(v1, 2))
log("A claim 1", c.claim_prize(v1, 1)); log("sent", G.SENT[-1])
at(30); log("close", c.close(v1), G.SENT[-1])

print("=== VAULT 2: outage ===")
G.SENT.clear()
at(100); as_(A, 2*GEN)
v2 = c.create_vault("DemoHack 2026", BASE+"results_outage.html", BASE+"gallery.html", BASE+"subs/", "10000", 6, 1, 15)
as_(A); log("A register", c.register(v2, "Aurora Pay", BASE+"subs/aurora.html"))
for m in [107, 110, 111, 112]:
    at(m); log("check (404)", c.check_results(v2))
at(113); G.STATE["down"] = True; log("check (network down)", c.check_results(v2)); G.STATE["down"] = False
at(114); G.STATE["garbage_ai"] = True; G.STATE["later"] = True; log("check (garbage AI)", c.check_results(v2)); G.STATE["garbage_ai"] = False; G.STATE["later"] = False
vv = json.loads(c.get_vault(v2)); log("state", vv["state"], "failed", vv["failed_checks"], "clean", vv["clean_checks_after_deadline"])
at(118); G.STATE["later"] = True; log("check (page back)", c.check_results(v2))
vv = json.loads(c.get_vault(v2)); base_end = vv["claim_end"]
# outage during the claim window
at(130); G.STATE["down"] = True; log("A claim during outage", c.claim_prize(v2, 1))
vv = json.loads(c.get_vault(v2)); log("claim_end moved by min:", (vv["claim_end"]-base_end)/60)
at(135); log("A claim during outage", c.claim_prize(v2, 1))
at(144); log("A claim during outage (near cap)", c.claim_prize(v2, 1))
vv = json.loads(c.get_vault(v2)); log("claim_end - base (min, cap 15):", (vv["claim_end"]-base_end)/60)
at(147); G.STATE["down"] = False; log("A claim after outage (original window 133 long gone)", c.claim_prize(v2, 1), G.SENT)

print("=== VAULT 3: fallback duplicates ===")
G.SENT.clear(); G.STATE["later"] = False
at(200); as_(A, 2*GEN)
v3 = c.create_vault("DemoHack 2026", BASE+"results_pending.html", BASE+"gallery.html", BASE+"subs/", "10000", 8, 1, 8)
as_(A); log("A register nova", c.register(v3, "Nova Wallet", BASE+"subs/nova.html"))
as_(B); log("B register nova-dup", c.register(v3, "Nova Wallet Plus", BASE+"subs/nova-dup.html"))
as_(B); log("B name mismatch", call(c.register, v3, "Aurora Pay", BASE+"subs/aurora-copy.html"))
at(208); log("early check", c.check_results(v3))
at(210); log("check", c.check_results(v3))
at(211); log("check", c.check_results(v3))
at(212); log("check", c.check_results(v3))
as_(B); log("B verify FIRST", c.verify_entry(v3))
as_(A); log("A verify", c.verify_entry(v3))
as_(B); log("B verify again", call(c.verify_entry, v3))
vv = json.loads(c.get_vault(v3)); log("groups", vv["groups"], "claim_end at min", (vv["claim_end"]-T0)/60)
log("group", c.get_group(v3, "github.com/nova-team/nova-wallet"))
at(221); as_(B); log("B share", call(c.claim_share, v3))
as_(A); log("A share", c.claim_share(v3), G.SENT)
log("A share again", call(c.claim_share, v3))
at(240); log("close", c.close(v3))

print("=== extra: not-in-gallery / no-repo ===")
at(300); as_(A, 1*GEN)
v4 = c.create_vault("DemoHack 2026", BASE+"results_pending.html", BASE+"gallery.html", BASE+"subs/", "10000", 5, 1, 8)
as_(A); log("A name not on page", c.register(v4, "Totally Different", BASE+"subs/nova.html"))
as_(B); log("B register copy", c.register(v4, "Aurora Pay", BASE+"subs/aurora-copy.html"))
for m in [306, 308, 309]:
    at(m); log(c.check_results(v4))
as_(B); log("B verify unlisted copy", c.verify_entry(v4))
at(330); log("close (no groups)", c.close(v4))
print("AI calls", G.STATE["ai_calls"])
