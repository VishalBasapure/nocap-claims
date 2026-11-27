"""Where to complain next, and by when. Indian grievance routes, computed from real dates.
Includes verified GRO email lookup, Google Calendar reminder deep links, and CIOINS Ombudsman offices."""
from __future__ import annotations

import calendar
from datetime import date, timedelta
from typing import Optional
from urllib.parse import quote_plus

from .config import OMBUDSMAN_CAP_INR
from .schemas import CaseFacts, CoverType, EscalationStep

# Publicly listed Grievance Redressal Officer (GRO) emails of major Indian health insurers.
GRO_DIRECTORY: dict[str, str] = {
    "icici lombard": "customersupport@icicilombard.com",
    "hdfc ergo": "grievance@hdfcergo.com",
    "star health": "gro@starhealth.in",
    "niva bupa": "customercare@nivabupa.com",
    "care health": "customerfirst@careinsurance.com",
    "bajaj allianz": "ggro@bajajallianz.co.in",
    "tata aig": "customersupport@tataaig.com",
    "new india": "customercare@newindia.co.in",
    "united india": "customercare@uiic.co.in",
    "oriental insurance": "csd@orientalinsurance.co.in",
    "national insurance": "customer.relations@nic.co.in",
    "royal sundaram": "care@royalsundaram.in",
    "sbi general": "gro@sbigeneral.in",
    "go digit": "grievance@godigit.com",
    "godigit": "grievance@godigit.com",
    "acko": "gro@acko.com",
    "aditya birla": "care.healthinsurance@adityabirlacapital.com",
    "manipalcigna": "headcustomercare@manipalcigna.com",
    "reliance general": "rgicl.grievance@relianceada.com",
    "cholamandalam": "gro@cholams.murugappa.com",
}

# India's 18 Office of the Insurance Ombudsman centres (cioins.co.in) with Google Maps links.
OMBUDSMAN_OFFICES: list[dict[str, str]] = [
    {"city": "Bengaluru", "jurisdiction": "Karnataka", "address": "Jeevan Soudha Building, PID No. 57-27-N-19, Ground Floor, 19/19, 24th Main Road, JP Nagar 1st Phase, Bengaluru 560078"},
    {"city": "Mumbai", "jurisdiction": "Goa, Mumbai Metropolitan Region (excl. Navi Mumbai & Thane)", "address": "3rd Floor, Jeevan Seva Annexe, S.V. Road, Santacruz (W), Mumbai 400054"},
    {"city": "Delhi", "jurisdiction": "Delhi & NCR districts (Faridabad, Gurugram, Sonipat, Bahadurgarh)", "address": "2/2 A, Universal Insurance Building, Asaf Ali Road, New Delhi 110002"},
    {"city": "Chennai", "jurisdiction": "Tamil Nadu, Puducherry, Karaikal", "address": "Fatima Akhtar Court, 4th Floor, 453, Anna Salai, Teynampet, Chennai 600018"},
    {"city": "Hyderabad", "jurisdiction": "Andhra Pradesh, Telangana, Yanam", "address": "6-2-46, 1st Floor, Moin Court, Lane Opp. Saleem Function Palace, A.C. Guards, Lakdi-Ka-Pool, Hyderabad 500004"},
    {"city": "Kolkata", "jurisdiction": "West Bengal, Sikkim, Andaman & Nicobar", "address": "Hindustan Bldg. Annexe, 4th Floor, 4, C.R. Avenue, Kolkata 700072"},
    {"city": "Pune", "jurisdiction": "Maharashtra (excl. Mumbai Metro), Navi Mumbai & Thane", "address": "Jeevan Darshan Bldg., 3rd Floor, C.T.S. No.s. 195 to 198, N.C. Kelkar Road, Narayan Peth, Pune 411030"},
    {"city": "Ahmedabad", "jurisdiction": "Gujarat, Dadra & Nagar Haveli, Daman & Diu", "address": "Jeevan Prakash Building, 6th Floor, Tilak Marg, Relief Road, Ahmedabad 380001"},
    {"city": "Kochi", "jurisdiction": "Kerala, Lakshadweep, Mahe", "address": "10th Floor, Jeevan Prakash, LIC Building, Opp. Maharaja's Ground, M.G. Road, Ernakulam, Kochi 682011"},
    {"city": "Jaipur", "jurisdiction": "Rajasthan", "address": "Jeevan Nidhi - II Bldg., Gr. Floor, Bhawani Singh Marg, Jaipur 302005"},
    {"city": "Lucknow", "jurisdiction": "Uttar Pradesh (selected districts)", "address": "6th Floor, Jeevan Bhawan, Phase-II, Nawal Kishore Road, Hazratganj, Lucknow 226001"},
    {"city": "Noida", "jurisdiction": "Uttarakhand & Western UP districts", "address": "Bhagwan Sahai Palace, 4th Floor, Main Road, Naya Bans, Sector 15, Noida 201301"},
    {"city": "Chandigarh", "jurisdiction": "Punjab, Haryana, Himachal Pradesh, J&K, Ladakh, Chandigarh", "address": "S.C.O. No. 101, 102 & 103, 2nd Floor, Batra Building, Sector 17-D, Chandigarh 160017"},
    {"city": "Bhopal", "jurisdiction": "Madhya Pradesh, Chhattisgarh", "address": "1st Floor, Jeevan Shikha, 60-B, Hoshangabad Road, Opp. Gayatri Mandir, Bhopal 462011"},
    {"city": "Bhubaneswar", "jurisdiction": "Odisha", "address": "62, Forest Park, Bhubaneswar 751009"},
    {"city": "Guwahati", "jurisdiction": "Assam, Meghalaya, Manipur, Mizoram, Arunachal Pradesh, Nagaland, Tripura", "address": "Jeevan Nivesh, 5th Floor, Nr. Panbazar Over Bridge, S.S. Road, Guwahati 781001"},
    {"city": "Patna", "jurisdiction": "Bihar, Jharkhand", "address": "2nd Floor, Lalit Bhawan, Bailey Road, Patna 800001"},
    {"city": "Thane", "jurisdiction": "Navi Mumbai, Thane, Raigad, Palghar & Mumbai wards M/East, M/West, N, S, T", "address": "2nd Floor, Jeevan Chintamani Building, Vasantrao Naik Mahamarg, Thane (West), Thane 400604"},
]


def ombudsman_offices_with_maps() -> list[dict[str, str]]:
    out = []
    for o in OMBUDSMAN_OFFICES:
        q = quote_plus(f"Office of the Insurance Ombudsman {o['city']} {o['address']}")
        out.append({**o, "maps_url": f"https://www.google.com/maps/search/?api=1&query={q}"})
    return out


def find_gro_email(insurer: str) -> str:
    low = (insurer or "").lower()
    for key, email in GRO_DIRECTORY.items():
        if key in low:
            return email
    return ""


def google_calendar_url(title: str, event_date: date, details: str, location: str = "cioins.co.in") -> str:
    """Create a one-click Google Calendar reminder link (no OAuth required)."""
    start = event_date.strftime("%Y%m%d")
    end = (event_date + timedelta(days=1)).strftime("%Y%m%d")
    return (
        "https://calendar.google.com/calendar/render?action=TEMPLATE"
        f"&text={quote_plus(title)}"
        f"&dates={start}/{end}"
        f"&details={quote_plus(details)}"
        f"&location={quote_plus(location)}"
    )


def add_months(d: date, months: int) -> date:
    m = d.month - 1 + months
    y = d.year + m // 12
    m = m % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def _status(today: date, opens: Optional[date], deadline: Optional[date]) -> str:
    if opens and today < opens:
        return "waiting"
    if deadline and today > deadline:
        return "expired"
    return "do_now"


def build_escalation(facts: CaseFacts, today: Optional[date] = None) -> list[EscalationStep]:
    today = today or date.today()
    if facts.cover_type == CoverType.PMJAY:
        return [
            EscalationStep(order=1, title="Ask for the reason in writing", where="Ayushman Mitra desk at the hospital; PM-JAY helpline 14555",
                           status="do_now", note="Get the rejection reason and the package code in writing."),
            EscalationStep(order=2, title="Register a grievance on CGRMS", where="cgrms.pmjay.gov.in",
                           status="do_now", note="PM-JAY complaints go to CGRMS, not the Insurance Ombudsman."),
            EscalationStep(order=3, title="District, then State, then National Grievance Committee", where="Through CGRMS",
                           status="upcoming", note="Escalates automatically if the district level doesn't resolve it."),
        ]

    steps: list[EscalationStep] = []
    filed = facts.grievance_filed_date
    gro_email = find_gro_email(facts.insurer)
    where_gro = (f"Insurer GRO ({gro_email}) + IRDAI Bima Bharosa (bimabharosa.irdai.gov.in)"
                 if gro_email else "Insurer's grievance email/portal + a ticket on IRDAI Bima Bharosa (bimabharosa.irdai.gov.in)")
    steps.append(EscalationStep(
        order=1, title="Written complaint to the insurer's Grievance Redressal Officer",
        where=where_gro,
        status="done" if filed else "do_now",
        note=("Filed on %s." % filed) if filed else "Send the appeal letter below. Keep the acknowledgement; the 30-day clock starts now.",
    ))

    above_cap = facts.claim_amount > OMBUDSMAN_CAP_INR
    if above_cap:
        steps.append(EscalationStep(order=2, title="Insurance Ombudsman", where="cioins.co.in", status="not_applicable",
                                    note="Claims above Rs 50 lakh can't go to the Ombudsman. Use the Consumer Commission (step 3)."))
    elif not filed:
        steps.append(EscalationStep(order=2, title="Insurance Ombudsman (free, no lawyer needed)", where="cioins.co.in", status="upcoming",
                                    note="Opens one month after your complaint to the insurer, or as soon as it rejects your complaint."))
    else:
        if facts.grievance_reply_date and facts.grievance_reply_unsatisfactory:
            opens = facts.grievance_reply_date
            deadline = add_months(facts.grievance_reply_date, 12)
            why = "Insurer replied on %s and you're not satisfied." % facts.grievance_reply_date
        else:
            opens = add_months(filed, 1)
            deadline = add_months(opens, 12)
            why = "If the insurer doesn't reply within one month of %s." % filed
        steps.append(EscalationStep(order=2, title="Insurance Ombudsman (free, no lawyer needed)", where="cioins.co.in",
                                    status=_status(today, opens, deadline), opens_on=opens, deadline=deadline,
                                    note=why + " Rule 14: file within one year."))

    steps.append(EscalationStep(order=3, title="Consumer Commission", where="edaakhil.nic.in", status="upcoming",
                                note="If the Ombudsman award is unsatisfactory, or the claim is above Rs 50 lakh."))
    if facts.cover_type == CoverType.EMPLOYER:
        steps[0].note += " Also inform your HR team and the TPA named on your health card."
    return steps


def build_calendar_links(facts: CaseFacts, escalation: list[EscalationStep], today: Optional[date] = None) -> list[dict]:
    """Generate one-click Google Calendar reminders for key IRDAI / Rule 14 milestones."""
    if facts.cover_type == CoverType.PMJAY or not escalation:
        return []
    today = today or date.today()
    links: list[dict] = []
    claim_ref = facts.claim_number or facts.insurer or "Health Insurance Claim"
    omb = next((s for s in escalation if "Ombudsman" in s.title and s.status != "not_applicable"), None)
    if omb and omb.opens_on and omb.deadline:
        links.append({
            "label": f"Add Ombudsman window ({omb.opens_on:%d %b %Y}) to Google Calendar",
            "url": google_calendar_url(
                f"Escalate to Insurance Ombudsman ({claim_ref})",
                omb.opens_on,
                f"30 days since GRO complaint for {claim_ref}. File free complaint at cioins.co.in if unresolved.",
            ),
        })
        links.append({
            "label": f"Add Rule 14 hard deadline ({omb.deadline:%d %b %Y}) to Google Calendar",
            "url": google_calendar_url(
                f"Final Rule 14 Ombudsman Deadline ({claim_ref})",
                omb.deadline,
                f"Last day to file Insurance Ombudsman complaint under Rule 14 for {claim_ref} at cioins.co.in.",
            ),
        })
    elif omb and not facts.grievance_filed_date:
        # Assume user sends GRO appeal today -> remind them in 30 days to escalate to Ombudsman
        day_30 = add_months(today, 1)
        links.append({
            "label": f"Remind me in 30 days ({day_30:%d %b %Y}) on Google Calendar",
            "url": google_calendar_url(
                f"Check Insurer GRO Reply / File Ombudsman ({claim_ref})",
                day_30,
                f"30 days since submitting GRO appeal for {claim_ref}. If insurer hasn't resolved it, file free at cioins.co.in.",
            ),
        })
    return links
