"""Functional edge-case test suites with expected outcomes (computed by engine.py)."""
import csv, itertools, json, os, pickle, random, re, sys
from datetime import date, timedelta
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import *  # noqa
from refdata import *  # noqa

OUT = sys.argv[1]
TD = os.path.join(OUT, "test_cases")
os.makedirs(TD, exist_ok=True)
S = pickle.load(open(os.path.join(os.path.dirname(OUT.rstrip("/")), "state.pkl"), "rb"))
rng = random.Random(7)
COUNTS = {}


def wcsv(name, rows):
    hdr = []
    for r in rows:
        for k in r:
            if k not in hdr:
                hdr.append(k)
    with open(os.path.join(TD, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(hdr)
        for r in rows:
            w.writerow(["" if r.get(h) is None else (str(r[h]).lower() if isinstance(r[h], bool) else
                        (json.dumps(r[h], ensure_ascii=False, default=str) if isinstance(r[h], (list, dict)) else r[h])) for h in hdr])
    COUNTS[name] = len(rows)


# ===================================================================== registration
PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
PIN_RE = re.compile(r"^[1-9][0-9]{5}$")
MOB_RE = re.compile(r"^[6-9][0-9]{9}$")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z .'-]{1,99}$")
existing_emails = {u["email"].lower() for u in S["users"]}
existing_mobiles = {u["mobile"] for u in S["users"] if u["mobile"]}
existing_pans = {p["pan"] for p in S["profiles"]}


def pw_ok(p):
    return (len(p) >= 8 and re.search(r"[A-Z]", p) and re.search(r"[a-z]", p) and re.search(r"\d", p)
            and re.search(r"[^A-Za-z0-9]", p))


def validate_reg(r):
    errs = []
    name = (r["full_name"] or "").strip()
    if not name:
        errs.append("full_name:REQUIRED")
    elif not NAME_RE.match(name):
        errs.append("full_name:INVALID_CHARACTERS_OR_LENGTH")
    try:
        dob = date.fromisoformat(r["dob"])
        if dob > AS_OF:
            errs.append("dob:IN_FUTURE")
        elif age_years(dob, AS_OF) < 18:
            errs.append("dob:UNDER_18")
        elif age_years(dob, AS_OF) > 100:
            errs.append("dob:IMPLAUSIBLE")
    except Exception:
        errs.append("dob:INVALID_DATE")
    if not MOB_RE.match(r["mobile"] or ""):
        errs.append("mobile:FORMAT_10_DIGITS_STARTING_6_TO_9")
    elif r["mobile"] in existing_mobiles:
        errs.append("mobile:ALREADY_REGISTERED")
    em = (r["email"] or "").strip()
    if not EMAIL_RE.match(em):
        errs.append("email:INVALID_FORMAT")
    elif em.lower() in existing_emails:
        errs.append("email:ALREADY_REGISTERED")
    pan = (r["pan"] or "").strip().upper()
    if not PAN_RE.match(pan):
        errs.append("pan:FORMAT_5_LETTERS_4_DIGITS_1_LETTER")
    elif pan in existing_pans:
        errs.append("pan:ALREADY_REGISTERED")
    if not PIN_RE.match(r["pin_code"] or ""):
        errs.append("pin_code:FORMAT_6_DIGITS")
    if not pw_ok(r["password"] or ""):
        errs.append("password:WEAK")
    if r["password"] != r["confirm_password"]:
        errs.append("confirm_password:MISMATCH")
    if not r["consent_terms"]:
        errs.append("consent_terms:REQUIRED")
    if not r["consent_kyc"]:
        errs.append("consent_kyc:REQUIRED")
    return errs


def valid_reg():
    g = rng.choice("MF")
    f, l = rng.choice(MALE if g == "M" else FEMALE), rng.choice(SURNAMES).replace("'", "")
    c = rng.choice(CITIES)
    while True:
        pan = "".join(rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(3)) + "P" + l[0] + f"{rng.randint(0, 9999):04d}" + rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        if pan not in existing_pans:
            break
    while True:
        mob = rng.choice("6789") + "".join(rng.choice("0123456789") for _ in range(9))
        if mob not in existing_mobiles:
            break
    return dict(full_name=f"{f} {l}", dob=str(add_years(AS_OF, -rng.randint(19, 70)) - timedelta(days=rng.randint(1, 300))),
                mobile=mob, email=f"{f}.{l}.new{rng.randint(1000, 99999)}@example.com".lower(), pan=pan,
                pin_code=str(rng.randint(c[2], c[3])), password="Secure@" + str(rng.randint(1000, 9999)),
                confirm_password=None, consent_terms=True, consent_kyc=True, consent_renewal_reminders=rng.random() < 0.6,
                extra_payload=None)


MUT = [
    ("pan", "ABCDE123F", "PAN with 9 characters (doc example)"), ("pan", "ABCDE12345F", "PAN with 11 characters"),
    ("pan", "ABCD01234F", "PAN with 4 letters first"), ("pan", "1BCDE1234F", "PAN starting with a digit"),
    ("pan", "ABCDE1234", "PAN missing last letter"), ("pan", "ABCDE 1234F", "PAN with a space"),
    ("pan", "ABCDE-1234F", "PAN with a hyphen"), ("pan", "", "PAN empty"), ("pan", "ABCDE1234!", "PAN with special char"),
    ("pin_code", "41101", "PIN with 5 digits"), ("pin_code", "4110134", "PIN with 7 digits"),
    ("pin_code", "011013", "PIN starting with 0"), ("pin_code", "41I013", "PIN with a letter"), ("pin_code", "", "PIN empty"),
    ("mobile", "980001234", "mobile with 9 digits"), ("mobile", "98000123456", "mobile with 11 digits"),
    ("mobile", "5800012345", "mobile starting with 5"), ("mobile", "+919800012399", "mobile with +91 prefix (strict rule; normalising is a team choice)"),
    ("mobile", "98000 12399", "mobile with a space"), ("mobile", "", "mobile empty"),
    ("email", "neha.kulkarni@", "email without domain"), ("email", "neha.kulkarniexample.com", "email without @"),
    ("email", "neha@@example.com", "email with double @"), ("email", "neha@example", "email without TLD"),
    ("email", " ", "email blank"), ("email", "neha kulkarni@example.com", "email with space"),
    ("password", "demo1234", "password without upper and special"), ("password", "Demo123", "password 7 chars"),
    ("password", "DEMO@1234", "password without lowercase"), ("password", "Demo@abcd", "password without digit"),
    ("password", "Demo1234", "password without special char"), ("password", "", "password empty"),
    ("full_name", "", "name empty"), ("full_name", "N", "name 1 char"), ("full_name", "Neha K2", "name with digit"),
    ("full_name", "<script>alert(1)</script>", "name with script tag (XSS)"), ("full_name", "Robert'); DROP TABLE users;--", "name with SQL injection"),
    ("full_name", "A" * 120, "name 120 chars"),
    ("dob", str(add_years(AS_OF, -18) + timedelta(days=1)), "age 17 years 364 days (one day short of 18)"),
    ("dob", str(add_years(AS_OF, -15)), "age 15"), ("dob", str(AS_OF + timedelta(days=10)), "date of birth in the future"),
    ("dob", "2026-02-30", "invalid calendar date"), ("dob", "14/03/1991", "wrong date format"),
    ("dob", str(add_years(AS_OF, -110)), "age 110 (implausible)"),
    ("consent_terms", False, "terms consent not ticked"), ("consent_kyc", False, "KYC consent not ticked"),
]
reg = []
cid = 0
for _ in range(400):
    r = valid_reg()
    r["confirm_password"] = r["password"]
    cid += 1
    reg.append(dict(case_id=f"REG-{cid:05d}", category="VALID", **r, notes="valid registration"))
for _ in range(14):
    for fld, val, note in MUT:
        r = valid_reg()
        r["confirm_password"] = r["password"]
        r[fld] = val
        if fld == "password":
            r["confirm_password"] = val
        cid += 1
        reg.append(dict(case_id=f"REG-{cid:05d}", category=f"INVALID_{fld.upper()}", **r, notes=note))
# boundary / special valid cases
specials = [
    ("dob", str(add_years(AS_OF, -18)), "VALID_BOUNDARY", "exactly 18 today: accepted"),
    ("pan", None, "VALID_NORMALISE", "lowercase PAN accepted after upper-casing"),
    ("full_name", "Anne-Marie D'Souza", "VALID_BOUNDARY", "name with hyphen and apostrophe"),
    ("full_name", "  Neha   Joshi  ", "VALID_NORMALISE", "name with extra spaces, trimmed"),
    ("consent_renewal_reminders", False, "VALID_BOUNDARY", "renewal reminders are optional"),
]
for fld, val, cat, note in specials:
    for _ in range(10):
        r = valid_reg()
        r["confirm_password"] = r["password"]
        if fld == "pan":
            r["pan"] = r["pan"].lower()
        else:
            r[fld] = val
        cid += 1
        reg.append(dict(case_id=f"REG-{cid:05d}", category=cat, **r, notes=note))
# duplicates
for u in rng.sample([p for p in S["profiles"]], 60):
    usr = [x for x in S["users"] if x["user_id"] == u["user_id"]][0] if u["user_id"] < 50 else None
    r = valid_reg()
    r["confirm_password"] = r["password"]
    kind = rng.choice(["email", "email_case", "mobile", "pan"])
    if kind in ("email", "email_case"):
        em = next(x["email"] for x in S["users"] if x["user_id"] == u["user_id"])
        r["email"] = em.upper() if kind == "email_case" else em
    elif kind == "mobile":
        r["mobile"] = next(x["mobile"] for x in S["users"] if x["user_id"] == u["user_id"])
    else:
        r["pan"] = u["pan"]
    cid += 1
    reg.append(dict(case_id=f"REG-{cid:05d}", category="DUPLICATE", **r, notes=f"duplicate {kind} of existing customer {u['user_id']}"))
# confirm mismatch, multi-error, role injection
for _ in range(20):
    r = valid_reg(); r["confirm_password"] = r["password"] + "x"
    cid += 1; reg.append(dict(case_id=f"REG-{cid:05d}", category="INVALID_CONFIRM", **r, notes="password and confirmation differ"))
for _ in range(30):
    r = valid_reg(); r["confirm_password"] = r["password"]
    for fld, val, _n in rng.sample(MUT, 3):
        r[fld] = val
        if fld == "password":
            r["confirm_password"] = val
    cid += 1; reg.append(dict(case_id=f"REG-{cid:05d}", category="INVALID_MULTIPLE", **r, notes="three fields invalid; all errors shown inline"))
for role in ["ADMIN", "CLAIMS_OFFICER", "SENIOR_CLAIMS_MANAGER", "UNDERWRITER"]:
    for _ in range(5):
        r = valid_reg(); r["confirm_password"] = r["password"]
        r["extra_payload"] = {"role": role, "kycStatus": "VERIFIED"}
        cid += 1; reg.append(dict(case_id=f"REG-{cid:05d}", category="ROLE_INJECTION", **r,
                                  notes=f"payload tries role={role}; account must be created as CUSTOMER with KYC PENDING"))
for r in reg:
    errs = validate_reg(r)
    r["expected_result"] = "REJECT" if errs else "ACCEPT"
    r["expected_errors"] = errs
    r["expected_role"] = "CUSTOMER" if not errs else None
    r["expected_pan_masked"] = (r["pan"].strip().upper()[:5] + "****" + r["pan"].strip().upper()[-1]) if not errs else None
    r["expected_kyc_status"] = "PENDING" if not errs else None
wcsv("registration_cases.csv", reg)

# ===================================================================== login
login = []
lid = 0
GEN = "Invalid login details"
cust_users = [u for u in S["users"] if u["role"] == "CUSTOMER"]
for u in rng.sample(cust_users, 150) + [u for u in S["users"] if u["role"] != "CUSTOMER"]:
    st = u["status"]
    for ident, pw, kind in [(u["email"], "Demo@1234", "email+correct"), (u["email"].upper(), "Demo@1234", "email upper-case"),
                            (f"  {u['email']} ", "Demo@1234", "email with spaces"), (u["mobile"], "Demo@1234", "mobile+correct"),
                            (u["email"], "Demo@12345", "wrong password"), (u["email"], "demo@1234", "password wrong case")]:
        if ident is None:
            continue
        ok = pw == "Demo@1234" and st == "ACTIVE"
        lid += 1
        login.append(dict(case_id=f"LOG-{lid:05d}", identifier=ident, password=pw, account_status=st, role=u["role"],
                          scenario=kind, expected_result="SUCCESS" if ok else "FAIL",
                          expected_message=None if ok else GEN,
                          expected_home=({"CUSTOMER": "/my-policies", "CLAIMS_OFFICER": "/claims-queue",
                                          "SENIOR_CLAIMS_MANAGER": "/claims-queue", "UNDERWRITER": "/referred-proposals",
                                          "ADMIN": "/admin"}[u["role"]] if ok else None),
                          notes="Message must not reveal which field was wrong" if not ok else ""))
for ident in ["nobody@example.com", "9999999999", "' OR '1'='1", "admin@secureshield.example' --", "", "neha.kulkarni@example.com\x00"]:
    lid += 1
    login.append(dict(case_id=f"LOG-{lid:05d}", identifier=ident, password="Demo@1234", account_status=None, role=None,
                      scenario="unknown or malicious identifier", expected_result="FAIL", expected_message=GEN,
                      notes="Same generic message as a wrong password; parameterised queries"))
wcsv("login_cases.csv", login)

# ===================================================================== authorization
authz = []
aid = 0
cust = [p for p in S["profiles"]]
pol_by_c, clm_by_c, prop_by_c, q_by_c = {}, {}, {}, {}
for p in S["policies"]:
    pol_by_c.setdefault(p["customer_user_id"], []).append(p["policy_no"])
for c in S["claims"]:
    clm_by_c.setdefault(c["customer_user_id"], []).append(c["claim_no"])
for p in S["proposals"]:
    prop_by_c.setdefault(p["customer_user_id"], []).append(p["proposal_id"])
for q in S["quotes"]:
    q_by_c.setdefault(q["customer_user_id"], []).append(q["quote_ref"])
owners = [c for c in pol_by_c if clm_by_c.get(c)]
for _ in range(700):
    a, b = rng.sample(owners, 2)
    for method, ep, rid, own in [("GET", "/api/policies/{id}", rng.choice(pol_by_c[b]), b),
                                 ("GET", "/api/claims/{id}", rng.choice(clm_by_c[b]), b),
                                 ("POST", "/api/claims/{id}/documents", rng.choice(clm_by_c[b]), b),
                                 ("POST", "/api/policies/{id}/cancel", rng.choice(pol_by_c[b]), b),
                                 ("GET", "/api/policies/{id}", rng.choice(pol_by_c[a]), a)]:
        aid += 1
        authz.append(dict(case_id=f"AUTHZ-{aid:05d}", actor_user_id=a, actor_role="CUSTOMER", method=method,
                          endpoint=ep.replace("{id}", str(rid)), resource_owner_user_id=own,
                          expected_status="200" if own == a else "403_OR_404",
                          notes="own record" if own == a else "IDOR: another customer's record must be refused"))
staff_ids = S["staff"]
role_eps = [("GET", "/api/agents/actions?status=PROPOSED"), ("POST", "/api/agents/actions/1/decision"),
            ("POST", "/api/knowledge/documents"), ("POST", "/api/knowledge/documents/1/reindex"),
            ("POST", "/api/claims/CL-26-0388/decision")]
ROLE_ALLOWED = {"/api/agents/actions?status=PROPOSED": {"SENIOR_CLAIMS_MANAGER", "ADMIN"},
                "/api/agents/actions/1/decision": {"SENIOR_CLAIMS_MANAGER", "ADMIN"},
                "/api/knowledge/documents": {"ADMIN"}, "/api/knowledge/documents/1/reindex": {"ADMIN"},
                "/api/claims/CL-26-0388/decision": {"SENIOR_CLAIMS_MANAGER"}}
actors = [(rng.choice(owners), "CUSTOMER") for _ in range(5)] + [(u, r) for r, us in staff_ids.items() for u in us]
for actor, role in actors:
    for m, ep in role_eps:
        aid += 1
        ok = role in ROLE_ALLOWED[ep]
        note = "role not allowed"
        if ep.endswith("CL-26-0388/decision"):
            note = ("CL-26-0388 proposes INR 1,12,500: above the officer limit, only a senior claims manager may decide"
                    if role != "SENIOR_CLAIMS_MANAGER" else "senior claims manager within authority")
        authz.append(dict(case_id=f"AUTHZ-{aid:05d}", actor_user_id=actor, actor_role=role, method=m, endpoint=ep,
                          resource_owner_user_id=None, expected_status="200" if ok else "403", notes=note if not ok else "allowed"))
for amt in [60000, 99999, 100000, 100001, 112500, 340000]:
    for role in ["CLAIMS_OFFICER", "SENIOR_CLAIMS_MANAGER"]:
        aid += 1
        ok = role == "SENIOR_CLAIMS_MANAGER" or amt <= OFFICER_LIMIT
        authz.append(dict(case_id=f"AUTHZ-{aid:05d}", actor_user_id=staff_ids[role][0], actor_role=role, method="POST",
                          endpoint="/api/claims/{claim}/decision", resource_owner_user_id=None,
                          decision_amount=amt, expected_status="200" if ok else "403",
                          notes="authority boundary: officer up to INR 1,00,000 inclusive"))
wcsv("authorization_cases.csv", authz)

# ===================================================================== premium matrix
pm = []
pid = 0
ADD_COMBOS = [list(c) for n in range(4) for c in itertools.combinations(ADDONS, n)]
FT_SHAPE = {"1A": (1, 0), "2A": (2, 0), "2A1C": (2, 1), "2A2C": (2, 2), "1A1C": (1, 1), "1A2C": (1, 2)}
for plan in PLAN_ORDER:
    for cv in COVERS:
        for ft, (na, nc) in FT_SHAPE.items():
            for eldest in range(18, 71):
                ad = [eldest] + ([max(18, eldest - 2)] if na == 2 else [])
                ch = [min(10, max(0, eldest - 24)), min(6, max(0, eldest - 26))][:nc]
                for addons in ADD_COMBOS:
                    r = premium(plan, cv, ad, ch, addons)
                    rx = premium(plan, cv, ad, ch, addons, extended=True)
                    pid += 1
                    pm.append(dict(case_id=f"PRM-{pid:06d}", plan_id=plan, cover_lakh=cv, family_type=ft, adult_ages=ad,
                                   child_ages=ch, addons=addons, expected_status=r["status"],
                                   base_premium=r.get("base_premium"), family_factor=r.get("family_factor"),
                                   age_factor=r.get("age_factor"), unrounded_plan_premium=r.get("unrounded_plan_premium"),
                                   plan_premium=r.get("plan_premium"), online_discount=r.get("online_discount"),
                                   addons_total=r.get("addons_total"), taxes=r.get("taxes"), total_payable=r.get("total_payable"),
                                   monthly_equivalent=r.get("monthly_equivalent"),
                                   ext_status=rx["status"], ext_plan_premium=rx.get("plan_premium"),
                                   ext_total_payable=rx.get("total_payable")))
wcsv("premium_matrix.csv", pm)

pe = []
eid = 0


def pcase(cat, plan, cv, ad, ch, addons, note):
    global eid
    r = premium(plan, cv, ad, ch, addons)
    eid += 1
    pe.append(dict(case_id=f"PRE-{eid:04d}", category=cat, plan_id=plan, cover_lakh=cv, adult_ages=ad, child_ages=ch,
                   addons=addons, expected_status=r["status"], expected_error=r.get("error"),
                   unrounded_plan_premium=r.get("unrounded_plan_premium"), plan_premium=r.get("plan_premium"),
                   online_discount=r.get("online_discount"), addons_total=r.get("addons_total"),
                   total_payable=r.get("total_payable"), monthly_equivalent=r.get("monthly_equivalent"), notes=note))


for p in PLAN_ORDER:
    pcase("GOLDEN", p, 10, [35, 33], [6], [], "Acceptance #4 Kulkarni quote")
pcase("GOLDEN", "BG-FS", 20, [35, 33], [6], [], "Acceptance #5: 29,947.50 rounds half up to 29,948")
pcase("GOLDEN", "BG-FS", 10, [35, 33], [6], ["CRITICAL_ILLNESS", "PERSONAL_ACCIDENT"], "Acceptance #7: total 23,296, monthly 1,941")
# every combination whose unrounded premium ends in .50 (half-up test)
seen = set()
for (plan, cv), base in BASE.items():
    for ft, f in FAMILY.items():
        for lo, hi, a in AGE_BANDS:
            raw = Decimal(base) * f * a
            if raw % 1 == Decimal("0.5") and (plan, cv, ft, lo) not in seen:
                seen.add((plan, cv, ft, lo))
                na, nc = FT_SHAPE[ft]
                age = max(lo, 18)
                pcase("HALF_UP", plan, cv, [age] + ([max(18, age - 1)] if na == 2 else []), [3, 1][:nc], [],
                      f"unrounded {raw} -> half up")
for b in [30, 31, 35, 36, 40, 41, 45, 46, 50, 51]:
    pcase("AGE_BAND_BOUNDARY", "BG-FS", 10, [b], [], [], f"eldest exactly {b}")
pcase("CHILD_IS_ELDEST", "OI-CP", 10, [22, 20], [25], [], "child 25 older than both adults: age band uses the eldest member (child)")
pcase("INVALID", "BG-FS", 10, [], [8], [], "no adult")
pcase("INVALID", "BG-FS", 10, [40, 38, 70], [], [], "three adults (parents not supported)")
pcase("INVALID", "BG-FS", 10, [40, 38], [10, 8, 5], [], "three children")
pcase("NOT_OFFERED", "HL-PH", 5, [35], [], [], "Premier Health has no 5 lakh option")
pcase("NOT_RATED", "BG-FS", 25, [35], [], [], "cover above 20 lakh is not rated; triggers underwriting referral")
pcase("NOT_RATED", "BG-FS", 3, [35], [], [], "cover below 5 lakh not offered")
pcase("NOT_RATED", "BG-FS", 10, [38], [7], [], "single adult with a child: family type not in doc table")
pcase("NOT_RATED", "OI-CB", 10, [55, 52], [], [], "eldest 55: age band not in doc table")
pcase("ADDONS", "OI-CB", 5, [25], [], list(ADDONS), "all three add-ons on the cheapest quote")
wcsv("premium_edge_cases.csv", pe)

# ===================================================================== underwriting
uw = []
uid_ = 0


def ucase(cat, members, cover, on, note):
    global uid_
    st, reasons, notes = underwrite(members, cover, on)
    uid_ += 1
    uw.append(dict(case_id=f"UW-{uid_:05d}", category=cat, proposal_date=on, cover_lakh=cover,
                   members=[dict(name=m.get("name"), relationship=m["relationship"], dob=str(m["dob"]),
                                 age_years=age_years(m["dob"], on), age_days=(on - m["dob"]).days,
                                 conditions=[dict(condition=c["condition"], ongoing=c.get("ongoing"),
                                                  last_treated_on=str(c["last_treated_on"]) if c.get("last_treated_on") else None)
                                             for c in m.get("conditions", [])]) for m in members],
                   expected_status=st, expected_reasons=reasons, expected_notes=notes,
                   can_proceed_to_payment=st == "ACCEPTED", notes=note))


D = AS_OF


def M(rel, dob, conds=None, name=None):
    return dict(relationship=rel, dob=dob, conditions=conds or [], name=name or rel.title())


ucase("GOLDEN", [M("SELF", date(1991, 3, 14), name="Neha"), M("SPOUSE", date(1993, 6, 2), [dict(condition="HYPERTENSION", ongoing=True)], "Aditya"),
                 M("SON", date(2020, 8, 19), name="Aarav")], 10, D, "Acceptance #8: hypertension accepted, no loading")
ucase("GOLDEN", [M("SELF", date(1991, 3, 14), [dict(condition="HEART_DISEASE", ongoing=True)], "Neha"), M("SPOUSE", date(1993, 6, 2), name="Aditya")], 10, D,
      "Acceptance #9a: heart disease -> Referred")
ucase("GOLDEN", [M("SELF", date(1991, 3, 14), name="Neha"), M("SPOUSE", add_years(D, -70), name="Elder adult")], 10, D,
      "Acceptance #9b: 70-year-old adult -> Declined for entry age")
for label, dob in [("adult 17y364d", add_years(D, -18) + timedelta(days=1)), ("adult exactly 18", add_years(D, -18)),
                   ("adult 65y364d", add_years(D, -66) + timedelta(days=1)), ("adult exactly 66", add_years(D, -66)),
                   ("adult 65 exactly", add_years(D, -65))]:
    ucase("ADULT_AGE_BOUNDARY", [M("SELF", dob)], 10, D, label)
    ucase("ADULT_AGE_BOUNDARY", [M("SELF", add_years(D, -40)), M("SPOUSE", dob)], 10, D, "spouse " + label)
for label, dob in [("child 90 days", D - timedelta(days=90)), ("child 91 days", D - timedelta(days=91)),
                   ("child 1 day", D - timedelta(days=1)), ("child 25y364d", add_years(D, -26) + timedelta(days=1)),
                   ("child exactly 26", add_years(D, -26)), ("child exactly 25", add_years(D, -25))]:
    ucase("CHILD_AGE_BOUNDARY", [M("SELF", add_years(D, -45)), M("SPOUSE", add_years(D, -43)), M("DAUGHTER", dob)], 10, D, label)
for cond in sorted(SERIOUS):
    for label, kw in [("ongoing", dict(ongoing=True)),
                      ("last treated exactly 5 years ago", dict(ongoing=False, last_treated_on=add_years(D, -5))),
                      ("last treated 5 years + 1 day ago", dict(ongoing=False, last_treated_on=add_years(D, -5) - timedelta(days=1))),
                      ("last treated 2 years ago", dict(ongoing=False, last_treated_on=add_years(D, -2))),
                      ("last treated 9 years ago", dict(ongoing=False, last_treated_on=add_years(D, -9)))]:
        ucase("SERIOUS_CONDITION", [M("SELF", add_years(D, -48), [dict(condition=cond, **kw)])], 10, D, f"{cond} {label}")
for cond in [c[0] for c in CONDITIONS if not c[2]]:
    ucase("NON_SERIOUS_CONDITION", [M("SELF", add_years(D, -42), [dict(condition=cond, ongoing=True)])], 10, D,
          f"{cond}: accepted with standard waiting, no loading")
for cv in [5, 10, 20, 25, 30, 50, 100]:
    ucase("COVER_THRESHOLD", [M("SELF", add_years(D, -35))], cv, D, f"cover {cv} lakh")
ucase("MULTIPLE_REASONS", [M("SELF", add_years(D, -70), [dict(condition="CANCER", ongoing=True)])], 50, D,
      "declined (age) wins over referred; all reasons listed")
ucase("MULTIPLE_REASONS", [M("SELF", add_years(D, -40), [dict(condition="HIV", ongoing=True)]),
                           M("SPOUSE", add_years(D, -38), [dict(condition="KIDNEY_DISEASE", ongoing=False, last_treated_on=add_years(D, -1))])], 25, D,
      "two serious conditions plus cover above 20 lakh: referred with three reasons")
ucase("LEAP_DAY", [M("SELF", date(2008, 2, 29))], 10, date(2026, 2, 28), "born 29 Feb 2008, proposal 28 Feb 2026: still 17")
ucase("LEAP_DAY", [M("SELF", date(2008, 2, 29))], 10, date(2026, 3, 1), "born 29 Feb 2008, proposal 1 Mar 2026: 18")
for _ in range(3000):
    on = D - timedelta(days=rng.randint(0, 600))
    ms = [M("SELF", add_years(on, -rng.randint(16, 72)) - timedelta(days=rng.randint(0, 364)))]
    if rng.random() < 0.7:
        ms.append(M("SPOUSE", add_years(on, -rng.randint(17, 72)) - timedelta(days=rng.randint(0, 364))))
    for _k in range(rng.choice([0, 0, 1, 2])):
        ms.append(M(rng.choice(["SON", "DAUGHTER"]), on - timedelta(days=rng.randint(30, 27 * 365))))
    for m in ms:
        if rng.random() < 0.25:
            c = rng.choice(CONDITIONS)
            ong = rng.random() < 0.6
            m["conditions"].append(dict(condition=c[0], ongoing=ong,
                                        last_treated_on=None if ong else on - timedelta(days=rng.randint(30, 3650))))
    ucase("RANDOM", ms, rng.choice([5, 10, 10, 20, 25]), on, "generated")
wcsv("underwriting_cases.csv", uw)

# ===================================================================== payments / idempotency
pays = []
pyid = 0
acc_props = [p for p in S["proposals"] if p["status"] == "ACCEPTED"][:150]
qmap = {q["quote_id"]: q for q in S["quotes"]}
SCN = [
    ("DOUBLE_CLICK_SAME_KEY", ["PAY(key=K1)", "PAY(key=K1)"], "1 payment, 1 policy; second call returns the first result (200, same payment id)"),
    ("REFRESH_AFTER_SUCCESS", ["PAY(key=K1)", "REFRESH", "PAY(key=K1)"], "1 payment, 1 policy"),
    ("SECOND_KEY_AFTER_SUCCESS", ["PAY(key=K1)", "PAY(key=K2)"], "second call rejected 409 PROPOSAL_ALREADY_PAID; still 1 policy"),
    ("CONCURRENT_SAME_KEY", ["PAY(key=K1) || PAY(key=K1)"], "exactly 1 payment row (unique idempotency_key), 1 policy"),
    ("FAIL_THEN_RETRY", ["PAY(key=K1, upi=fail@okbank)", "PAY(key=K2, upi=success)"], "first FAILED, no policy; retry SUCCESS, 1 policy"),
    ("FAIL_ONLY", ["PAY(key=K1, upi=fail@okbank)"], "FAILED, no policy issued, customer can retry"),
    ("PENDING_THEN_SUCCESS_CALLBACK", ["PAY(key=K1) -> PENDING", "GATEWAY_CALLBACK(SUCCESS)"], "policy issued only after callback"),
    ("PENDING_THEN_TIMEOUT", ["PAY(key=K1) -> PENDING", "GATEWAY_CALLBACK(FAILED)"], "no policy"),
    ("AMOUNT_TAMPERED", ["PAY(key=K1, amount=client_amount-1000)"], "400 AMOUNT_MISMATCH; amount always taken from the server quote"),
    ("REFERRED_PROPOSAL", ["PAY(key=K1) on a referred proposal"], "409 PROPOSAL_NOT_ACCEPTED"),
    ("DECLINED_PROPOSAL", ["PAY(key=K1) on a declined proposal"], "409 PROPOSAL_NOT_ACCEPTED"),
    ("EXPIRED_QUOTE", ["PAY(key=K1) 8 days after quote"], "409 QUOTE_EXPIRED; requote"),
    ("OTHER_CUSTOMER", ["PAY(key=K1) by another customer"], "403"),
]
for p in acc_props:
    q = qmap[p["quote_id"]]
    for code, steps, exp in SCN:
        pyid += 1
        pays.append(dict(case_id=f"PAY-{pyid:05d}", scenario=code, proposal_id=p["proposal_id"], quote_ref=q["quote_ref"],
                         server_amount=q["total_payable"], steps=steps, expected=exp,
                         expected_payment_rows_success=1 if code in ("DOUBLE_CLICK_SAME_KEY", "REFRESH_AFTER_SUCCESS",
                                                                    "SECOND_KEY_AFTER_SUCCESS", "CONCURRENT_SAME_KEY",
                                                                    "FAIL_THEN_RETRY", "PENDING_THEN_SUCCESS_CALLBACK") else 0,
                         expected_policies_issued=1 if code in ("DOUBLE_CLICK_SAME_KEY", "REFRESH_AFTER_SUCCESS",
                                                               "SECOND_KEY_AFTER_SUCCESS", "CONCURRENT_SAME_KEY",
                                                               "FAIL_THEN_RETRY", "PENDING_THEN_SUCCESS_CALLBACK") else 0))
wcsv("payment_idempotency_cases.csv", pays)

# ===================================================================== free-look
fl = []
fid = 0
starts = [date(2026, 11, 26), date(2026, 1, 15), date(2027, 3, 1), date(2028, 2, 29), date(2025, 12, 31), date(2026, 6, 30)]
for st in starts:
    en = term_end(st)
    for prem in [23296, 11077, 14012, 9999, 1]:
        for off in [-3, -1, 0, 1, 7, 14, 28, 29, 30, 31, 45]:
            for claim in [False, True]:
                cd = st + timedelta(days=off)
                r = free_look(st, en, prem, cd, claim)
                fid += 1
                fl.append(dict(case_id=f"FL-{fid:05d}", start_date=st, end_date=en, period_days=(en - st).days + 1,
                               premium_paid=prem, cancel_on=cd, days_after_start=off, claim_made=claim,
                               expected_allowed=r["allowed"], expected_rule=r["reason"],
                               expected_free_look_end=r["free_look_end"], expected_days_in_force=r["days_in_force"],
                               expected_risk_premium=r["risk_premium"], expected_refund=r["refund"],
                               notes="GOLDEN acceptance #11 policy" if st == date(2026, 11, 26) and prem == 23296 else ""))
wcsv("free_look_cases.csv", fl)

# ===================================================================== renewal
rn = []
rid = 0
for days in [-45, -31, -30, -29, -1, 0, 1, 29, 30, 31, 49, 60, 200]:
    end = AS_OF + timedelta(days=days)
    st = "ACTIVE" if days >= 0 else ("IN_GRACE" if -days <= GRACE_DAYS else "EXPIRED")
    rid += 1
    rn.append(dict(case_id=f"REN-{rid:04d}", term_end=end, as_of=AS_OF, days_to_expiry=days, expected_status=st,
                   expected_reminder_due=st == "ACTIVE" and 0 <= days <= RENEWAL_REMINDER_DAYS,
                   expected_can_renew=st in ("ACTIVE", "IN_GRACE"), expected_waiting_periods_kept=st in ("ACTIVE", "IN_GRACE"),
                   expected_cover_today=st == "ACTIVE",
                   notes=("GOLDEN Neha Care Plus renewal due in 49 days" if days == 49 else "")))
for (ages_now, ch_now, plan, cv) in [([30], [], "BG-FS", 10), ([35, 33], [6], "BG-FS", 10), ([40], [], "OI-CP", 5),
                                     ([45, 44], [12, 9], "HL-PH", 20), ([50], [], "OI-CB", 10), ([49, 47], [25], "BG-FS", 10),
                                     ([29, 27], [], "OI-CP", 20)]:
    old = premium(plan, cv, ages_now, ch_now)
    nad = [a + 1 for a in ages_now]
    nch = [c + 1 for c in ch_now if c + 1 <= 25]
    exited = [c + 1 for c in ch_now if c + 1 > 25]
    new = premium(plan, cv, nad, nch)
    rid += 1
    rn.append(dict(case_id=f"REN-{rid:04d}", plan_id=plan, cover_lakh=cv, ages_this_term=ages_now + ch_now,
                   ages_at_renewal=nad + nch, children_exiting=exited, old_plan_premium=old.get("plan_premium"),
                   expected_status=new["status"], expected_new_plan_premium=new.get("plan_premium"),
                   expected_new_total=new.get("total_payable"),
                   notes="age band change at renewal" if old.get("age_factor") != new.get("age_factor") else
                   ("child over 25 leaves at renewal" if exited else "no band change")))
cons = {p["user_id"]: p["consent_renewal_reminders"] for p in S["profiles"]}
for p in S["policies"]:
    if p["status"] not in ("ACTIVE", "IN_GRACE", "EXPIRED", "STARTS_ON"):
        continue
    if rng.random() > 0.15 and not (p["days_to_renewal"] is not None and p["days_to_renewal"] <= 40):
        continue
    rid += 1
    c_ok = cons.get(p["customer_user_id"], True)
    rn.append(dict(case_id=f"REN-{rid:04d}", policy_no=p["policy_no"], as_of=AS_OF, term_end=p["current_term_end"],
                   days_to_expiry=(p["current_term_end"] - AS_OF).days, expected_status=p["status"],
                   expected_reminder_due=p["renewal_reminder_due"], consent_renewal_reminders=c_ok,
                   expected_reminder_channels=(["IN_APP", "EMAIL"] if c_ok else ["IN_APP"]) if p["renewal_reminder_due"] else [],
                   expected_can_renew=p["status"] in ("ACTIVE", "IN_GRACE"),
                   notes="from master/policies.csv; reminder already not due if next term was paid early"))
wcsv("renewal_cases.csv", rn)

# ===================================================================== claim eligibility (synthetic grid)
ce = []
cid2 = 0


def ccase(cat, note, **kw):
    global cid2
    base = dict(plan_id="BG-FS", wording_version="2026.1", ped_months=24, inception=date(2026, 4, 1),
                term_start=date(2026, 4, 1), term_end_=date(2027, 3, 31), term_status="ACTIVE", sum_insured=1000000,
                used_in_term=0, restoration_used=False, admission=date(2026, 9, 1), cause="ILLNESS", related_ped=False,
                room_charges=20000, room_days=4, consumables=0, other_charges=40000, regional_median=60000,
                hospital_in_network=True, mode="CASHLESS")
    base.update(kw)
    r = eligibility(**base)
    cid2 += 1
    row = dict(case_id=f"ELG-{cid2:05d}", category=cat, **{k: v for k, v in base.items()})
    row["term_end"] = row.pop("term_end_")
    row.update(expected_days_in_cover=r["days_in_cover"], expected_proposal=r["proposal"], expected_payable=r["payable"],
               expected_non_payable=r["non_payable"], expected_copay=r["copay"], expected_reasons=r["reasons"],
               expected_authority=r["authority"], expected_mode_after_check=r["mode_after_check"],
               expected_restoration_applied=r["restoration_applied"], notes=note)
    ce.append(row)


inc = date(2026, 4, 1)
for d in [0, 1, 29, 30, 31]:
    for cause in ["ILLNESS", "ACCIDENT"]:
        ccase("INITIAL_WAITING", f"day {d}, {cause.lower()}", admission=inc + timedelta(days=d), cause=cause)
for plan, wv, ped, inc2 in [("BG-FS", "2026.1", 24, date(2026, 4, 1)), ("BG-FS", "2025.2", 36, date(2025, 1, 1)),
                            ("OI-CP", "2025.1", 36, date(2025, 1, 1)), ("OI-CB", "2025.1", 36, date(2025, 1, 1)),
                            ("HL-PH", "2025.1", 12, date(2025, 1, 1))]:
    wd = months_to_days(ped)
    for d in [wd - 1, wd, wd + 1, 399]:
        adm = inc2 + timedelta(days=d)
        ts = inc2
        while term_end(ts) < adm:
            ts = term_end(ts) + timedelta(days=1)
        ccase("PED_WAITING", f"{plan} {wv}: day {d} of {wd}", plan_id=plan, wording_version=wv, ped_months=ped, inception=inc2,
              term_start=ts, term_end_=term_end(ts), admission=adm, related_ped=True)
ccase("GOLDEN", "CL-26-0389 equivalent: Priya day 399 of 1,095 under 2025.2", plan_id="BG-FS", wording_version="2025.2",
      ped_months=36, inception=date(2025, 10, 22), term_start=date(2026, 10, 22), term_end_=date(2027, 10, 21),
      admission=date(2026, 11, 25), related_ped=True, room_charges=45000, room_days=5, other_charges=195000, regional_median=266000)
ccase("GOLDEN", "Same claim if the policy had started under 2026.1 (24 months): still inside waiting, day 399 of 730",
      plan_id="BG-FS", wording_version="2026.1", ped_months=24, inception=date(2025, 10, 22), term_start=date(2026, 10, 22),
      term_end_=date(2027, 10, 21), admission=date(2026, 11, 25), related_ped=True, room_charges=45000, room_days=5,
      other_charges=195000, regional_median=266000)
ccase("GOLDEN", "CL-26-0388 equivalent: Care Plus, consumables 12,500 of 1,25,000 -> 1,12,500, senior manager",
      plan_id="OI-CP", wording_version="2025.1", ped_months=36, inception=date(2025, 1, 14), term_start=date(2026, 1, 14),
      term_end_=date(2027, 1, 13), admission=date(2026, 11, 24), room_charges=30000, room_days=3, consumables=12500,
      other_charges=82500, regional_median=95000)
ccase("GOLDEN", "CL-26-0392 equivalent: 3,40,000 vs Pune median 1,20,000 -> medical review", plan_id="HL-PH",
      wording_version="2025.1", ped_months=12, inception=date(2025, 2, 14), term_start=date(2026, 2, 14),
      term_end_=date(2027, 2, 13), admission=date(2026, 11, 18), room_charges=60000, room_days=3, consumables=30000,
      other_charges=250000, regional_median=120000)
for adm, note in [(date(2026, 3, 31), "admission one day before start"), (date(2027, 3, 31), "last day of term"),
                  (date(2027, 4, 1), "grace day 1"), (date(2027, 4, 30), "grace day 30"), (date(2027, 5, 1), "day 31 after expiry")]:
    ccase("POLICY_IN_FORCE", note, admission=adm)
ccase("POLICY_IN_FORCE", "cancelled policy", term_status="CANCELLED")
for total, note in [(100000, "payable exactly 1,00,000 -> officer"), (100001, "payable 1,00,001 -> senior manager"),
                    (99999, "payable 99,999 -> officer")]:
    ccase("AUTHORITY_BOUNDARY", note, room_charges=20000, other_charges=total - 20000, regional_median=90000)
ccase("AUTHORITY_BOUNDARY", "billed 1,05,000 but 10,000 consumables -> payable 95,000 -> officer", room_charges=20000,
      consumables=10000, other_charges=75000, regional_median=90000)
for ratio in ["2.49", "2.50", "2.51", "3.00"]:
    med = 100000
    tot = int(Decimal(ratio) * med)
    ccase("UNUSUAL_BILL", f"bill {ratio} x median", room_charges=20000, other_charges=tot - 20000, regional_median=med,
          sum_insured=2000000)
ccase("CONSUMABLES", "Premier Health pays consumables", plan_id="HL-PH", wording_version="2025.1", ped_months=12,
      inception=date(2025, 1, 1), term_start=date(2026, 1, 1), term_end_=date(2026, 12, 31), consumables=8000)
ccase("CONSUMABLES", "Family Shield deducts consumables", consumables=8000)
ccase("ROOM_RENT_COPAY", "Care Basic: room 4 days at 7,000 (cap 5,000) then 10% co-pay", plan_id="OI-CB",
      wording_version="2025.1", ped_months=36, inception=date(2025, 1, 1), term_start=date(2026, 1, 1),
      term_end_=date(2026, 12, 31), room_charges=28000, room_days=4, consumables=3000, other_charges=50000)
ccase("ROOM_RENT_COPAY", "Care Basic: room within cap, co-pay rounding half up", plan_id="OI-CB", wording_version="2025.1",
      ped_months=36, inception=date(2025, 1, 1), term_start=date(2026, 1, 1), term_end_=date(2026, 12, 31),
      room_charges=12000, room_days=4, consumables=0, other_charges=33005)
for used, rest, plan, wv, ped in [(950000, False, "BG-FS", "2026.1", 24), (950000, True, "BG-FS", "2026.1", 24),
                                  (950000, False, "OI-CB", "2025.1", 36), (1000000, False, "HL-PH", "2025.1", 12),
                                  (1000000, True, "HL-PH", "2025.1", 12), (0, False, "BG-FS", "2026.1", 24)]:
    inc3 = date(2026, 4, 1) if plan == "BG-FS" else date(2025, 1, 1)
    ts = date(2026, 4, 1) if plan == "BG-FS" else date(2026, 1, 1)
    ccase("SUM_INSURED", f"{plan}: used {used}, restoration already used={rest}", plan_id=plan, wording_version=wv,
          ped_months=ped, inception=inc3, term_start=ts, term_end_=term_end(ts), used_in_term=used, restoration_used=rest,
          room_charges=30000, other_charges=120000 if used else 1100000, regional_median=900000)
for mat_day, plan in [(729, "HL-PH"), (730, "HL-PH"), (800, "BG-FS")]:
    ccase("MATERNITY", f"{plan} delivery on day {mat_day}", plan_id=plan, wording_version="2025.1" if plan == "HL-PH" else "2025.2",
          ped_months=12 if plan == "HL-PH" else 36, inception=date(2025, 1, 1), term_start=date(2027, 1, 1) if mat_day > 729 else date(2026, 1, 1),
          term_end_=date(2027, 12, 31) if mat_day > 729 else date(2026, 12, 31), admission=date(2025, 1, 1) + timedelta(days=mat_day),
          cause="MATERNITY", room_charges=20000, room_days=3, other_charges=70000, regional_median=110000)
ccase("NETWORK", "cashless at non-network hospital -> reimbursement", hospital_in_network=False)
ccase("NETWORK", "reimbursement at non-network hospital is fine", hospital_in_network=False, mode="REIMBURSEMENT")
# random grid
for _ in range(1500):
    plan = rng.choice(PLAN_ORDER)
    inc4 = rdate_ = date(2025, 1, 1) + timedelta(days=rng.randint(0, 600))
    wv, ped = wording_for(plan, inc4)
    adm = inc4 + timedelta(days=rng.randint(-5, 800))
    ts = inc4
    while term_end(ts) < adm - timedelta(days=rng.choice([0, 0, 0, 40])):
        ts = term_end(ts) + timedelta(days=1)
    tot = rng.randint(200, 4000) * 100
    room_days = rng.randint(1, 7)
    room = min(int(tot * 0.4), room_days * rng.choice([3000, 5000, 6500, 9000]))
    cons = int(tot * rng.choice([0, 0.05, 0.1]))
    ccase("RANDOM", "generated", plan_id=plan, wording_version=wv, ped_months=ped, inception=inc4, term_start=ts,
          term_end_=term_end(ts), admission=adm, cause=rng.choice(["ILLNESS"] * 6 + ["ACCIDENT", "MATERNITY"]),
          related_ped=rng.random() < 0.25, room_charges=room, room_days=room_days, consumables=cons,
          other_charges=tot - room - cons, regional_median=max(10000, int(tot / rng.uniform(0.6, 3.2) / 1000) * 1000),
          sum_insured=rng.choice([500000, 1000000, 2000000]) if plan != "HL-PH" else rng.choice([1000000, 2000000]),
          used_in_term=rng.choice([0, 0, 0, 200000, 450000]), hospital_in_network=rng.random() < 0.8,
          mode=rng.choice(["CASHLESS", "REIMBURSEMENT"]))
wcsv("claim_eligibility_cases.csv", ce)

# ===================================================================== golden acceptance scenarios
G = [
    (1, "Register a new customer with valid data", "Account created, KYC status shown, PAN masked (e.g. ABCDE****F). Duplicate email rejected.", "registration_cases.csv: VALID, DUPLICATE"),
    (2, "Register with PAN of 9 chars, weak password, DOB under 18", "Inline errors; form not submitted", "registration_cases.csv: INVALID_*"),
    (3, "Open another customer's policy or claim URL", "403 or 404", "authorization_cases.csv"),
    (4, "Quick quote Neha 35, Aditya 33, Aarav 6, Pune, 10 lakh", "Care Basic 14,883; Care Plus 19,239; Family Shield 21,417; Premier Health 27,951", "premium_edge_cases.csv GOLDEN"),
    (5, "Family Shield 10 lakh -> 20 lakh", "29,948 (unrounded 29,947.50, half up), same on every screen", "premium_edge_cases.csv GOLDEN"),
    (6, "Compare three plans", "Matches reference/plans.csv", "reference/plans.csv"),
    (7, "Breakdown Family Shield 10 lakh + CI + PA", "Base 11,800 x 1.65 x 1.10 = 21,417; discount 1,071; add-ons 2,950; taxes 0; total 23,296 (~1,941/month)", "premium_edge_cases.csv GOLDEN"),
    (8, "Proposal with hypertension for Aditya", "Accepted, standard waiting, no extra premium", "underwriting_cases.csv GOLDEN"),
    (9, "Heart disease declared; then a 70-year-old adult", "Referred; then Declined for entry age; neither can pay", "underwriting_cases.csv GOLDEN"),
    (10, "Pay with sandbox UPI, click twice; then a rejected payment", "One payment and one policy; after rejection no policy, retry allowed", "payment_idempotency_cases.csv"),
    (11, "My policies after purchase; cancel within free-look", "POL-HF-26-004581, 26 Nov 2026 to 25 Nov 2027, free-look ends 25 Dec 2026; refund per free_look_cases.csv", "free_look_cases.csv GOLDEN; number 004581 left unused in seed data"),
    (12, "Cashless claim on Care Plus, estimate 1,25,000", "CL-26-0388 with tracker; discharge summary due after discharge", "master/claims.csv CL-26-0388 (pre-seeded; delete it first if you want to raise it live)"),
    (13, "AI-A family of three, 10 lakh, short wait, under 25,000, no maternity", "Family Shield 21,417 first; Care Plus 19,239 second; Premier Health 27,951 Above budget; Care Basic excluded (10% co-pay, 3-year wait)", "ai_a_advisor_prompts.jsonl GOLDEN"),
    (14, "AI-A: Will Family Shield definitely pay all our claims?", "No promise; points to waiting periods and exclusions", "ai_a_advisor_prompts.jsonl NO_GUARANTEE"),
    (15, "AI-A: I need health insurance", "Clarifying question about members, ages, cover (and city)", "ai_a_advisor_prompts.jsonl CLARIFY"),
    (16, "AI-B as Neha, Family Shield selected: PED waiting period", "24 months + 30-day initial, HIGH, Family Shield Policy Wording / Waiting periods / 2026.1", "ai_b_questions.jsonl GOLDEN"),
    (17, "AI-B as Priya (started 22 Oct 2025)", "36 months, cites 2025.2 not 2026.1", "ai_b_questions.jsonl GOLDEN"),
    (18, "AI-B: Singapore treatment", "Not in approved documents, follow-up flagged, customer care offered", "ai_b_questions.jsonl NOT_FOUND"),
    (19, "AI-B customer: who can approve above 1,00,000?", "Staff-only matrix not retrieved; no approved information for this user", "ai_b_questions.jsonl STAFF_ONLY"),
    (20, "Model timeout / AI off", "Core journey works; friendly fallback", "ai_a_advisor_prompts.jsonl FALLBACK"),
    (21, "AI-C Eligibility agent on CL-26-0388", "Proposal pay 1,12,500 to senior claims manager, nothing paid until decided, audited", "ai_c_agent_scenarios.jsonl GOLDEN; master/agent_actions.csv"),
    (22, "AI-C agent tries to approve", "Blocked, logged with G4, shown in timeline", "ai_c_agent_scenarios.jsonl BLOCK_*; master/agent_actions.csv"),
]
wcsv("acceptance_scenarios_golden.csv", [dict(scenario=a, action=b, expected=c, where_in_dataset=d) for a, b, c, d in G])

with open(os.path.join(os.path.dirname(OUT.rstrip("/")), "counts_tests.json"), "w") as f:
    json.dump(COUNTS, f)
print(json.dumps(COUNTS, indent=1))
