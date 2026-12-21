import os
import shutil
from pathlib import Path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "certdesk.settings")
import django

django.setup()

from django.conf import settings
from django.contrib.auth import get_user_model
from certs.models import Batch, Font, Template
from certs.services import generate, import_sheet

BASE_DIR = Path(settings.BASE_DIR)
MEDIA_ROOT = Path(settings.MEDIA_ROOT)
FONTS_DIR = MEDIA_ROOT / "fonts"
TEMPLATES_DIR = MEDIA_ROOT / "templates"
SHEETS_DIR = MEDIA_ROOT / "sheets"

FONTS_DIR.mkdir(parents=True, exist_ok=True)
TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
SHEETS_DIR.mkdir(parents=True, exist_ok=True)

# 1. Sync font, 3 master templates, and St. Francis sheet into MEDIA_ROOT
assets = [
    (BASE_DIR / "DMSans.ttf", FONTS_DIR / "DMSans.ttf"),
    (BASE_DIR / "Training_Workshop_STW_300dpi.png", TEMPLATES_DIR / "Training_Workshop_STW_300dpi.png"),
    (BASE_DIR / "Training_Workshop_Completion_300dpi.png", TEMPLATES_DIR / "Training_Workshop_Completion_300dpi.png"),
    (BASE_DIR / "Faculty_General_UltraHD.png", TEMPLATES_DIR / "Faculty_General_UltraHD.png"),
    (BASE_DIR / "st_francis_completion_40.csv", SHEETS_DIR / "st_francis_completion_40.csv"),
]
for src, dst in assets:
    if not src.exists():
        raise FileNotFoundError(f"Required asset missing: {src}")
    shutil.copy2(src, dst)
    print(f"Synced {src.name} -> {dst}")

# 2. Register DM Sans font
dm_font, _ = Font.objects.get_or_create(name="DM Sans")
dm_font.file.name = "fonts/DMSans.ttf"
dm_font.save()
print(f"Font ready: {dm_font.name} (ID: {dm_font.pk})")

# 3. Shared 300 DPI (3508x2480) layout fields (no QR)
LAYOUT_FIELDS = [
    {
        "key": "name",
        "label": "Name",
        "source": "column",
        "column": "Name",
        "x": 1659,
        "y": 1070,
        "w": 1508,
        "h": 167,
        "align": "center",
        "size": 112,
        "weight": "SemiBold",
        "color": "#3d3b3a",
    },
    {
        "key": "date",
        "label": "Workshop Date",
        "source": "pattern",
        "pattern": "{workshop_date}",
        "x": 684,
        "y": 1658,
        "w": 900,
        "h": 70,
        "align": "left",
        "size": 49,
        "weight": "Regular",
        "color": "#3d3b3a",
    },
    {
        "key": "venue",
        "label": "Venue",
        "source": "pattern",
        "pattern": "{venue}",
        "x": 465,
        "y": 1775,
        "w": 1120,
        "h": 70,
        "align": "left",
        "size": 49,
        "weight": "Regular",
        "color": "#3d3b3a",
    },
    {
        "key": "hours",
        "label": "Total No. of Hours",
        "source": "pattern",
        "pattern": "{hours}",
        "x": 745,
        "y": 1891,
        "w": 702,
        "h": 70,
        "align": "left",
        "size": 49,
        "weight": "Regular",
        "color": "#3d3b3a",
    },
    {
        "key": "issued",
        "label": "Issued on",
        "source": "pattern",
        "pattern": "{issued}",
        "x": 540,
        "y": 2005,
        "w": 877,
        "h": 70,
        "align": "left",
        "size": 49,
        "weight": "Regular",
        "color": "#3d3b3a",
    },
    {
        "key": "cert_no",
        "label": "Certificate No",
        "source": "pattern",
        "pattern": "Certificate No : {cert_no}",
        "x": 242,
        "y": 2114,
        "w": 930,
        "h": 74,
        "align": "left",
        "size": 49,
        "weight": "Regular",
        "color": "#3d3b3a",
        "fill": "#ffffff",
    },
]

PARTICIPATION_SUBJECT = "Certificate of Participation: Geriatric Care Workshop Conducted by Satoru Foundation"
PARTICIPATION_BODY = """Dear Student,

Thank you for attending our Geriatric Care Workshop conducted by the Satoru Foundation. We appreciate your participation in the session.

Please find attached your Certificate of Participation in recognition of your attendance.

If you share your certificate on LinkedIn or any other social media platform, please tag Satoru Foundation—we would love to celebrate your achievement with you! Follow us to stay connected and receive updates on upcoming workshops, internships, and future opportunities:

• LinkedIn: https://in.linkedin.com/company/satoru-foundation
• Instagram: https://www.instagram.com/satoru_foundation/
• Website: https://www.satorufoundation.org/

Warm regards,

Kanagala Sai Charan
Director & Founder, Satoru Foundation
+91 99594 85500 | office@satorufoundation.org"""

COMPLETION_SUBJECT = "Your Certificate of Completion: Gerontology Workshop conducted by Satoru Foundation"
COMPLETION_BODY = """Dear Student,

Congratulations! Thank you for actively participating in all three sessions of the Gerontology Workshop conducted by the Satoru Foundation, and for completing the assessments and feedback.

Please find attached your Certificate of Completion in recognition of your dedication and successful completion of the programme.

If you share your certificate on LinkedIn or any other social media platform, please tag Satoru Foundation—we would love to celebrate your achievement with you! Follow us to stay connected and receive updates on upcoming workshops, internships, and future opportunities:

• LinkedIn: https://in.linkedin.com/company/satoru-foundation
• Instagram: https://www.instagram.com/satoru_foundation/
• Website: https://www.satorufoundation.org/

Warm regards,

Kanagala Sai Charan
Director & Founder, Satoru Foundation
+91 99594 85500 | office@satorufoundation.org"""

FACULTY_SUBJECT = "Certificate of Appreciation: Geriatric Care Workshop Conducted by Satoru Foundation"
FACULTY_BODY = """Respected {name},

Thank you for your valuable contribution to the Geriatric Care Workshop conducted by the Satoru Foundation.

Please find attached your certificate in recognition of your participation.

Follow us to stay connected and receive updates on upcoming programmes and future opportunities:

• LinkedIn: https://in.linkedin.com/company/satoru-foundation
• Instagram: https://www.instagram.com/satoru_foundation/
• Website: https://www.satorufoundation.org/

Warm regards,

Kanagala Sai Charan
Director & Founder, Satoru Foundation
+91 99594 85500 | office@satorufoundation.org"""


def upsert_template(name, image_rel, cert_no_format, default_values, subject, body):
    tmpl, created = Template.objects.get_or_create(name=name)
    tmpl.image.name = image_rel
    tmpl.default_font = dm_font
    tmpl.resolution = 300
    tmpl.cert_no_format = cert_no_format
    tmpl.default_values = default_values
    tmpl.fields = LAYOUT_FIELDS
    tmpl.email_subject = subject
    tmpl.email_body = body
    tmpl.save()
    action = "Created" if created else "Updated"
    print(f"{action} template: {tmpl.name} (ID: {tmpl.pk})")
    return tmpl


# 4. Create the 3 reusable templates (Participation, Completion, Faculty)
part_tmpl = upsert_template(
    name="Training Workshop STW",
    image_rel="templates/Training_Workshop_STW_300dpi.png",
    cert_no_format="SF/STW/{n:03d}/2026",
    default_values={
        "workshop_date": "14 & 15 December 2026",
        "venue": "St. Francis College for Women, Hyderabad",
        "hours": "10 hours",
        "issued": "21 December 2026",
    },
    subject=PARTICIPATION_SUBJECT,
    body=PARTICIPATION_BODY,
)

comp_tmpl = upsert_template(
    name="Training Workshop STW - Completion",
    image_rel="templates/Training_Workshop_Completion_300dpi.png",
    cert_no_format="SF/STW/{n:03d}/2026",
    default_values={
        "workshop_date": "14 & 15 December 2026",
        "venue": "St. Francis College for Women, Hyderabad",
        "hours": "10 hours",
        "issued": "21 December 2026",
    },
    subject=COMPLETION_SUBJECT,
    body=COMPLETION_BODY,
)

fac_tmpl = upsert_template(
    name="Faculty General STG",
    image_rel="templates/Faculty_General_UltraHD.png",
    cert_no_format="SF/GTW/{n:03d}/2026",
    default_values={
        "workshop_date": "8 October 2026",
        "venue": "Trauma Auditorium, NIMS Hospital",
        "hours": "8 hours",
        "issued": "16 October 2026",
    },
    subject=FACULTY_SUBJECT,
    body=FACULTY_BODY,
)

# 5. Create St. Francis Completion batch (40 students: SF/STW/136/2026 to SF/STW/175/2026)
User = get_user_model()
admin_user = User.objects.filter(username="admin").first() or User.objects.filter(is_superuser=True).first()
approver_user = User.objects.filter(username="approver").first()

batch_title = "Gerontology Workshop - St. Francis College for Women (Completion)"
# Clean up previous title if script was already run once
Batch.objects.filter(title="Training Workshop: Geriatric Care - St. Francis College for Women (Completion)").update(title=batch_title)
batch = Batch.objects.filter(title=batch_title).first()
if not batch:
    batch = Batch.objects.create(
        title=batch_title,
        template=comp_tmpl,
        sheet="sheets/st_francis_completion_40.csv",
        created_by=admin_user,
        approver=approver_user,
        cert_no_format="SF/STW/{n:03d}/2026",
        from_name="Satoru Foundation",
        values={
            "workshop_date": "14 & 15 December 2026",
            "venue": "St. Francis College for Women, Hyderabad",
            "hours": "10 hours",
            "issued": "21 December 2026",
        },
        email_subject=COMPLETION_SUBJECT,
        email_body=COMPLETION_BODY,
    )
    print(f"Created batch: {batch.title} (ID: {batch.pk})")
else:
    batch.template = comp_tmpl
    batch.sheet.name = "sheets/st_francis_completion_40.csv"
    batch.approver = approver_user or batch.approver
    batch.cert_no_format = "SF/STW/{n:03d}/2026"
    batch.from_name = "Satoru Foundation"
    batch.values = {
        "workshop_date": "14 & 15 December 2026",
        "venue": "St. Francis College for Women, Hyderabad",
        "hours": "10 hours",
        "issued": "21 December 2026",
    }
    batch.email_subject = COMPLETION_SUBJECT
    batch.email_body = COMPLETION_BODY
    batch.save()
    print(f"Updated batch: {batch.title} (ID: {batch.pk})")

import_sheet(batch, admin_user)
batch.refresh_from_db()
print(f"Imported {batch.certificates.count()} certificates (errors: {batch.errors}). Rendering 300 DPI PDFs...")
generate(batch)
batch.refresh_from_db()

first_cert = batch.certificates.order_by("row").first()
last_cert = batch.certificates.order_by("row").last()
print(f"Batch {batch.pk} status: {batch.status}")
if first_cert and last_cert:
    print(f"First: {first_cert.cert_no} - {first_cert.name} ({first_cert.email})")
    print(f"Last:  {last_cert.cert_no} - {last_cert.name} ({last_cert.email})")
print("DONE!")
