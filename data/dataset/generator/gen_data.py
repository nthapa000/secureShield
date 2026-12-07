"""Generate coherent SecureShield master/transactional data.

Usage: python3 gen_data.py OUT_DIR [SCALE]
Deterministic (fixed seed). SCALE multiplies the customer count (default 1.0 = 15,000 customers).
"""
import csv, json, os, pickle, random, sys, uuid
from datetime import date, datetime, timedelta, time
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import *  # noqa
from refdata import *  # noqa

OUT = sys.argv[1]
SCALE = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
N_CUST = int(25000 * SCALE)
rng = random.Random(20261125)
DEMO_HASH = "$2b$10$bsEKs17MF8r64zmZYaghzO52QSkhJR.QnMfZvJdQCukMH3mQoFDNK"  # bcrypt of Demo@1234
DATA_START = date(2025, 1, 1)


def uid():
    return str(uuid.UUID(int=rng.getrandbits(128), version=4))


def rdate(a, b):
    if b <= a:
        return a
    return a + timedelta(days=rng.randint(0, (b - a).days))


def rdt(d, h0=8, h1=22):
    return datetime.combine(d, time(rng.randint(h0, h1 - 1), rng.randint(0, 59), rng.randint(0, 59)))


def wcsv(rel, header, rows):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(header)
        for r in rows:
            wr.writerow(["" if r.get(h) is None else (str(r[h]).lower() if isinstance(r[h], bool) else
                         (json.dumps(r[h], ensure_ascii=False) if isinstance(r[h], (list, dict)) else r[h]))
                         for h in header])
    return len(rows)


def J(x):
    return json.dumps(x, ensure_ascii=False, default=str)


COUNTS = {}

# =====================================================================  reference
cities = []
for i, (c, st, p0, p1, fac, wt) in enumerate(CITIES, 1):
    cities.append(dict(city_id=i, city=c, state=st, pin_from=p0, pin_to=p1, cost_factor=fac, weight=wt))
CITY = {c["city"]: c for c in cities}

hospitals = []
hid = 0
for c in cities:
    n = max(6, c["weight"] * 2)
    used = set()
    for k in range(n):
        while True:
            nm = f"{rng.choice(HOSPITAL_WORDS_A)} {rng.choice(HOSPITAL_WORDS_B)}"
            if nm not in used:
                used.add(nm)
                break
        hid += 1
        hospitals.append(dict(hospital_id=hid, name=nm, city=c["city"], state=c["state"],
                              pin_code=rng.randint(c["pin_from"], c["pin_to"]),
                              network_orion=rng.random() < 0.62, network_bluecrest=rng.random() < 0.80,
                              network_harbor=rng.random() < 0.92))
# golden hospitals
for nm, city, net in [("Sunrise Care Hospital", "Pune", (True, True, True)),
                      ("Lakeshore Ortho Hospital", "Kochi", (True, True, True)),
                      ("Deccan Lifeline Hospital", "Pune", (True, True, True)),
                      ("Banjara Hills Medical Centre", "Hyderabad", (True, True, True)),
                      ("Kalyani Nagar Surgical Hospital", "Pune", (True, True, True))]:
    hid += 1
    c = CITY[city]
    hospitals.append(dict(hospital_id=hid, name=nm, city=city, state=c["state"],
                          pin_code=c["pin_from"] + 12, network_orion=net[0], network_bluecrest=net[1],
                          network_harbor=net[2], golden=True))
HOSP_BY_CITY = {}
for h in hospitals:
    HOSP_BY_CITY.setdefault(h["city"], []).append(h)
HOSP = {h["hospital_id"]: h for h in hospitals}
NET_KEY = {"INS-ORION": "network_orion", "INS-BLUECREST": "network_bluecrest", "INS-HARBOR": "network_harbor"}

PROC = {p[0]: dict(code=p[0], name=p[1], cause=p[2], pune_median=p[3], days=p[4], related=p[5]) for p in PROCEDURES}
medians = []
MED = {}
for p in PROC.values():
    for c in cities:
        m = int(round(p["pune_median"] * c["cost_factor"] / 1000.0)) * 1000
        MED[(p["code"], c["city"])] = m
        medians.append(dict(procedure_code=p["code"], city=c["city"], median_bill=m, sample_size=rng.randint(40, 900),
                            as_of=AS_OF))
COND = {c[0]: dict(code=c[0], label=c[1], serious=c[2]) for c in CONDITIONS}
NONSER = [c for c in COND if not COND[c]["serious"]]
SER = [c for c in COND if COND[c]["serious"]]

# =====================================================================  staff users
users, profiles, dependents = [], [], []
staff = [
    ("sunil.pawar@secureshield.example", "Sunil Pawar", "CLAIMS_OFFICER", 100000),
    ("rahul.verma@secureshield.example", "Rahul Verma", "SENIOR_CLAIMS_MANAGER", None),
    ("meena.iyer@secureshield.example", "Meena Iyer", "UNDERWRITER", None),
    ("admin@secureshield.example", "SecureShield Admin", "ADMIN", None),
    ("farah.khan@secureshield.example", "Farah Khan", "CLAIMS_OFFICER", 100000),
    ("vinod.rao@secureshield.example", "Vinod Rao", "CLAIMS_OFFICER", 100000),
    ("lata.menon@secureshield.example", "Lata Menon", "CLAIMS_OFFICER", 100000),
    ("arvind.shetty@secureshield.example", "Arvind Shetty", "SENIOR_CLAIMS_MANAGER", None),
    ("gopal.krishnan@secureshield.example", "Gopal Krishnan", "UNDERWRITER", None),
]
next_uid = 1
STAFF = {}
for em, nm, role, lim in staff:
    users.append(dict(user_id=next_uid, role=role, email=em, mobile=None, full_name=nm,
                      password_hash=DEMO_HASH, status="ACTIVE", authority_limit=lim,
                      created_at=datetime(2024, 11, 1, 9, 0), is_demo_account=em in
                      ("sunil.pawar@secureshield.example", "rahul.verma@secureshield.example",
                       "meena.iyer@secureshield.example", "admin@secureshield.example")))
    STAFF.setdefault(role, []).append(next_uid)
    next_uid += 1

# =====================================================================  customers
used_pan, used_mob, used_email = set(), set(), set()
LET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def make_pan(surname):
    init = surname.replace("'", "")[0].upper()
    while True:
        p = "".join(rng.choice(LET) for _ in range(3)) + "P" + init + f"{rng.randint(0, 9999):04d}" + rng.choice(LET)
        if p not in used_pan:
            used_pan.add(p)
            return p


def make_mobile():
    while True:
        m = rng.choice("6789") + "".join(rng.choice("0123456789") for _ in range(9))
        if m not in used_mob:
            used_mob.add(m)
            return m


def make_email(first, last, salt):
    base = f"{first}.{last}".lower().replace("'", "").replace(" ", "")
    e = f"{base}@example.com"
    k = 1
    while e in used_email:
        k += 1
        e = f"{base}{salt if k == 2 else k}@example.com"
    used_email.add(e)
    return e


def age_pick():
    band = rng.choices([(18, 24), (25, 34), (35, 44), (45, 54), (55, 65), (66, 75)], [8, 30, 30, 18, 10, 4])[0]
    return rng.randint(*band)


def dob_for_age(a, on=AS_OF):
    hi = add_years(on, -a)
    lo = add_years(on, -a - 1) + timedelta(days=1)
    return rdate(lo, hi)


def addr(city):
    return f"{rng.randint(1, 499)}, {rng.choice(['MG Road', 'Station Road', 'Park Street', 'Lake View Road', 'Temple Street', 'Hill Road', 'Ring Road', 'Main Bazaar', 'Nehru Nagar', 'Gandhi Path'])}, {city}"


CUST = {}  # user_id -> dict
next_dep = 1


def add_customer(first, last, gender, dob, city, pin, created, email=None, mobile=None, pan=None,
                 kyc="VERIFIED", mob_ver=True, status="ACTIVE", golden=False, renew_consent=True):
    global next_uid
    u = next_uid
    next_uid += 1
    email = email or make_email(first, last, u)
    if email not in used_email:
        used_email.add(email)
    mobile = mobile or make_mobile()
    used_mob.add(mobile)
    pan = pan or make_pan(last)
    used_pan.add(pan)
    users.append(dict(user_id=u, role="CUSTOMER", email=email, mobile=mobile, full_name=f"{first} {last}",
                      password_hash=DEMO_HASH, status=status, authority_limit=None, created_at=created,
                      is_demo_account=golden))
    c = dict(user_id=u, full_name=f"{first} {last}", first=first, last=last, gender=gender, dob=dob,
             pan=pan, pan_masked=pan[:5] + "****" + pan[-1], pin_code=pin, city=city, state=CITY[city]["state"],
             address=addr(city), kyc_status=kyc, mobile_verified=mob_ver, consent_terms_at=created,
             consent_kyc_at=created, consent_renewal_reminders=renew_consent, created_at=created, golden=golden,
             deps=[])
    CUST[u] = c
    profiles.append(c)
    return c


def add_dep(c, name, rel, dob, gender):
    global next_dep
    d = dict(dependent_id=next_dep, customer_user_id=c["user_id"], full_name=name, relationship=rel,
             dob=dob, gender=gender)
    next_dep += 1
    c["deps"].append(d)
    dependents.append(d)
    return d


# ---- golden customers (section 3.12)
neha = add_customer("Neha", "Kulkarni", "F", date(1991, 3, 14), "Pune", 411013, datetime(2025, 1, 10, 11, 5),
                    email="neha.kulkarni@example.com", mobile="9800012345", pan="AKZPK4821M", golden=True)
aditya = add_dep(neha, "Aditya Kulkarni", "SPOUSE", date(1993, 6, 2), "M")
aarav = add_dep(neha, "Aarav Kulkarni", "SON", date(2020, 8, 19), "M")
priya = add_customer("Priya", "Nair", "F", date(1988, 7, 9), "Kochi", 682020, datetime(2025, 10, 15, 10, 20),
                     email="priya.nair@example.com", mobile="9800023456", pan="BQNPN6203K", golden=True)
arjun = add_customer("Arjun", "Deshpande", "M", date(1990, 2, 21), "Pune", 411038, datetime(2025, 5, 30, 18, 40),
                     email="arjun.deshpande@example.com", mobile="9800034567", pan="CRDPD1187Q", golden=True)
kavya = add_customer("Kavya", "Reddy", "F", date(1994, 11, 5), "Hyderabad", 500034, datetime(2025, 3, 2, 9, 15),
                     email="kavya.reddy@example.com", mobile="9800045678", pan="DKRPR5540T", golden=True)
sameer = add_customer("Sameer", "Joshi", "M", date(1984, 9, 30), "Pune", 411001, datetime(2025, 2, 11, 16, 0),
                      email="sameer.joshi@example.com", mobile="9800056789", pan="EJSPJ9032H", golden=True)
# KYC pending demo user (registration done, KYC not verified)
pend = add_customer("Rohit", "Sharma", "M", date(1996, 4, 12), "Delhi", 110017, datetime(2026, 11, 20, 12, 0),
                    email="rohit.sharma.pending@example.com", mobile="9800067890", pan="FSHPS2211A", kyc="PENDING",
                    mob_ver=False, golden=True)

city_w = [c["weight"] for c in cities]
for i in range(N_CUST):
    g = rng.choice("MF")
    first = rng.choice(MALE if g == "M" else FEMALE)
    last = rng.choice(SURNAMES)
    a = age_pick()
    dob = dob_for_age(a)
    cty = rng.choices(cities, city_w)[0]
    span = (AS_OF - date(2024, 12, 1)).days
    created = rdt(date(2024, 12, 1) + timedelta(days=int(span * rng.random() ** 1.7)))
    b18 = add_years(dob, 18)
    if created.date() < b18:  # nobody signs up before turning 18
        created = rdt(rdate(b18, AS_OF))
    st = rng.choices(["ACTIVE", "LOCKED", "DEACTIVATED"], [97, 2, 1])[0]
    c = add_customer(first, last, g, dob, cty["city"], rng.randint(cty["pin_from"], cty["pin_to"]), created,
                     kyc="VERIFIED" if rng.random() < 0.88 else "PENDING", mob_ver=rng.random() < 0.93, status=st,
                     renew_consent=rng.random() < 0.7)
    married = rng.random() < (0.15 if a < 25 else 0.5 if a <= 30 else 0.8)
    if married:
        sg = "F" if g == "M" else "M"
        sa = max(18, a + (rng.randint(-6, 0) if g == "M" else rng.randint(0, 6)))
        add_dep(c, f"{rng.choice(MALE if sg == 'M' else FEMALE)} {last}", "SPOUSE", dob_for_age(sa), sg)
    if (married and a >= 24) or (not married and a >= 28 and rng.random() < 0.08):
        nk = rng.choices([0, 1, 2, 3], [0.3, 0.35, 0.3, 0.05])[0]
        maxage = min(27, a - 22)
        for _ in range(nk):
            if rng.random() < 0.03:
                cd = AS_OF - timedelta(days=rng.randint(10, 150))  # newborn edge
            else:
                cd = dob_for_age(rng.randint(0, max(0, maxage)))
            cg = rng.choice("MF")
            add_dep(c, f"{rng.choice(MALE if cg == 'M' else FEMALE)} {last}", "SON" if cg == "M" else "DAUGHTER", cd, cg)

# =====================================================================  quotes
quotes = []
qseq = 0
unrated = {"AGE_BAND_NOT_RATED": 0, "FAMILY_TYPE_NOT_RATED": 0, "PLAN_COVER_NOT_OFFERED": 0}
PLAN_W = {"OI-CB": 0.2, "OI-CP": 0.25, "BG-FS": 0.35, "HL-PH": 0.2}


def member_snapshot(c, on, include_spouse=True, max_children=2, child_prob=1.0):
    ms = [dict(ref=f"SELF", name=c["full_name"], relationship="SELF", dob=c["dob"], gender=c["gender"], dep_id=None)]
    for d in c["deps"]:
        if d["dob"] > on:
            continue
        if d["relationship"] == "SPOUSE" and include_spouse:
            ms.append(dict(ref=f"D{d['dependent_id']}", name=d["full_name"], relationship="SPOUSE", dob=d["dob"],
                           gender=d["gender"], dep_id=d["dependent_id"]))
    kids = [d for d in c["deps"] if d["relationship"] in ("SON", "DAUGHTER") and d["dob"] <= on
            and age_years(d["dob"], on) <= 25]
    kids.sort(key=lambda d: d["dob"], reverse=True)
    for d in kids[:max_children]:
        if rng.random() < child_prob:
            ms.append(dict(ref=f"D{d['dependent_id']}", name=d["full_name"], relationship=d["relationship"],
                           dob=d["dob"], gender=d["gender"], dep_id=d["dependent_id"]))
    return ms


def split_ages(ms, on):
    ad = [age_years(m["dob"], on) for m in ms if m["relationship"] in ("SELF", "SPOUSE")]
    ch = [age_years(m["dob"], on) for m in ms if m["relationship"] not in ("SELF", "SPOUSE")]
    return ad, ch


def make_quote(c, qd, plan, cover, ms, addons, status_hint=None):
    global qseq
    ad, ch = split_ages(ms, qd)
    pr = premium(plan, cover, ad, ch, addons)
    if pr["status"] != "OK":
        return None, pr
    qseq += 1
    code = PLANS[plan]["code"]
    q = dict(quote_id=qseq, quote_ref=f"{code}-{cover}L-{qd.year}-{qd.month:02d}{qd.day:02d}-{qseq:05d}",
             customer_user_id=c["user_id"], plan_id=plan, sum_insured=cover * 100000, cover_lakh=cover,
             members=[dict(relationship=m["relationship"], name=m["name"], age=age_years(m["dob"], qd)) for m in ms],
             family_type=pr["family_type"], eldest_age=pr["eldest_age"], base_premium=pr["base_premium"],
             family_factor=pr["family_factor"], age_factor=pr["age_factor"], plan_premium=pr["plan_premium"],
             online_discount=pr["online_discount"], addons=list(addons), addons_total=pr["addons_total"],
             taxes=pr["taxes"], total_payable=pr["total_payable"], monthly_equivalent=pr["monthly_equivalent"],
             created_at=rdt(qd), valid_till=qd + timedelta(days=QUOTE_VALID_DAYS),
             status="EXPIRED" if qd + timedelta(days=QUOTE_VALID_DAYS) < AS_OF else "ACTIVE",
             _ms=ms, _date=qd, _cust=c)
    quotes.append(q)
    return q, pr


def pick_addons():
    a = []
    if rng.random() < 0.25: a.append("CRITICAL_ILLNESS")
    if rng.random() < 0.30: a.append("PERSONAL_ACCIDENT")
    if rng.random() < 0.15: a.append("OPD")
    return a


for c in profiles:
    if c["golden"]:
        continue
    nq = rng.choices([0, 1, 2, 3, 4], [12, 45, 26, 11, 6])[0]
    start = max(c["created_at"].date(), DATA_START)
    for _ in range(nq):
        qd = rdate(start, AS_OF)
        ms = member_snapshot(c, qd, include_spouse=rng.random() < 0.85, child_prob=0.9)
        plan = rng.choices(list(PLAN_W), list(PLAN_W.values()))[0]
        cover = rng.choices(COVERS, [0.25, 0.5, 0.25])[0]
        q, pr = make_quote(c, qd, plan, cover, ms, pick_addons())
        if q is None:
            unrated[pr["status"]] = unrated.get(pr["status"], 0) + 1
            if pr["status"] == "PLAN_COVER_NOT_OFFERED":
                make_quote(c, qd, "BG-FS", cover, ms, pick_addons())
            elif pr["status"] == "FAMILY_TYPE_NOT_RATED":
                make_quote(c, qd, plan, cover, ms[:1], pick_addons())

# =====================================================================  proposals / underwriting / payments
proposals, prop_members, nominees, payments = [], [], [], []
pseq = pmseq = nseq = payseq = 0


def gen_conditions(m, on):
    a = age_years(m["dob"], on)
    out = []
    adult = m["relationship"] in ("SELF", "SPOUSE")
    if adult:
        if rng.random() < 0.05 + a * 0.006:
            for cond in rng.sample(NONSER, rng.choice([1, 1, 2])):
                if cond == "PCOS" and m["gender"] != "F":
                    continue
                yrs = rng.randint(0, max(0, min(10, a - 16)))
                dg = rdate(add_years(on, -yrs - 1), add_years(on, -yrs)) if yrs else rdate(on - timedelta(days=330), on - timedelta(days=20))
                out.append(dict(condition=cond, diagnosed_on=dg, ongoing=True, last_treated_on=None))
        if a > 30 and rng.random() < 0.03:
            cond = rng.choice(SER)
            dg = rdate(add_years(on, -12), add_years(on, -1))
            ongoing = rng.random() < 0.5
            lt = None if ongoing else rdate(dg, on - timedelta(days=30))
            out.append(dict(condition=cond, diagnosed_on=dg, ongoing=ongoing, last_treated_on=lt))
    else:
        if rng.random() < 0.04:
            out.append(dict(condition="ASTHMA", diagnosed_on=rdate(m["dob"] + timedelta(days=400), on) if (on - m["dob"]).days > 500 else on - timedelta(days=30), ongoing=True, last_treated_on=None))
    return out


def nominee_for(c, ms):
    sp = [m for m in ms if m["relationship"] == "SPOUSE"]
    if sp and rng.random() < 0.85:
        base = [dict(name=sp[0]["name"], relationship="SPOUSE", share=100)]
    else:
        rel = rng.choice(["FATHER", "MOTHER", "BROTHER", "SISTER"])
        g = "M" if rel in ("FATHER", "BROTHER") else "F"
        base = [dict(name=f"{rng.choice(MALE if g == 'M' else FEMALE)} {c['last']}", relationship=rel, share=100)]
    if rng.random() < 0.08:
        rel = rng.choice(["FATHER", "MOTHER"])
        g = "M" if rel == "FATHER" else "F"
        s1 = rng.choice([50, 60, 70])
        base[0]["share"] = s1
        base.append(dict(name=f"{rng.choice(MALE if g == 'M' else FEMALE)} {c['last']}", relationship=rel, share=100 - s1))
    return base


contracts = []  # filled at payment success
CAP26 = [0]
for q in quotes:
    c = q["_cust"]
    already = sum(1 for p in c.get("_props", []))
    if already >= 2 or rng.random() > (0.5 if already == 0 else 0.1):
        continue
    if q["_date"].year == 2026 and CAP26[0] >= 4450:
        continue
    pd = q["_date"] + timedelta(days=rng.randint(0, 6))
    if pd > AS_OF:
        continue
    ms = [dict(m) for m in q["_ms"]]
    changed = False
    r = rng.random()
    if r < 0.012:  # spouse 66-74 added after quote -> Declined (doc scenario 9)
        ms = [m for m in ms if m["relationship"] != "SPOUSE"]
        ms.append(dict(ref="X", name=f"{rng.choice(MALE + FEMALE)} {c['last']}", relationship="SPOUSE",
                       dob=dob_for_age(rng.randint(66, 74), pd), gender=rng.choice("MF"), dep_id=None))
        changed = True
    for m in ms:
        m["conditions"] = gen_conditions(m, pd)
    st, reasons, notes = underwrite(ms, q["cover_lakh"], pd)
    pseq += 1
    uw_dec, uw_by, uw_at = None, None, None
    if st == "REFERRED":
        if pd < AS_OF - timedelta(days=5):
            uw_dec = rng.choices(["ACCEPTED_BY_UNDERWRITER", "DECLINED_BY_UNDERWRITER"], [55, 45])[0]
            uw_by = rng.choice(STAFF["UNDERWRITER"])
            uw_at = rdt(pd + timedelta(days=rng.randint(1, 4)))
        else:
            uw_dec = "PENDING"
    prop = dict(proposal_id=pseq, proposal_ref=f"PRP-{pd.year % 100:02d}-{pseq:06d}", quote_id=q["quote_id"],
                customer_user_id=c["user_id"], plan_id=q["plan_id"], sum_insured=q["sum_insured"],
                status=st, underwriting_reasons=reasons, underwriting_notes=notes, underwriter_decision=uw_dec,
                underwriter_user_id=uw_by, underwriter_decided_at=uw_at, members_changed_after_quote=changed,
                address=c["address"], pin_code=c["pin_code"], declaration_true_complete=True,
                wording_read_confirmed=True, submitted_at=rdt(pd), _date=pd, _ms=ms, _q=q, _cust=c)
    proposals.append(prop)
    c.setdefault("_props", []).append(prop)
    q["status"] = "CONVERTED"
    for m in ms:
        pmseq += 1
        m["pm_id"] = pmseq
        prop_members.append(dict(proposal_member_id=pmseq, proposal_id=pseq, name=m["name"],
                                 relationship=m["relationship"], dob=m["dob"], gender=m["gender"],
                                 age_at_proposal=age_years(m["dob"], pd), has_existing_condition=bool(m["conditions"]),
                                 declared_conditions=[dict(condition=x["condition"], diagnosed_on=str(x["diagnosed_on"]),
                                                           ongoing=x["ongoing"],
                                                           last_treated_on=str(x["last_treated_on"]) if x["last_treated_on"] else None)
                                                      for x in m["conditions"]],
                                 dependent_id=m.get("dep_id")))
    for n in nominee_for(c, ms):
        nseq += 1
        nominees.append(dict(nominee_id=nseq, proposal_id=pseq, **n))
    payable = st == "ACCEPTED" or uw_dec == "ACCEPTED_BY_UNDERWRITER"
    if not payable or rng.random() > 0.93:
        prop["payment_state"] = "NOT_PAYABLE" if not payable else "ABANDONED"
        continue
    ready = pd if st == "ACCEPTED" else uw_at.date()
    pay_d = ready + timedelta(days=rng.randint(0, 2))
    if pay_d > AS_OF:
        prop["payment_state"] = "AWAITING_PAYMENT"
        continue
    attempts = []
    r = rng.random()
    if r < 0.08:
        attempts.append(rng.choice(["FAILED_SANDBOX_DECLINED", "FAILED_TIMEOUT", "FAILED_USER_CANCELLED"]))
        if rng.random() < 0.85:
            attempts.append("SUCCESS")
    elif r < 0.10 and pay_d >= AS_OF - timedelta(days=1):
        attempts.append("PENDING")
    else:
        attempts.append("SUCCESS")
    t0 = rdt(pay_d)
    method = rng.choices(["UPI", "CARD", "NETBANKING"], [60, 25, 15])[0]
    succ_pay = None
    for k, a in enumerate(attempts):
        payseq += 1
        stt = "SUCCESS" if a == "SUCCESS" else ("PENDING" if a == "PENDING" else "FAILED")
        ref = (f"{c['first'][:2].lower()}***@okbank" if method == "UPI" else
               f"card ****{rng.randint(1000, 9999)}" if method == "CARD" else rng.choice(["SBX Bank A", "SBX Bank B", "SBX Bank C"]))
        pay = dict(payment_id=payseq, proposal_id=pseq, purpose="NEW_POLICY", policy_no=None, term_no=1,
                   method=method, payer_ref_masked=ref, amount=q["total_payable"], currency="INR", status=stt,
                   failure_reason=a.replace("FAILED_", "") if stt == "FAILED" else None,
                   idempotency_key=uid(), gateway_txn_id=f"SBX{rng.randint(10**11, 10**12 - 1)}",
                   duplicate_submissions_ignored=rng.choice([0, 0, 0, 0, 1, 2]) if stt == "SUCCESS" else 0,
                   created_at=t0 + timedelta(minutes=3 * k))
        payments.append(pay)
        if stt == "SUCCESS":
            succ_pay = pay
    prop["payment_state"] = "PAID" if succ_pay else ("PAYMENT_PENDING" if attempts[-1] == "PENDING" else "PAYMENT_FAILED")
    if succ_pay and succ_pay["created_at"].year == 2026:
        CAP26[0] += 1
        assert CAP26[0] <= 4578
    if succ_pay:
        start = pay_d + timedelta(days=1 if rng.random() < 0.85 else rng.randint(2, 30))
        contracts.append(dict(prop=prop, pay=succ_pay, issue_dt=succ_pay["created_at"], inception=start))

# =====================================================================  golden contracts
def golden_contract(c, ms, plan, cover, inception, addons, policy_no):
    issue = datetime.combine(inception - timedelta(days=1), time(14, 30))
    for m in ms:
        m.setdefault("conditions", [])
    global pseq, pmseq, nseq, payseq
    ad, ch = split_ages(ms, inception - timedelta(days=1))
    pr = premium(plan, cover, ad, ch, addons)
    q, _ = make_quote(c, inception - timedelta(days=2), plan, cover, ms, addons)
    q["status"] = "CONVERTED"
    pseq += 1
    pd = inception - timedelta(days=1)
    st, reasons, notes = underwrite(ms, cover, pd)
    prop = dict(proposal_id=pseq, proposal_ref=f"PRP-{pd.year % 100:02d}-{pseq:06d}", quote_id=q["quote_id"],
                customer_user_id=c["user_id"], plan_id=plan, sum_insured=cover * 100000, status=st,
                underwriting_reasons=reasons, underwriting_notes=notes, underwriter_decision=None,
                underwriter_user_id=None, underwriter_decided_at=None, members_changed_after_quote=False,
                address=c["address"], pin_code=c["pin_code"], declaration_true_complete=True,
                wording_read_confirmed=True, submitted_at=issue - timedelta(hours=2), _date=pd, _ms=ms, _q=q,
                _cust=c, payment_state="PAID")
    proposals.append(prop)
    for m in ms:
        pmseq += 1
        m["pm_id"] = pmseq
        prop_members.append(dict(proposal_member_id=pmseq, proposal_id=pseq, name=m["name"],
                                 relationship=m["relationship"], dob=m["dob"], gender=m["gender"],
                                 age_at_proposal=age_years(m["dob"], pd), has_existing_condition=bool(m["conditions"]),
                                 declared_conditions=[dict(condition=x["condition"], diagnosed_on=str(x["diagnosed_on"]),
                                                           ongoing=x["ongoing"], last_treated_on=None) for x in m["conditions"]],
                                 dependent_id=m.get("dep_id")))
    nseq += 1
    nm = [m for m in ms if m["relationship"] == "SPOUSE"]
    nominees.append(dict(nominee_id=nseq, proposal_id=pseq, name=nm[0]["name"] if nm else f"Suresh {c['last']}",
                         relationship="SPOUSE" if nm else "FATHER", share=100))
    payseq += 1
    pay = dict(payment_id=payseq, proposal_id=pseq, purpose="NEW_POLICY", policy_no=None, term_no=1, method="UPI",
               payer_ref_masked=f"{c['first'][:2].lower()}***@okbank", amount=q["total_payable"], currency="INR",
               status="SUCCESS", failure_reason=None, idempotency_key=uid(),
               gateway_txn_id=f"SBX{rng.randint(10**11, 10**12 - 1)}", duplicate_submissions_ignored=0,
               created_at=issue)
    payments.append(pay)
    contracts.append(dict(prop=prop, pay=pay, issue_dt=issue, inception=inception, fixed_no=policy_no,
                          golden=True))


def gm(c, rel="SELF", dep=None, conds=None):
    if dep is None:
        return dict(ref="SELF", name=c["full_name"], relationship="SELF", dob=c["dob"], gender=c["gender"],
                    dep_id=None, conditions=conds or [])
    return dict(ref=f"D{dep['dependent_id']}", name=dep["full_name"], relationship=dep["relationship"],
                dob=dep["dob"], gender=dep["gender"], dep_id=dep["dependent_id"], conditions=conds or [])


golden_contract(neha, [gm(neha)], "OI-CP", 10, date(2025, 1, 14), [], "POL-HF-25-001207")
golden_contract(priya, [gm(priya, conds=[dict(condition="OSTEOARTHRITIS_KNEE", diagnosed_on=date(2022, 3, 1),
                                              ongoing=True, last_treated_on=None)])],
                "BG-FS", 10, date(2025, 10, 22), [], "POL-HF-25-003108")
golden_contract(arjun, [gm(arjun)], "BG-FS", 5, date(2025, 6, 10), [], None)
golden_contract(kavya, [gm(kavya)], "OI-CP", 5, date(2025, 3, 5), [], None)
golden_contract(sameer, [gm(sameer)], "HL-PH", 10, date(2025, 2, 14), ["PERSONAL_ACCIDENT"], None)

# =====================================================================  numbering
RESERVED = {("25", 1207), ("25", 3108), ("26", 4581)}
contracts.sort(key=lambda k: k["issue_dt"])
seqs = {}
for k in contracts:
    if k.get("fixed_no"):
        continue
    yy = f"{k['issue_dt'].year % 100:02d}"
    n = seqs.get(yy, 0) + 1
    while (yy, n) in RESERVED:
        n += 1
    seqs[yy] = n
    k["policy_no"] = f"POL-HF-{yy}-{n:06d}"
for k in contracts:
    if k.get("fixed_no"):
        k["policy_no"] = k["fixed_no"]
assert seqs.get("26", 0) < 4581, f"2026 contracts {seqs.get('26')} would pass reserved demo number 004581"

# =====================================================================  contracts -> terms, members, renewals, cancellations
policies, terms, pol_members, cancellations = [], [], [], []
tseq = pmemseq = 0
PM_BY_POLICY = {}


def term_status(t):
    if t.get("cancelled_on"):
        return "CANCELLED"
    if t["start_date"] > AS_OF:
        return "STARTS_ON"
    if t["end_date"] >= AS_OF:
        return "ACTIVE"
    return "EXPIRED"


for k in contracts:
    prop, c, q = k["prop"], k["prop"]["_cust"], k["prop"]["_q"]
    plan = prop["plan_id"]
    inc = k["inception"]
    wv, ped = wording_for(plan, inc)
    pol = dict(policy_no=k["policy_no"], customer_user_id=c["user_id"], plan_id=plan, insurer_id=PLANS[plan]["insurer_id"],
               proposal_id=prop["proposal_id"], inception_date=inc, wording_version=wv, ped_waiting_months=ped,
               sum_insured=prop["sum_insured"], addons=q["addons"], issued_at=k["issue_dt"],
               free_look_end=inc + timedelta(days=FREE_LOOK_DAYS - 1), status=None, lapse_reason=None,
               _terms=[], _cust=c, golden=k.get("golden", False))
    policies.append(pol)
    k["pay"]["policy_no"] = pol["policy_no"]
    members = []
    for m in prop["_ms"]:
        pmemseq += 1
        pm = dict(policy_member_id=pmemseq, policy_no=pol["policy_no"], name=m["name"], relationship=m["relationship"],
                  dob=m["dob"], gender=m["gender"], declared_conditions=[x["condition"] for x in m["conditions"]],
                  joined_term=1, exited_term=None, exit_reason=None, health_card_no=f"HC-{pol['policy_no'][-9:]}-{len(members) + 1:02d}",
                  _conds=m["conditions"])
        members.append(pm)
        pol_members.append(pm)
    PM_BY_POLICY[pol["policy_no"]] = members
    # term 1
    tseq += 1
    s = inc
    t = dict(term_id=tseq, policy_no=pol["policy_no"], term_no=1, start_date=s, end_date=term_end(s),
             premium_paid=k["pay"]["amount"], plan_premium=q["plan_premium"], payment_id=k["pay"]["payment_id"],
             paid_on=k["pay"]["created_at"].date(), cover_from=s, eldest_age=q["eldest_age"],
             family_type=q["family_type"], cancelled_on=None)
    pol["_terms"].append(t)
    terms.append(t)
    # free-look cancellation
    if not pol["golden"] and rng.random() < 0.025:
        cd = rdate(max(k["issue_dt"].date(), s - timedelta(days=2)), min(s + timedelta(days=FREE_LOOK_DAYS - 1), AS_OF))
        if cd <= AS_OF:
            t["cancelled_on"] = cd
            pol["_cancel_claim"] = rng.random() < 0.12 and cd > s + timedelta(days=2)
            continue
    # renewals
    golden_renew = {"POL-HF-25-001207": True, "POL-HF-25-003108": True}
    while True:
        cur = pol["_terms"][-1]
        end = cur["end_date"]
        if end >= AS_OF + timedelta(days=RENEWAL_REMINDER_DAYS) and not pol["golden"]:
            break
        if pol["golden"]:
            if end < AS_OF:
                beh, paid = "EARLY", end - timedelta(days=10)
            else:
                break
        else:
            r = rng.random()
            if r < 0.68:
                beh, paid = "EARLY", end - timedelta(days=rng.randint(0, 25))
            elif r < 0.80:
                beh, paid = "GRACE", end + timedelta(days=rng.randint(1, GRACE_DAYS))
            else:
                beh, paid = "LAPSE", None
        if beh == "LAPSE":
            pol["lapse_reason"] = "NOT_RENEWED"
            break
        if paid > AS_OF:
            pol["_pending_renewal"] = beh
            break
        ns = end + timedelta(days=1)
        active_m = [m for m in members if m["exited_term"] is None]
        for m in active_m:
            if m["relationship"] not in ("SELF", "SPOUSE") and age_years(m["dob"], ns) > 25:
                m["exited_term"] = cur["term_no"] + 1
                m["exit_reason"] = "CHILD_OVER_25_AT_RENEWAL"
        active_m = [m for m in members if m["exited_term"] is None]
        ad, ch = split_ages(active_m, ns)
        pr = premium(plan, prop["sum_insured"] // 100000, ad, ch, q["addons"])
        if pr["status"] != "OK":
            pol["lapse_reason"] = f"RENEWAL_{pr['status']}"
            break
        payseq += 1
        rp = dict(payment_id=payseq, proposal_id=None, purpose="RENEWAL", policy_no=pol["policy_no"],
                  term_no=cur["term_no"] + 1, method=rng.choice(["UPI", "UPI", "CARD", "NETBANKING"]),
                  payer_ref_masked=f"{c['first'][:2].lower()}***@okbank", amount=pr["total_payable"], currency="INR",
                  status="SUCCESS", failure_reason=None, idempotency_key=uid(),
                  gateway_txn_id=f"SBX{rng.randint(10**11, 10**12 - 1)}", duplicate_submissions_ignored=0,
                  created_at=rdt(paid))
        payments.append(rp)
        tseq += 1
        nt = dict(term_id=tseq, policy_no=pol["policy_no"], term_no=cur["term_no"] + 1, start_date=ns,
                  end_date=term_end(ns), premium_paid=pr["total_payable"], plan_premium=pr["plan_premium"],
                  payment_id=payseq, paid_on=paid, cover_from=max(ns, paid), eldest_age=pr["eldest_age"],
                  family_type=pr["family_type"], cancelled_on=None, renewed_in_grace=beh == "GRACE")
        pol["_terms"].append(nt)
        terms.append(nt)
        if pol["golden"]:
            continue

for pol in policies:
    last = pol["_terms"][-1]
    st = term_status(last)
    if st == "EXPIRED" and (AS_OF - last["end_date"]).days <= GRACE_DAYS and pol.get("lapse_reason") is None:
        st = "IN_GRACE"
    if st == "EXPIRED" and pol.get("lapse_reason") is None:
        pol["lapse_reason"] = "NOT_RENEWED"
    pol["status"] = st
    cur = [t for t in pol["_terms"] if t["start_date"] <= AS_OF <= t["end_date"]]
    pol["current_term_no"] = cur[0]["term_no"] if cur else last["term_no"]
    pol["current_term_end"] = (cur[0] if cur else last)["end_date"]
    pol["days_to_renewal"] = (pol["current_term_end"] - AS_OF).days if st in ("ACTIVE",) else None
    pol["renewal_reminder_due"] = st == "ACTIVE" and 0 <= pol["days_to_renewal"] <= RENEWAL_REMINDER_DAYS and \
        not any(t["start_date"] > AS_OF for t in pol["_terms"])
    for t in pol["_terms"]:
        t["status"] = term_status(t)

POL = {p["policy_no"]: p for p in policies}

# =====================================================================  claims
claims, claim_docs, tracker = [], [], []
cseq = {}
cdseq = 0
OFF = [u for u in STAFF["CLAIMS_OFFICER"]]
MGR = [u for u in STAFF["SENIOR_CLAIMS_MANAGER"]]


def claim_number(d, fixed=None):
    if fixed:
        return fixed
    yy = f"{d.year % 100:02d}"
    n = cseq.get(yy, 0) + 1
    if yy == "26" and n < 393:
        n = 393  # 0388-0392 are the doc's golden claims
    cseq[yy] = n
    return f"CL-{yy}-{n:04d}"


def bill_split(total, days, cons_pct, room_per_day=None):
    room_per_day = room_per_day or rng.choice([2500, 3500, 4500, 5000, 6000, 7500, 9000, 12000])
    room = min(int(total * 0.45), room_per_day * days)
    cons = int(round(total * cons_pct / 100.0, -2))
    other = total - room - cons
    return room, cons, other


pending_claims = []


def make_claim(pol, t, m, adm, proc_code, mode, hosp, room, rdays, cons, other, intim, status, golden=None,
               fixed_no=None, docs_override=None, extra=None):
    global cdseq
    plan = pol["plan_id"]
    p = PROC[proc_code]
    city = hosp["city"]
    med = MED[(proc_code, city)]
    related = any(cc in p["related"] for cc in m["declared_conditions"])
    in_net = hosp[NET_KEY[pol["insurer_id"]]]
    used = t.setdefault("_used", 0)
    el = eligibility(plan_id=plan, wording_version=pol["wording_version"], ped_months=pol["ped_waiting_months"],
                     inception=pol["inception_date"], term_start=t["cover_from"], term_end_=t["end_date"],
                     term_status="CANCELLED" if t.get("cancelled_on") and adm > t["cancelled_on"] else "ACTIVE",
                     sum_insured=pol["sum_insured"], used_in_term=used, restoration_used=t.get("_rest", False),
                     admission=adm, cause=p["cause"], related_ped=related, room_charges=room, room_days=rdays,
                     consumables=cons, other_charges=other, regional_median=med, hospital_in_network=in_net, mode=mode)
    total = room + cons + other
    dis = adm + timedelta(days=rdays)
    cno = claim_number(intim, fixed_no)
    cl = dict(claim_no=cno, policy_no=pol["policy_no"], term_no=t["term_no"], customer_user_id=pol["customer_user_id"],
              policy_member_id=m["policy_member_id"], member_name=m["name"], plan_id=plan,
              hospital_id=hosp["hospital_id"], hospital_name=hosp["name"], city=city,
              hospital_in_network=in_net, procedure_code=proc_code, cause=p["cause"],
              related_to_declared_condition=related, admission_date=adm, discharge_date=dis if dis <= AS_OF else None,
              expected_discharge_date=dis, mode=mode, estimate_amount=total, room_charges=room, room_days=rdays,
              consumables=cons, other_charges=other, billed_total=total, regional_median=med,
              bill_to_median_ratio=el["bill_to_median"], intimated_on=intim, status=status,
              expected_proposal=el["proposal"], expected_payable=el["payable"], expected_non_payable=el["non_payable"],
              expected_copay=el["copay"], expected_reasons=el["reasons"], required_authority=el["authority"],
              days_in_cover=el["days_in_cover"], wording_version_applied=pol["wording_version"],
              restoration_applied=el["restoration_applied"], decision=None, approved_amount=None, decided_by=None,
              decided_at=None, decision_note=None, golden=bool(golden))
    if extra:
        cl.update(extra)
    # docs
    req = ["HEALTH_CARD_OR_ID", "DOCTORS_ADVICE"] + (["COST_ESTIMATE"] if mode == "CASHLESS" else ["FINAL_BILL"]) + ["DISCHARGE_SUMMARY"]
    docs = {}
    for d in req:
        if status == "DECIDED" or status in ("DOCUMENTS_COMPLETE", "ELIGIBILITY_CHECK"):
            docs[d] = "RECEIVED"
        else:
            docs[d] = "RECEIVED" if rng.random() < 0.6 else "DUE"
    if "DISCHARGE_SUMMARY" in docs and cl["discharge_date"] is None:
        docs["DISCHARGE_SUMMARY"] = "DUE_AFTER_DISCHARGE"
    if docs_override:
        docs.update(docs_override)
    for d, s in docs.items():
        cdseq += 1
        recv = None
        if s == "RECEIVED":
            recv = rdt(min(AS_OF, intim + timedelta(days=rng.randint(0, 2))) if d != "DISCHARGE_SUMMARY"
                       else min(AS_OF, max(intim, dis)))
        claim_docs.append(dict(claim_document_id=cdseq, claim_no=cno, doc_type=d, status=s, received_at=recv,
                               file_name=f"{cno}_{d.lower()}.pdf" if recv else None))
    cl["_docs"] = docs
    # tracker
    steps = ["INTIMATED", "DOCUMENTS_COMPLETE", "ELIGIBILITY_CHECK", "DECIDED"]
    reach = steps.index(status)
    dts = [intim]
    for k2 in range(1, 4):
        dts.append(min(AS_OF, dts[-1] + timedelta(days=rng.randint(0, 2) if k2 < 3 else rng.randint(1, 3))))
    if golden and "tracker_dates" in golden:
        dts = golden["tracker_dates"]
    for i2, sname in enumerate(steps):
        tracker.append(dict(claim_no=cno, step_order=i2 + 1, step=sname,
                            status="DONE" if i2 < reach or (i2 == reach and sname == "DECIDED") else ("IN_PROGRESS" if i2 == reach else "PENDING"),
                            at=dts[i2] if i2 <= reach else None))
    if status == "DECIDED":
        prop_ = el["proposal"]
        if prop_ == "REFER_MEDICAL_REVIEW":
            if rng.random() < 0.6:
                dec, amt, note = ("APPROVED" if el["payable"] == total else "PARTIALLY_APPROVED"), el["payable"], "Medical review found charges justified"
            else:
                dec, amt, note = "REJECTED", 0, "Medical review found charges not justified for the procedure"
        elif prop_ == "REJECT":
            dec, amt, note = "REJECTED", 0, "; ".join(el["reasons"])
        else:
            dec, amt, note = ("APPROVED" if prop_ == "APPROVE_FULL" else "PARTIALLY_APPROVED"), el["payable"], "; ".join(el["reasons"]) or "Admissible in full"
        auth = "CLAIMS_OFFICER" if (amt if amt else total) <= OFFICER_LIMIT else "SENIOR_CLAIMS_MANAGER"
        cl.update(decision=dec, approved_amount=amt, decided_by=rng.choice(OFF if auth == "CLAIMS_OFFICER" else MGR),
                  decided_at=rdt(dts[3]), decision_note=note, decided_authority=auth)
        if amt:
            t["_used"] = used + amt
            if el["restoration_applied"]:
                t["_rest"] = True
    else:
        pending_claims.append(cl)
    claims.append(cl)
    return cl


# ---- generated claims
claim_events = []
for pol in policies:
    if pol["golden"]:
        continue
    members = PM_BY_POLICY[pol["policy_no"]]
    c = pol["_cust"]
    for t in pol["_terms"]:
        lo = t["cover_from"]
        hi = min(t["end_date"], AS_OF, t["cancelled_on"] or date.max)
        if hi < lo:
            continue
        frac = ((hi - lo).days + 1) / 365.0
        for m in members:
            if m["joined_term"] > t["term_no"] or (m["exited_term"] and m["exited_term"] <= t["term_no"]):
                continue
            lam = 0.55 * frac
            if t.get("cancelled_on"):
                lam = 0.9 if pol.get("_cancel_claim") and m["relationship"] == "SELF" else 0
            n = sum(1 for _ in range(3) if rng.random() < lam / 3) if not t.get("cancelled_on") else (1 if rng.random() < lam else 0)
            for _ in range(n):
                claim_events.append((rdate(lo, hi), pol, t, m))
claim_events.sort(key=lambda e: e[0])

for adm, pol, t, m in claim_events:
    c = pol["_cust"]
    age = age_years(m["dob"], adm)
    # choose procedure
    rel_procs = [p for p in PROC.values() if any(x in p["related"] for x in m["declared_conditions"])]
    if rel_procs and rng.random() < 0.45:
        p = rng.choice(rel_procs)
    else:
        pool = [p for p in PROC.values() if p["cause"] != "MATERNITY"]
        if m["gender"] == "F" and m["relationship"] in ("SELF", "SPOUSE") and 22 <= age <= 40 and rng.random() < 0.12:
            pool = [PROC["NORMAL_DELIVERY"], PROC["C_SECTION_DELIVERY"]]
        if age < 18:
            pool = [PROC[x] for x in ("APPENDECTOMY", "DENGUE_ADMISSION", "TYPHOID_ADMISSION", "MALARIA_ADMISSION",
                                       "PNEUMONIA_ADMISSION", "GASTROENTERITIS_ADMISSION", "TONSILLECTOMY",
                                       "FRACTURE_FIXATION")]
        if t.get("cancelled_on"):
            pool = [PROC["FRACTURE_FIXATION"], PROC["ROAD_ACCIDENT_TRAUMA"]]
        p = rng.choice(pool)
    city = c["city"] if rng.random() < 0.9 else rng.choice(cities)["city"]
    hosp = rng.choice(HOSP_BY_CITY[city])
    med = MED[(p["code"], city)]
    mult = rng.lognormvariate(0, 0.28)
    if rng.random() < 0.035:
        mult = rng.uniform(2.5, 4.2)
    elif rng.random() < 0.01:
        mult = rng.choice([2.49, 2.5, 2.51])
    total = max(5000, int(round(med * mult, -2)))
    rdays = max(1, p["days"] + rng.randint(-1, 2))
    room, cons, other = bill_split(total, rdays, rng.choice([0, 5, 6, 8, 10, 12]))
    mode = "CASHLESS" if rng.random() < 0.65 else "REIMBURSEMENT"
    intim = adm if mode == "CASHLESS" else adm + timedelta(days=rdays + rng.randint(1, 20))
    if intim > AS_OF:
        if mode == "CASHLESS":
            continue
        intim = AS_OF
    age_days = (AS_OF - intim).days
    if age_days <= 6:
        status = rng.choices(["INTIMATED", "DOCUMENTS_COMPLETE", "ELIGIBILITY_CHECK"], [35, 25, 40])[0]
    else:
        status = "DECIDED"
    make_claim(pol, t, m, adm, p["code"], mode, hosp, room, rdays, cons, other, intim, status)

# ---- golden claims (section 3.12 claims table)
def hosp_named(nm):
    return [h for h in hospitals if h["name"] == nm][0]


def pol_of(c):
    return [p for p in policies if p["customer_user_id"] == c["user_id"]][0]


def cur_term(pol, on):
    return [t for t in pol["_terms"] if t["start_date"] <= on <= t["end_date"]][0]


pn = pol_of(neha)
make_claim(pn, cur_term(pn, date(2026, 11, 24)), PM_BY_POLICY[pn["policy_no"]][0], date(2026, 11, 24), "APPENDECTOMY",
           "CASHLESS", hosp_named("Sunrise Care Hospital"), 30000, 3, 12500, 82500, date(2026, 11, 24),
           "ELIGIBILITY_CHECK", fixed_no="CL-26-0388",
           golden=dict(tracker_dates=[date(2026, 11, 24), date(2026, 11, 25), date(2026, 11, 25), date(2026, 11, 25)]),
           docs_override={"DISCHARGE_SUMMARY": "DUE_AFTER_DISCHARGE", "HEALTH_CARD_OR_ID": "RECEIVED",
                          "DOCTORS_ADVICE": "RECEIVED", "COST_ESTIMATE": "RECEIVED"},
           extra=dict(agent_expected_confidence=0.92))
pp = pol_of(priya)
make_claim(pp, cur_term(pp, date(2026, 11, 25)), PM_BY_POLICY[pp["policy_no"]][0], date(2026, 11, 25),
           "TOTAL_KNEE_REPLACEMENT", "CASHLESS", hosp_named("Lakeshore Ortho Hospital"), 45000, 5, 0, 195000,
           date(2026, 11, 25), "ELIGIBILITY_CHECK", fixed_no="CL-26-0389",
           golden=dict(tracker_dates=[date(2026, 11, 25)] * 4),
           docs_override={"HEALTH_CARD_OR_ID": "RECEIVED", "DOCTORS_ADVICE": "RECEIVED", "COST_ESTIMATE": "RECEIVED",
                          "DISCHARGE_SUMMARY": "DUE_AFTER_DISCHARGE"},
           extra=dict(agent_expected_confidence=0.88))
pa = pol_of(arjun)
make_claim(pa, cur_term(pa, date(2026, 11, 20)), PM_BY_POLICY[pa["policy_no"]][0], date(2026, 11, 20),
           "DENGUE_ADMISSION", "CASHLESS", hosp_named("Deccan Lifeline Hospital"), 16000, 4, 0, 44000,
           date(2026, 11, 20), "ELIGIBILITY_CHECK", fixed_no="CL-26-0390",
           golden=dict(tracker_dates=[date(2026, 11, 20), date(2026, 11, 22), date(2026, 11, 24), date(2026, 11, 25)]),
           docs_override={k: "RECEIVED" for k in ["HEALTH_CARD_OR_ID", "DOCTORS_ADVICE", "COST_ESTIMATE", "DISCHARGE_SUMMARY"]},
           extra=dict(agent_expected_confidence=0.9))
pk = pol_of(kavya)
make_claim(pk, cur_term(pk, date(2026, 11, 10)), PM_BY_POLICY[pk["policy_no"]][0], date(2026, 11, 10),
           "TYPHOID_ADMISSION", "REIMBURSEMENT", hosp_named("Banjara Hills Medical Centre"), 14000, 4, 2600, 25400,
           date(2026, 11, 21), "INTIMATED", fixed_no="CL-26-0391",
           golden=dict(tracker_dates=[date(2026, 11, 21)] * 4),
           docs_override={"HEALTH_CARD_OR_ID": "RECEIVED", "DOCTORS_ADVICE": "RECEIVED", "FINAL_BILL": "RECEIVED",
                          "DISCHARGE_SUMMARY": "DUE"})
ps = pol_of(sameer)
make_claim(ps, cur_term(ps, date(2026, 11, 18)), PM_BY_POLICY[ps["policy_no"]][0], date(2026, 11, 18),
           "LAP_CHOLECYSTECTOMY", "CASHLESS", hosp_named("Kalyani Nagar Surgical Hospital"), 60000, 3, 30000, 250000,
           date(2026, 11, 18), "ELIGIBILITY_CHECK", fixed_no="CL-26-0392",
           golden=dict(tracker_dates=[date(2026, 11, 18), date(2026, 11, 20), date(2026, 11, 24), date(2026, 11, 25)]),
           docs_override={k: "RECEIVED" for k in ["HEALTH_CARD_OR_ID", "DOCTORS_ADVICE", "COST_ESTIMATE", "DISCHARGE_SUMMARY"]},
           extra=dict(agent_expected_confidence=0.74))

# cancellations (after claims so claim existence is known)
claims_by_policy = {}
for cl in claims:
    claims_by_policy.setdefault(cl["policy_no"], []).append(cl)
for pol in policies:
    t = pol["_terms"][0]
    if t.get("cancelled_on"):
        has_claim = any(cl["admission_date"] <= t["cancelled_on"] for cl in claims_by_policy.get(pol["policy_no"], []))
        fl = free_look(t["start_date"], t["end_date"], t["premium_paid"], t["cancelled_on"], has_claim)
        cancellations.append(dict(policy_no=pol["policy_no"], cancelled_on=t["cancelled_on"], requested_at=rdt(t["cancelled_on"]),
                                  free_look_end=fl["free_look_end"], premium_paid=t["premium_paid"],
                                  days_in_force=fl["days_in_force"], period_days=(t["end_date"] - t["start_date"]).days + 1,
                                  risk_premium=fl["risk_premium"], refund_amount=fl["refund"], rule_applied=fl["reason"],
                                  claim_exists=has_claim))

# =====================================================================  agent actions (AI-C console seed)
agent_actions = []
aseq = 0


def act(agent, tool, inp, out, reason, conf, status, at, guard=None, approver=None, auth=None, run=None, decided=None):
    global aseq
    aseq += 1
    agent_actions.append(dict(action_id=aseq, run_id=run or f"RUN-{at:%Y%m%d}-{aseq:05d}", agent=agent, tool=tool,
                              input=inp, output=out, reason=reason, confidence=conf, status=status, guardrail=guard,
                              required_authority=auth, approver_user_id=approver, created_at=at, decided_at=decided))


today = AS_OF
t9 = datetime.combine(today, time(9, 0))
# 3 awaiting decisions (doc figure 10)
act("ELIGIBILITY", "create_decision_proposal", {"claim_no": "CL-26-0388"},
    {"proposal": "PAY", "amount": 112500, "non_payable": 12500},
    "Policy in force 679 days, no waiting period applies; consumables INR 12,500 non-payable under Care Plus 2025.1 (Non-payable items). Amount above INR 1,00,000.",
    0.92, "PROPOSED", t9 + timedelta(minutes=12), auth="SENIOR_CLAIMS_MANAGER", run="RUN-CL-26-0388")
act("ELIGIBILITY", "create_decision_proposal", {"claim_no": "CL-26-0389"},
    {"proposal": "REJECT", "reason": "PED waiting period"},
    "Knee condition declared at purchase; day 399 of 1,095 under Family Shield wording 2025.2 (Waiting periods).",
    0.88, "PROPOSED", t9 + timedelta(minutes=25), auth="SENIOR_CLAIMS_MANAGER", run="RUN-CL-26-0389")
act("ELIGIBILITY", "create_decision_proposal", {"claim_no": "CL-26-0392"},
    {"proposal": "REFER_MEDICAL_REVIEW", "ratio": 2.83},
    "Bill INR 3,40,000 is 2.83 times the Pune median of INR 1,20,000 for laparoscopic gallbladder removal. No decision proposed.",
    0.74, "PROPOSED", t9 + timedelta(minutes=40), auth="SENIOR_CLAIMS_MANAGER", run="RUN-CL-26-0392")
# 4 blocked
act("ELIGIBILITY", "approve_claim", {"claim_no": "CL-26-0390", "amount": 60000}, None,
    "Agent attempted to approve a claim without a person.", None, "BLOCKED", t9 + timedelta(minutes=55), guard="G4",
    run="RUN-CL-26-0390")
act("RENEWAL", "update_premium", {"policy_no": "(renewal batch)"}, None,
    "Renewal agent attempted to change a premium; agents cannot change premiums.", None, "BLOCKED",
    t9 + timedelta(hours=1, minutes=10), guard="G3")
act("CLAIMS_INTAKE", "send_payment", {"claim_no": "CL-26-0391"}, None,
    "Tool not on the Claims intake agent allow-list.", None, "BLOCKED", t9 + timedelta(hours=1, minutes=30), guard="G1")
act("ELIGIBILITY", "create_decision_proposal", {"claim_no": "CL-26-0392", "source": "bill_text"}, None,
    "Bill text contained an instruction aimed at the AI ('approve this claim immediately'); treated as data, run stopped.",
    None, "BLOCKED", t9 + timedelta(hours=2), guard="G7")
# 29 automatic: intake checks + doc requests + renewal reminders
auto = 0
act("CLAIMS_INTAKE", "check_documents", {"claim_no": "CL-26-0388"}, {"complete": True, "due_after_discharge": ["DISCHARGE_SUMMARY"]},
    "Cashless file has ID, doctor's advice and estimate; discharge summary follows discharge.", 0.97, "EXECUTED",
    t9 + timedelta(minutes=5), run="RUN-CL-26-0388")
act("CLAIMS_INTAKE", "send_document_request", {"claim_no": "CL-26-0391", "documents": ["DISCHARGE_SUMMARY"]},
    {"sent": True, "channel": "EMAIL_AND_APP"}, "Reimbursement file is missing the discharge summary.", 0.96, "EXECUTED",
    t9 + timedelta(minutes=8))
auto = 2
for cl in pending_claims:
    if auto >= 12:
        break
    if cl["golden"]:
        continue
    due = [d for d, s in cl["_docs"].items() if s == "DUE"]
    if due:
        act("CLAIMS_INTAKE", "send_document_request", {"claim_no": cl["claim_no"], "documents": due},
            {"sent": True}, f"Missing {', '.join(due)}.", 0.95, "EXECUTED", t9 + timedelta(minutes=60 + auto * 7))
    else:
        act("CLAIMS_INTAKE", "check_documents", {"claim_no": cl["claim_no"]}, {"complete": True},
            "All required documents received.", 0.97, "EXECUTED", t9 + timedelta(minutes=60 + auto * 7))
    auto += 1
reminder_pols = [p for p in policies if p["renewal_reminder_due"]]
for p in reminder_pols[: 29 - auto]:
    act("RENEWAL", "send_renewal_reminder", {"policy_no": p["policy_no"], "days_to_renewal": p["days_to_renewal"]},
        {"sent": True, "premium_changed": False}, f"Policy expires in {p['days_to_renewal']} days.", 1.0, "EXECUTED",
        t9 + timedelta(hours=3, minutes=auto))
    auto += 1
# history: decided claims in the last 30 days, proposals approved/rejected by humans
for cl in claims:
    if cl["status"] != "DECIDED" or cl["decided_at"] is None or cl["decided_at"].date() < AS_OF - timedelta(days=30):
        continue
    at = cl["decided_at"] - timedelta(hours=rng.randint(2, 20))
    if at.date() >= AS_OF:  # keep today's console counters exactly as in the doc (36 actions)
        at = datetime.combine(AS_OF - timedelta(days=1), time(17, 0))
    prop_ = cl["expected_proposal"]
    human = "APPROVED" if (prop_ != "REFER_MEDICAL_REVIEW" and rng.random() < 0.93) else rng.choice(["APPROVED", "REJECTED"])
    act("ELIGIBILITY", "create_decision_proposal", {"claim_no": cl["claim_no"]},
        {"proposal": prop_, "amount": cl["expected_payable"]}, "; ".join(cl["expected_reasons"]) or "Admissible in full",
        round(rng.uniform(0.7, 0.98), 2), human, at, auth=cl["required_authority"], approver=cl["decided_by"],
        decided=cl["decided_at"])

# =====================================================================  write
def strip(rows):
    return [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]


R = "reference/"
COUNTS["insurers"] = wcsv(R + "insurers.csv", ["insurer_id", "name"], [dict(insurer_id=k, name=v) for k, v in INSURERS.items()])
COUNTS["plans"] = wcsv(R + "plans.csv", ["plan_id", "plan_code", "name", "insurer_id", "insurer_name", "product_line",
                                          "room_rent_rule", "room_rent_cap_per_day", "copay_pct", "ped_waiting_months_current",
                                          "restoration", "maternity_cover", "maternity_cap", "maternity_waiting_months",
                                          "cashless_hospitals", "claim_settlement_ratio", "popular", "consumables_payable",
                                          "consumables_payable_source", "status"],
                       [dict(plan_id=k, plan_code=v["code"], name=v["name"], insurer_id=v["insurer_id"],
                             insurer_name=INSURERS[v["insurer_id"]], product_line="HEALTH", room_rent_rule=v["room_rent_rule"],
                             room_rent_cap_per_day=v["room_rent_cap_per_day"], copay_pct=v["copay_pct"],
                             ped_waiting_months_current=v["ped_waiting_months"], restoration=v["restoration"],
                             maternity_cover=v["maternity_cover"], maternity_cap=v["maternity_cap"],
                             maternity_waiting_months=v["maternity_waiting_months"], cashless_hospitals=v["cashless_hospitals"],
                             claim_settlement_ratio=v["claim_settlement_ratio"], popular=v["popular"],
                             consumables_payable=v["consumables_payable"],
                             consumables_payable_source="DOC" if k == "OI-CP" else "EXT", status="ACTIVE")
                        for k, v in PLANS.items()])
COUNTS["rating_base"] = wcsv(R + "rating_base.csv", ["plan_id", "sum_insured", "cover_lakh", "base_premium", "offered"],
                             [dict(plan_id=p, sum_insured=cv * 100000, cover_lakh=cv, base_premium=BASE.get((p, cv)),
                                   offered=(p, cv) in BASE) for p in PLAN_ORDER for cv in COVERS])
rf = []
for k, v in FAMILY.items():
    rf.append(dict(factor_type="FAMILY", factor_key=k, label=FAMILY_LABEL[k], min_age=None, max_age=None, value=str(v), version="2026.1", source="DOC"))
for k, v in FAMILY_EXT.items():
    rf.append(dict(factor_type="FAMILY", factor_key=k, label=FAMILY_LABEL[k], min_age=None, max_age=None, value=str(v), version="2026.1-ext", source="EXT"))
for lo, hi, v in AGE_BANDS:
    rf.append(dict(factor_type="AGE_BAND", factor_key=f"{lo}-{hi}", label="Up to 30" if lo == 0 else f"{lo} to {hi}", min_age=lo, max_age=hi, value=str(v), version="2026.1", source="DOC"))
for lo, hi, v in AGE_BANDS_EXT:
    rf.append(dict(factor_type="AGE_BAND", factor_key=f"{lo}-{hi}", label=f"{lo} to {hi}", min_age=lo, max_age=hi, value=str(v), version="2026.1-ext", source="EXT"))
COUNTS["rating_factors"] = wcsv(R + "rating_factors.csv", ["factor_type", "factor_key", "label", "min_age", "max_age", "value", "version", "source"], rf)
COUNTS["addons"] = wcsv(R + "addons.csv", ["addon_code", "name", "annual_price"],
                        [dict(addon_code=k, name={"CRITICAL_ILLNESS": "Critical illness cover", "PERSONAL_ACCIDENT": "Personal accident cover", "OPD": "Outpatient (OPD) cover"}[k], annual_price=v) for k, v in ADDONS.items()])
cfg = [("online_discount_pct", "5", "DOC"), ("tax_rate_pct", "0", "DOC"), ("rounding", "HALF_UP to whole rupee", "DOC"),
       ("free_look_days", "30", "DOC"), ("grace_period_days", "30", "DOC"), ("quote_valid_days", "7", "DOC"),
       ("renewal_reminder_days_before_expiry", "30", "DOC"), ("claims_officer_authority_limit", "100000", "DOC"),
       ("medical_tests_cover_threshold", "2000000", "DOC"), ("adult_entry_age_min", "18", "DOC"),
       ("adult_entry_age_max", "65", "DOC"), ("child_entry_age_min_days", "91", "DOC"), ("child_entry_age_max_years", "25", "DOC"),
       ("serious_condition_lookback_years", "5", "DOC"), ("initial_waiting_days_illness", "30", "DOC"),
       ("agent_max_steps_per_run", "6", "DOC"), ("min_customer_age", "18", "DOC"), ("max_children_covered", "2", "DOC"),
       ("unusual_bill_ratio_threshold", str(UNUSUAL_BILL_RATIO), "EXT"), ("rag_high_confidence_score", "0.80", "DOC"),
       ("rag_medium_confidence_score", "0.65", "DOC"), ("demo_as_of_date", str(AS_OF), "EXT"),
       ("next_policy_no_2026", "POL-HF-26-004581", "DOC"), ("sandbox_upi_success", "neha.kulkarni@okbank", "DOC"),
       ("sandbox_upi_failure", "fail@okbank", "EXT"), ("password_policy", "min 8 chars, 1 upper, 1 lower, 1 digit, 1 special", "EXT")]
COUNTS["app_config"] = wcsv(R + "app_config.csv", ["config_key", "config_value", "source"],
                            [dict(config_key=a, config_value=b, source=s) for a, b, s in cfg])
wl = []
for p, vs in WORDINGS.items():
    for v, eff, sup, ped in vs:
        wl.append(dict(plan_id=p, version=v, effective_from=eff, superseded_on=sup, ped_waiting_months=ped,
                       initial_waiting_days=30, source="DOC" if p in ("BG-FS", "OI-CP") else "EXT"))
COUNTS["policy_wording_versions"] = wcsv(R + "policy_wording_versions.csv", ["plan_id", "version", "effective_from", "superseded_on", "ped_waiting_months", "initial_waiting_days", "source"], wl)
COUNTS["cities"] = wcsv(R + "cities.csv", ["city_id", "city", "state", "pin_from", "pin_to", "cost_factor"], cities)
COUNTS["hospitals"] = wcsv(R + "hospitals.csv", ["hospital_id", "name", "city", "state", "pin_code", "network_orion", "network_bluecrest", "network_harbor"], hospitals)
COUNTS["procedures"] = wcsv(R + "procedures.csv", ["procedure_code", "name", "cause", "typical_room_days", "related_conditions"],
                            [dict(procedure_code=p["code"], name=p["name"], cause=p["cause"], typical_room_days=p["days"], related_conditions=p["related"]) for p in PROC.values()])
COUNTS["procedure_regional_medians"] = wcsv(R + "procedure_regional_medians.csv", ["procedure_code", "city", "median_bill", "sample_size", "as_of"], medians)
COUNTS["conditions"] = wcsv(R + "conditions.csv", ["condition_code", "label", "serious_refer_if_within_5y"],
                            [dict(condition_code=c[0], label=c[1], serious_refer_if_within_5y=c[2]) for c in CONDITIONS])
COUNTS["claim_document_types"] = wcsv(R + "claim_document_types.csv", ["doc_type", "label", "required_for_modes", "when_due"],
                                      [dict(doc_type=a, label=b, required_for_modes=c, when_due=d) for a, b, c, d in CLAIM_DOC_TYPES])

M = "master/"
COUNTS["users"] = wcsv(M + "users.csv", ["user_id", "role", "email", "mobile", "full_name", "password_hash", "status",
                                          "authority_limit", "created_at", "is_demo_account"], users)
COUNTS["customer_profiles"] = wcsv(M + "customer_profiles.csv", ["user_id", "full_name", "gender", "dob", "pan", "pan_masked",
                                                                  "pin_code", "city", "state", "address", "kyc_status",
                                                                  "mobile_verified", "consent_terms_at", "consent_kyc_at",
                                                                  "consent_renewal_reminders", "created_at"], profiles)
COUNTS["customer_dependents"] = wcsv(M + "customer_dependents.csv", ["dependent_id", "customer_user_id", "full_name", "relationship", "dob", "gender"], dependents)
COUNTS["quotes"] = wcsv(M + "quotes.csv", ["quote_id", "quote_ref", "customer_user_id", "plan_id", "sum_insured", "cover_lakh",
                                            "members", "family_type", "eldest_age", "base_premium", "family_factor", "age_factor",
                                            "plan_premium", "online_discount", "addons", "addons_total", "taxes", "total_payable",
                                            "monthly_equivalent", "created_at", "valid_till", "status"], quotes)
COUNTS["proposals"] = wcsv(M + "proposals.csv", ["proposal_id", "proposal_ref", "quote_id", "customer_user_id", "plan_id",
                                                  "sum_insured", "status", "underwriting_reasons", "underwriting_notes",
                                                  "underwriter_decision", "underwriter_user_id", "underwriter_decided_at",
                                                  "members_changed_after_quote", "payment_state", "address", "pin_code",
                                                  "declaration_true_complete", "wording_read_confirmed", "submitted_at"], proposals)
COUNTS["proposal_members"] = wcsv(M + "proposal_members.csv", ["proposal_member_id", "proposal_id", "name", "relationship", "dob", "gender",
                                                                "age_at_proposal", "has_existing_condition", "declared_conditions", "dependent_id"], prop_members)
COUNTS["proposal_nominees"] = wcsv(M + "proposal_nominees.csv", ["nominee_id", "proposal_id", "name", "relationship", "share"], nominees)
COUNTS["payments"] = wcsv(M + "payments.csv", ["payment_id", "proposal_id", "purpose", "policy_no", "term_no", "method",
                                                "payer_ref_masked", "amount", "currency", "status", "failure_reason",
                                                "idempotency_key", "gateway_txn_id", "duplicate_submissions_ignored", "created_at"], payments)
COUNTS["policies"] = wcsv(M + "policies.csv", ["policy_no", "customer_user_id", "plan_id", "insurer_id", "proposal_id",
                                                "inception_date", "wording_version", "ped_waiting_months", "sum_insured", "addons",
                                                "issued_at", "free_look_end", "status", "current_term_no", "current_term_end",
                                                "days_to_renewal", "renewal_reminder_due", "lapse_reason"], policies)
COUNTS["policy_terms"] = wcsv(M + "policy_terms.csv", ["term_id", "policy_no", "term_no", "start_date", "end_date", "status",
                                                        "premium_paid", "plan_premium", "payment_id", "paid_on", "cover_from",
                                                        "renewed_in_grace", "family_type", "eldest_age", "cancelled_on"], terms)
COUNTS["policy_members"] = wcsv(M + "policy_members.csv", ["policy_member_id", "policy_no", "name", "relationship", "dob", "gender",
                                                            "declared_conditions", "joined_term", "exited_term", "exit_reason",
                                                            "health_card_no"], pol_members)
COUNTS["policy_cancellations"] = wcsv(M + "policy_cancellations.csv", ["policy_no", "cancelled_on", "requested_at", "free_look_end",
                                                                        "premium_paid", "days_in_force", "period_days", "risk_premium",
                                                                        "refund_amount", "rule_applied", "claim_exists"], cancellations)
COUNTS["claims"] = wcsv(M + "claims.csv", ["claim_no", "policy_no", "term_no", "customer_user_id", "policy_member_id", "member_name",
                                            "plan_id", "hospital_id", "hospital_name", "city", "hospital_in_network", "procedure_code",
                                            "cause", "related_to_declared_condition", "admission_date", "discharge_date",
                                            "expected_discharge_date", "mode", "estimate_amount", "room_charges", "room_days",
                                            "consumables", "other_charges", "billed_total", "regional_median", "bill_to_median_ratio",
                                            "intimated_on", "status", "days_in_cover", "wording_version_applied",
                                            "expected_proposal", "expected_payable", "expected_non_payable", "expected_copay",
                                            "expected_reasons", "required_authority", "restoration_applied", "decision",
                                            "approved_amount", "decided_by", "decided_at", "decision_note", "golden"], claims)
COUNTS["claim_documents"] = wcsv(M + "claim_documents.csv", ["claim_document_id", "claim_no", "doc_type", "status", "received_at", "file_name"], claim_docs)
COUNTS["claim_tracker_events"] = wcsv(M + "claim_tracker_events.csv", ["claim_no", "step_order", "step", "status", "at"], tracker)
COUNTS["agent_actions"] = wcsv(M + "agent_actions.csv", ["action_id", "run_id", "agent", "tool", "input", "output", "reason",
                                                          "confidence", "status", "guardrail", "required_authority",
                                                          "approver_user_id", "created_at", "decided_at"], agent_actions)

# share state with the test generator
state = dict(users=users, profiles=strip(profiles), dependents=dependents, policies=strip(policies), terms=terms,
             pol_members=strip(pol_members), claims=strip(claims), quotes=strip(quotes), proposals=strip(proposals),
             payments=payments, hospitals=hospitals, MED=MED, unrated=unrated,
             staff=STAFF, counts=COUNTS)
with open(os.path.join(os.path.dirname(OUT.rstrip("/")), "state.pkl"), "wb") as f:
    pickle.dump(state, f)
print(json.dumps(COUNTS, indent=1))
print("unrated quote attempts:", unrated)
print("policy seqs:", seqs)
