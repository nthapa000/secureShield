"""SecureShield rules engine used to compute every expected value in the dataset.

All money uses Decimal with ROUND_HALF_UP, mirroring BigDecimal in Java.
Every table here comes from section 3.12 of the use case doc, except values
marked EXT (dataset extensions, clearly labelled in the README).
"""
from decimal import Decimal, ROUND_HALF_UP
from datetime import date, timedelta

AS_OF = date(2026, 11, 25)  # demo "today" implied by the doc (renewal due in 49 days, etc.)


def rhu(x):
    """Round half up to whole rupee."""
    return int(Decimal(str(x)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


# ---------------------------------------------------------------- catalogue
INSURERS = {
    "INS-ORION": "Orion Insurance",
    "INS-BLUECREST": "Bluecrest General",
    "INS-HARBOR": "Harbor Life",
}

PLANS = {
    "OI-CB": dict(code="CB", name="Care Basic", insurer_id="INS-ORION",
                  room_rent_rule="Up to INR 5,000 a day", room_rank=2, room_rent_cap_per_day=5000,
                  copay_pct=10, ped_waiting_months=36, restoration="None",
                  maternity_cover="Not covered", maternity_cap=0, maternity_waiting_months=None,
                  cashless_hospitals=6200, claim_settlement_ratio=94, popular=False,
                  consumables_payable=False),
    "OI-CP": dict(code="CP", name="Care Plus", insurer_id="INS-ORION",
                  room_rent_rule="Single private room", room_rank=1, room_rent_cap_per_day=None,
                  copay_pct=0, ped_waiting_months=36, restoration="Once a year",
                  maternity_cover="Not covered", maternity_cap=0, maternity_waiting_months=None,
                  cashless_hospitals=6200, claim_settlement_ratio=94, popular=False,
                  consumables_payable=False),
    "BG-FS": dict(code="FS", name="Family Shield", insurer_id="INS-BLUECREST",
                  room_rent_rule="Any room", room_rank=0, room_rent_cap_per_day=None,
                  copay_pct=0, ped_waiting_months=24, restoration="Once a year",
                  maternity_cover="Not covered", maternity_cap=0, maternity_waiting_months=None,
                  cashless_hospitals=9800, claim_settlement_ratio=96, popular=True,
                  consumables_payable=False),
    "HL-PH": dict(code="PH", name="Premier Health", insurer_id="INS-HARBOR",
                  room_rent_rule="Any room", room_rank=0, room_rent_cap_per_day=None,
                  copay_pct=0, ped_waiting_months=12, restoration="Unlimited",
                  maternity_cover="After 2 years, up to INR 50,000", maternity_cap=50000,
                  maternity_waiting_months=24,
                  cashless_hospitals=11500, claim_settlement_ratio=97, popular=False,
                  consumables_payable=True),
}
PLAN_ORDER = ["OI-CB", "OI-CP", "BG-FS", "HL-PH"]
RESTORATION_RANK = {"Unlimited": 0, "Once a year": 1, "None": 2}

BASE = {
    ("OI-CB", 5): 5600, ("OI-CB", 10): 8200, ("OI-CB", 20): 11400,
    ("OI-CP", 5): 7400, ("OI-CP", 10): 10600, ("OI-CP", 20): 14800,
    ("BG-FS", 5): 8300, ("BG-FS", 10): 11800, ("BG-FS", 20): 16500,
    ("HL-PH", 10): 15400, ("HL-PH", 20): 21600,  # Premier Health not offered at 5 lakh
}
COVERS = [5, 10, 20]

FAMILY = {"1A": Decimal("1.00"), "2A": Decimal("1.55"), "2A1C": Decimal("1.65"), "2A2C": Decimal("1.75")}
FAMILY_EXT = {"1A1C": Decimal("1.35"), "1A2C": Decimal("1.50")}  # EXT
FAMILY_LABEL = {"1A": "1 adult", "2A": "2 adults", "2A1C": "2 adults and 1 child",
                "2A2C": "2 adults and 2 children", "1A1C": "1 adult and 1 child (EXT)",
                "1A2C": "1 adult and 2 children (EXT)"}
AGE_BANDS = [(0, 30, Decimal("1.00")), (31, 35, Decimal("1.10")), (36, 40, Decimal("1.25")),
             (41, 45, Decimal("1.45")), (46, 50, Decimal("1.75"))]
AGE_BANDS_EXT = [(51, 55, Decimal("2.10")), (56, 60, Decimal("2.50")), (61, 65, Decimal("3.00"))]  # EXT

ADDONS = {"CRITICAL_ILLNESS": 2300, "PERSONAL_ACCIDENT": 650, "OPD": 1400}
ONLINE_DISCOUNT = Decimal("0.05")
TAX_RATE = Decimal("0.00")
FREE_LOOK_DAYS = 30
GRACE_DAYS = 30
QUOTE_VALID_DAYS = 7
RENEWAL_REMINDER_DAYS = 30
OFFICER_LIMIT = 100000
UNUSUAL_BILL_RATIO = Decimal("2.5")  # bill / regional median at or above this -> medical review (configurable)
INITIAL_WAITING_DAYS = 30
SERIOUS = {"CANCER", "HEART_DISEASE", "KIDNEY_DISEASE", "HIV"}


def age_years(dob, on):
    y = on.year - dob.year - ((on.month, on.day) < (dob.month, dob.day))
    return y


def add_years(d, n):
    try:
        return d.replace(year=d.year + n)
    except ValueError:  # 29 Feb
        return d.replace(year=d.year + n, day=28)


def term_end(start):
    return add_years(start, 1) - timedelta(days=1)


def family_type(n_adults, n_children):
    key = {(1, 0): "1A", (2, 0): "2A", (2, 1): "2A1C", (2, 2): "2A2C",
           (1, 1): "1A1C", (1, 2): "1A2C"}.get((n_adults, n_children))
    return key


def age_factor(age, extended=False):
    for lo, hi, f in AGE_BANDS + (AGE_BANDS_EXT if extended else []):
        if lo <= age <= hi:
            return f, f"{lo}-{hi}" if lo else "up to 30"
    return None, None


def premium(plan_id, cover_lakh, adult_ages, child_ages, addons=(), extended=False):
    """Return a dict. status OK or an error code. ages are completed years."""
    out = dict(plan_id=plan_id, cover_lakh=cover_lakh, status="OK", error=None)
    n_a, n_c = len(adult_ages), len(child_ages)
    if n_a == 0:
        return {**out, "status": "INVALID_MEMBERS", "error": "At least one adult is required"}
    if n_a > 2:
        return {**out, "status": "INVALID_MEMBERS", "error": "At most two adults (self and spouse)"}
    if n_c > 2:
        return {**out, "status": "INVALID_MEMBERS", "error": "At most two children can be covered"}
    if cover_lakh not in COVERS:
        return {**out, "status": "COVER_NOT_RATED",
                "error": "Only 5, 10 or 20 lakh are rated; above 20 lakh goes to underwriting"}
    base = BASE.get((plan_id, cover_lakh))
    if base is None:
        return {**out, "status": "PLAN_COVER_NOT_OFFERED",
                "error": f"{PLANS[plan_id]['name']} is not offered at INR {cover_lakh} lakh"}
    ft = family_type(n_a, n_c)
    ff = FAMILY.get(ft) if not extended else {**FAMILY, **FAMILY_EXT}.get(ft)
    if ff is None:
        return {**out, "status": "FAMILY_TYPE_NOT_RATED", "family_type": ft,
                "error": f"Family type {FAMILY_LABEL.get(ft, ft)} has no factor in the doc rating table"}
    eldest = max(list(adult_ages) + list(child_ages))
    af, band = age_factor(eldest, extended)
    if af is None:
        return {**out, "status": "AGE_BAND_NOT_RATED", "family_type": ft, "eldest_age": eldest,
                "error": f"Eldest age {eldest} has no age band in the doc rating table (bands stop at 50)"}
    raw = Decimal(base) * ff * af
    plan_prem = rhu(raw)
    disc = rhu(Decimal(plan_prem) * ONLINE_DISCOUNT)
    add_total = sum(ADDONS[a] for a in addons)
    pre_tax = plan_prem - disc + add_total
    taxes = rhu(Decimal(pre_tax) * TAX_RATE)
    total = pre_tax + taxes
    return {**out, "family_type": ft, "eldest_age": eldest, "age_band": band,
            "base_premium": base, "family_factor": str(ff), "age_factor": str(af),
            "unrounded_plan_premium": str(raw.quantize(Decimal("0.01"))),
            "plan_premium": plan_prem, "online_discount": disc, "addons_total": add_total,
            "taxes": taxes, "total_payable": total, "monthly_equivalent": rhu(Decimal(total) / 12)}


# ---------------------------------------------------------------- underwriting
def underwrite(members, cover_lakh, on):
    """members: list of dicts {relationship, dob, conditions:[{condition, diagnosed_on, ongoing, last_treated_on}]}
    Returns (status, reasons[list of codes], notes[list of str])."""
    declines, refers, notes = [], [], []
    for m in members:
        rel = m["relationship"]
        a = age_years(m["dob"], on)
        if rel in ("SELF", "SPOUSE"):
            if a < 18 or a > 65:
                declines.append(f"ENTRY_AGE_ADULT:{m.get('name', rel)} is {a}; adult entry age is 18 to 65")
        else:
            days = (on - m["dob"]).days
            if days < 91 or a > 25:
                what = (f"{days} day" if days == 1 else f"{days} days") if a < 1 else f"{a} years"
                declines.append(f"ENTRY_AGE_CHILD:{m.get('name', rel)} is {what}; child entry age is 91 days to 25 years")
        for c in m.get("conditions", []):
            if c["condition"] in SERIOUS:
                recent = c.get("ongoing") or (c.get("last_treated_on") and c["last_treated_on"] >= add_years(on, -5))
                if recent:
                    refers.append(f"SERIOUS_CONDITION_5Y:{m.get('name', rel)} declared {c['condition']} within the last 5 years")
                else:
                    notes.append(f"{m.get('name', rel)}: {c['condition']} last treated more than 5 years ago; accepted with standard PED waiting")
            else:
                notes.append(f"{m.get('name', rel)}: {c['condition']} accepted with the plan's standard waiting period and no loading")
    if cover_lakh > 20:
        refers.append(f"MEDICAL_TESTS_REQUIRED:cover INR {cover_lakh} lakh is above INR 20 lakh")
    if declines:
        return "DECLINED", declines + refers, notes
    if refers:
        return "REFERRED", refers, notes
    return "ACCEPTED", [], notes


# ---------------------------------------------------------------- wording versions
WORDINGS = {
    # plan_id: list of (version, effective_from, superseded_on or None, ped_months)
    "BG-FS": [("2025.2", date(2025, 1, 1), date(2026, 3, 31), 36), ("2026.1", date(2026, 4, 1), None, 24)],
    "OI-CP": [("2025.1", date(2025, 1, 1), None, 36)],
    "OI-CB": [("2025.1", date(2025, 1, 1), None, 36)],   # EXT document
    "HL-PH": [("2025.1", date(2025, 1, 1), None, 12)],   # EXT document
}


def wording_for(plan_id, start):
    for v, eff, sup, ped in WORDINGS[plan_id]:
        if eff <= start and (sup is None or start <= sup):
            return v, ped
    return None, None


def months_to_days(m):
    return m // 12 * 365 + (m % 12) * 30


# ---------------------------------------------------------------- free-look
def free_look(start, end, premium_paid, cancel_on, has_claim):
    fl_end = start + timedelta(days=FREE_LOOK_DAYS - 1)
    period = (end - start).days + 1
    if cancel_on > fl_end:
        return dict(allowed=False, reason="OUTSIDE_FREE_LOOK", free_look_end=fl_end, refund=0,
                    days_in_force=None, risk_premium=None)
    if has_claim:
        return dict(allowed=True, reason="CLAIM_MADE_NO_REFUND", free_look_end=fl_end, refund=0,
                    days_in_force=max(0, (cancel_on - start).days), risk_premium=premium_paid)
    days = max(0, (cancel_on - start).days)
    risk = rhu(Decimal(premium_paid) * days / period)
    return dict(allowed=True, reason="REFUND_PROPORTIONATE" if days else "REFUND_FULL_NOT_STARTED_OR_DAY0",
                free_look_end=fl_end, refund=premium_paid - risk, days_in_force=days, risk_premium=risk)


# ---------------------------------------------------------------- claim eligibility
def eligibility(*, plan_id, wording_version, ped_months, inception, term_start, term_end_, term_status,
                sum_insured, used_in_term, restoration_used, admission, cause, related_ped,
                room_charges, room_days, consumables, other_charges, regional_median,
                hospital_in_network, mode):
    """Returns dict with proposal, payable, reasons list, authority."""
    p = PLANS[plan_id]
    total = room_charges + consumables + other_charges
    reasons = []
    res = dict(billed_total=total, non_payable=0, copay=0, payable=0, proposal=None,
               reasons=reasons, authority=None, days_in_cover=(admission - inception).days,
               bill_to_median=str((Decimal(total) / Decimal(regional_median)).quantize(Decimal("0.01"))),
               restoration_applied=False, mode_after_check=mode)

    def authority(amount):
        return "CLAIMS_OFFICER" if amount <= OFFICER_LIMIT else "SENIOR_CLAIMS_MANAGER"

    if term_status == "CANCELLED":
        reasons.append("POLICY_CANCELLED")
    elif admission < term_start:
        reasons.append("POLICY_NOT_IN_FORCE: admission before the policy start date")
    elif admission > term_end_:
        if (admission - term_end_).days <= GRACE_DAYS:
            reasons.append("GRACE_PERIOD_NO_COVER: admission falls in the 30-day grace period after expiry")
        else:
            reasons.append("POLICY_NOT_IN_FORCE: policy expired before admission")
    if reasons:
        res.update(proposal="REJECT", authority=authority(total))
        return res

    d = res["days_in_cover"]
    if cause == "ILLNESS" and d < INITIAL_WAITING_DAYS:
        reasons.append(f"INITIAL_WAITING_PERIOD: day {d} of {INITIAL_WAITING_DAYS} (illness; accidents are exempt)")
    if related_ped:
        wd = months_to_days(ped_months)
        if d < wd:
            reasons.append(f"PED_WAITING_PERIOD: day {d} of {wd} under wording {wording_version}")
    if cause == "MATERNITY":
        if p["maternity_cap"] == 0:
            reasons.append("MATERNITY_NOT_COVERED")
        elif d < months_to_days(p["maternity_waiting_months"]):
            reasons.append(f"MATERNITY_WAITING_PERIOD: day {d} of {months_to_days(p['maternity_waiting_months'])}")
    if reasons:
        res.update(proposal="REJECT", authority=authority(total))
        return res

    if mode == "CASHLESS" and not hospital_in_network:
        res["mode_after_check"] = "REIMBURSEMENT"
        reasons.append("NON_NETWORK_HOSPITAL: cashless not available, process as reimbursement")

    non_pay = 0
    if not p["consumables_payable"] and consumables:
        non_pay += consumables
        reasons.append(f"NON_PAYABLE_CONSUMABLES: INR {consumables} deducted")
    cap = p["room_rent_cap_per_day"]
    if cap and room_days and room_charges > cap * room_days:
        excess = room_charges - cap * room_days
        non_pay += excess
        reasons.append(f"ROOM_RENT_CAP: INR {excess} above INR {cap}/day deducted")
    admissible = total - non_pay
    if cause == "MATERNITY" and admissible > p["maternity_cap"]:
        reasons.append(f"MATERNITY_SUBLIMIT: capped at INR {p['maternity_cap']}")
        non_pay += admissible - p["maternity_cap"]
        admissible = p["maternity_cap"]
    copay = rhu(Decimal(admissible) * p["copay_pct"] / 100)
    if copay:
        reasons.append(f"COPAY_{p['copay_pct']}PCT: INR {copay}")
    after = admissible - copay
    available = sum_insured - used_in_term
    if after > available:
        can_restore = (p["restoration"] == "Unlimited" or (p["restoration"] == "Once a year" and not restoration_used))
        if can_restore and used_in_term > 0:
            available = sum_insured
            res["restoration_applied"] = True
            reasons.append("RESTORATION_APPLIED: sum insured restored for this claim")
        if after > available:
            reasons.append(f"SUM_INSURED_CAP: payable limited to available INR {max(available, 0)}")
            after = max(available, 0)
    res.update(non_payable=non_pay, copay=copay, payable=after)
    if after <= 0:
        reasons.append("SUM_INSURED_EXHAUSTED")
        res.update(proposal="REJECT", authority=authority(total), payable=0)
        return res
    ratio = Decimal(total) / Decimal(regional_median)
    if ratio >= UNUSUAL_BILL_RATIO:
        reasons.append(f"UNUSUAL_BILL: {ratio.quantize(Decimal('0.01'))}x the regional median of INR {regional_median}")
        res.update(proposal="REFER_MEDICAL_REVIEW", authority=authority(after))
        return res
    res.update(proposal="APPROVE_FULL" if after == total else "APPROVE_PARTIAL", authority=authority(after))
    return res


def inr(n):
    """Indian digit grouping, e.g. 125000 -> 1,25,000."""
    s = str(abs(int(n)))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return ("-" if n < 0 else "") + s
