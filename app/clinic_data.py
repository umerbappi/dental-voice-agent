CLINIC_INFO = {
    "name": "Bright Smile Dental Clinic",
    "address": "123 Main Street, Suite 100, Springfield, IL 62701",
    "phone": "(555) 123-4567",
    "email": "info@brightsmiledentalclinic.com",
    "website": "www.brightsmiledentalclinic.com",
    "hours": {
        "Monday": "9:00 AM - 5:00 PM",
        "Tuesday": "9:00 AM - 5:00 PM",
        "Wednesday": "9:00 AM - 5:00 PM",
        "Thursday": "9:00 AM - 5:00 PM",
        "Friday": "9:00 AM - 5:00 PM",
        "Saturday": "9:00 AM - 2:00 PM",
        "Sunday": "Closed",
    },
}

DENTISTS = [
    {
        "name": "Dr. Sarah Johnson",
        "specialization": "General Dentistry",
        "experience": "12 years",
        "bio": "Dr. Johnson specializes in preventive care, fillings, and cosmetic dentistry.",
    },
    {
        "name": "Dr. Michael Chen",
        "specialization": "Orthodontics",
        "experience": "8 years",
        "bio": "Dr. Chen is an expert in braces, Invisalign, and bite correction.",
    },
    {
        "name": "Dr. Emily Roberts",
        "specialization": "Pediatric Dentistry",
        "experience": "10 years",
        "bio": "Dr. Roberts loves working with children and makes dental visits fun and stress-free.",
    },
]

SERVICES = [
    {"name": "Dental Cleaning", "price": "$75 - $150", "duration": "30 min"},
    {"name": "Dental Exam & X-Rays", "price": "$100 - $200", "duration": "30 min"},
    {"name": "Teeth Whitening", "price": "$250 - $400", "duration": "60 min"},
    {"name": "Dental Filling (Composite)", "price": "$150 - $300", "duration": "30 min"},
    {"name": "Root Canal Treatment", "price": "$500 - $1000", "duration": "60 min"},
    {"name": "Tooth Extraction (Simple)", "price": "$100 - $200", "duration": "30 min"},
    {"name": "Tooth Extraction (Surgical)", "price": "$200 - $400", "duration": "60 min"},
    {"name": "Dental Crown", "price": "$800 - $1500", "duration": "60 min"},
    {"name": "Dental Implant", "price": "$1500 - $3000", "duration": "90 min"},
    {"name": "Invisalign Consultation", "price": "$100 (waived with treatment)", "duration": "30 min"},
    {"name": "Braces", "price": "$3000 - $6000", "duration": "30 min (initial fitting)"},
    {"name": "Emergency Dental Visit", "price": "$150 - $300", "duration": "30 min"},
]

POLICIES = {
    "cancellation": "Please cancel or reschedule at least 24 hours before your appointment. Late cancellations may incur a $50 fee.",
    "insurance": "We accept most major dental insurance plans including Delta Dental, Cigna, Aetna, MetLife, and United Healthcare. Please bring your insurance card to your first visit.",
    "payment": "We accept cash, credit cards (Visa, MasterCard, Amex), FSA/HSA cards, and offer financing through CareCredit.",
    "new_patients": "New patients should arrive 15 minutes early to complete paperwork. Please bring a valid ID and insurance card.",
    "emergency": "For dental emergencies during business hours, call us immediately. After-hours emergencies should go to the nearest emergency room.",
}


def get_clinic_info_text(info_type: str) -> str:
    """Return formatted clinic info based on the requested type."""
    info_type = info_type.lower().strip()

    if info_type in ("hours", "timing", "timings", "schedule"):
        hours_text = "\n".join(
            f"  {day}: {time}" for day, time in CLINIC_INFO["hours"].items()
        )
        return f"Our business hours are:\n{hours_text}"

    if info_type in ("location", "address", "directions"):
        return f"We are located at {CLINIC_INFO['address']}."

    if info_type in ("contact", "phone", "email"):
        return f"You can reach us at {CLINIC_INFO['phone']} or email {CLINIC_INFO['email']}."

    if info_type in ("policies", "rules", "policy"):
        parts = [f"- {key.replace('_', ' ').title()}: {val}" for key, val in POLICIES.items()]
        return "Our clinic policies:\n" + "\n".join(parts)

    if info_type in ("insurance",):
        return POLICIES["insurance"]

    if info_type in ("payment", "payments"):
        return POLICIES["payment"]

    if info_type in ("cancellation", "cancel"):
        return POLICIES["cancellation"]

    if info_type in ("new_patients", "new patient", "first visit"):
        return POLICIES["new_patients"]

    if info_type in ("emergency",):
        return POLICIES["emergency"]

    # Default: return general info
    return (
        f"{CLINIC_INFO['name']}\n"
        f"Address: {CLINIC_INFO['address']}\n"
        f"Phone: {CLINIC_INFO['phone']}\n"
        f"Email: {CLINIC_INFO['email']}"
    )


def get_services_text() -> str:
    """Return formatted list of all services with pricing."""
    lines = []
    for svc in SERVICES:
        lines.append(f"- {svc['name']}: {svc['price']} ({svc['duration']})")
    return "Our services and pricing:\n" + "\n".join(lines)


def get_dentist_info_text(dentist_name: str | None = None) -> str:
    """Return info about a specific dentist or all dentists."""
    if dentist_name:
        name_lower = dentist_name.lower()
        for d in DENTISTS:
            if name_lower in d["name"].lower():
                return (
                    f"{d['name']} — {d['specialization']}\n"
                    f"Experience: {d['experience']}\n"
                    f"{d['bio']}"
                )
        return f"Sorry, I couldn't find a dentist named '{dentist_name}'. Our dentists are: " + ", ".join(d["name"] for d in DENTISTS)

    lines = []
    for d in DENTISTS:
        lines.append(f"- {d['name']}: {d['specialization']} ({d['experience']} experience)")
    return "Our dental team:\n" + "\n".join(lines)
