"""Generate SAMPLE insurer letters for the demo. Fictional insurer, fictional people, clearly watermarked.
Run: python samples/make_samples.py"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
F = "/usr/share/fonts/truetype/dejavu/"


def font(name, size):
    try:
        return ImageFont.truetype(F + name, size)
    except OSError:
        return ImageFont.load_default()


REG, BOLD, MONO = font("DejaVuSans.ttf", 22), font("DejaVuSans-Bold.ttf", 24), font("DejaVuSansMono.ttf", 20)
HEAD = font("DejaVuSans-Bold.ttf", 34)


def letter(name, lines, table=None):
    W, H = 1240, 1754
    img = Image.new("RGB", (W, H), (252, 252, 249))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 120], fill=(24, 58, 110))
    d.text((60, 30), "SAMPLE HEALTH INSURANCE CO. LTD.", font=HEAD, fill="white")
    d.text((60, 78), "Claims Department, MG Road, Bengaluru 560001  |  DEMO DOCUMENT - FICTIONAL", font=REG, fill=(210, 220, 240))
    y = 160
    for ln in lines:
        f = BOLD if ln.startswith("**") else REG
        txt = ln.strip("*")
        while len(txt) > 88:   # simple wrap
            cut = txt.rfind(" ", 0, 88)
            d.text((60, y), txt[:cut], font=f, fill=(25, 25, 25)); y += 34; txt = txt[cut + 1:]
        d.text((60, y), txt, font=f, fill=(25, 25, 25)); y += 34 if ln else 18
    if table:
        y += 10
        for row in table:
            d.text((60, y), row, font=MONO, fill=(25, 25, 25)); y += 30
    wm = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(wm).text((110, 1450), "SAMPLE - NOT A REAL DOCUMENT", font=font("DejaVuSans-Bold.ttf", 54), fill=(200, 40, 40, 70))
    img = Image.alpha_composite(img.convert("RGBA"), wm).convert("RGB")
    img.save(OUT / name, optimize=True)
    print("wrote", name)


letter("sample_moratorium.png", [
    "Date: 02/09/2026", "",
    "To: Mr. Ramesh Kumar (fictional), Jayanagar, Bengaluru", "",
    "**Policy No: SHI/FF/2021/004512        Claim No: CLM-26-118734",
    "Product: Sample Family Floater Plan    UIN: DEMO-HLT-0001",
    "Policy inception (continuous since): 10/03/2021",
    "Current policy period: 10/03/2026 to 09/03/2027      Sum Insured: Rs 5,00,000", "",
    "Patient: Ramesh Kumar   Admitted: 14/08/2026   Discharged: 19/08/2026",
    "Diagnosis: Osteoarthritis right knee - Total knee replacement (right)",
    "Claim amount: Rs 2,85,000", "",
    "**Subject: Repudiation of reimbursement claim", "",
    "Dear Sir, with reference to the above claim, we regret to inform you that the claim stands repudiated "
    "on account of non-disclosure of pre-existing Hypertension and Type 2 Diabetes Mellitus at the time of "
    "proposal. As per Clause 6.2 of the policy terms and conditions, non-disclosure of material facts renders "
    "the claim inadmissible.", "",
    "If you are not satisfied, you may write to our Grievance Redressal Officer at gro@samplehealth.example.", "",
    "Yours faithfully,", "Claims Manager", "Sample Health Insurance Co. Ltd.",
])

letter("sample_deduction.png", [
    "Date: 12/07/2026", "",
    "To: Ms. Lakshmi Rao (fictional), Malleshwaram, Bengaluru", "",
    "**Policy No: SHI/FF/2023/017733        Claim No: CLM-26-102291",
    "Product: Sample Family Floater Plan    UIN: DEMO-HLT-0001",
    "Policy inception (continuous since): 01/05/2023      Sum Insured: Rs 5,00,000",
    "Patient: Lakshmi Rao   Admitted: 03/07/2026   Discharged: 07/07/2026 (4 days)",
    "Procedure: Laparoscopic inguinal hernia repair",
    "Room category: Single private room at Rs 10,000/day. Eligible room rent: 1% of SI = Rs 5,000/day.", "",
    "**Subject: Claim settlement with deductions", "",
    "Your claim has been settled partially. Since the room opted exceeds the eligible limit, proportionate "
    "deduction of 50% has been applied on the hospital bill as per policy terms. Details below:",
], table=[
    "Bill head                        Billed (Rs)   Deducted (Rs)",
    "Room rent (4 days)                  40,000        20,000",
    "Nursing charges                      8,000         4,000",
    "Surgeon fees                        60,000        30,000",
    "OT charges                          25,000        12,500",
    "Pharmacy & medicines                30,000        15,000",
    "Implants (hernia mesh)              20,000        10,000",
    "Diagnostics (lab & imaging)         12,000         6,000",
    "Consumables (gloves, masks)          3,000         3,000",
    "TOTAL                             1,98,000      1,00,500",
    "Amount paid: Rs 97,500",
])

letter("sample_valid_cataract.png", [
    "Date: 20/10/2026", "",
    "To: Mrs. Savitri Devi (fictional), Mysuru", "",
    "**Policy No: SHI/FF/2025/031904        Claim No: CLM-26-140022",
    "Product: Sample Family Floater Plan    UIN: DEMO-HLT-0001",
    "Policy inception: 01/09/2025 (first policy with us, no portability)      Sum Insured: Rs 3,00,000",
    "Patient: Savitri Devi   Admitted: 05/10/2026 (day care)",
    "Procedure: Cataract surgery (phacoemulsification), right eye",
    "Claim amount: Rs 48,000", "",
    "**Subject: Repudiation of claim", "",
    "We regret that the claim is not payable as cataract is subject to a specific waiting period of 24 months "
    "from the first policy inception date, as per Clause 4.2 of the policy. The hospitalisation occurred "
    "within this waiting period.", "",
    "Yours faithfully,", "Claims Manager", "Sample Health Insurance Co. Ltd.",
])
