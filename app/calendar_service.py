import datetime
import logging
from zoneinfo import ZoneInfo

from google.oauth2 import service_account
from googleapiclient.discovery import build

from app.config import get_settings

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/calendar"]

# Business hours per weekday (0=Mon … 5=Sat, 6=Sun)
BUSINESS_HOURS = {
    0: (9, 17),  # Monday 9-5
    1: (9, 17),
    2: (9, 17),
    3: (9, 17),
    4: (9, 17),
    5: (9, 14),  # Saturday 9-2
    # Sunday: closed
}

SLOT_DURATION_MINUTES = 30
TIMEZONE = "America/Chicago"
TZ = ZoneInfo(TIMEZONE)


def _get_calendar_service():
    """Build and return an authorized Google Calendar API service."""
    settings = get_settings()
    credentials = service_account.Credentials.from_service_account_file(
        settings.google_service_account_file, scopes=SCOPES
    )
    return build("calendar", "v3", credentials=credentials)


def _parse_date(date_str: str) -> datetime.date:
    """Parse a date string in YYYY-MM-DD format."""
    return datetime.date.fromisoformat(date_str)


def get_available_slots(date_str: str, dentist: str | None = None) -> dict:
    """
    Return available 30-min appointment slots for a given date.

    Args:
        date_str: Date in YYYY-MM-DD format.
        dentist: Optional dentist name to filter by (not yet implemented as
                 multi-calendar; all dentists share one calendar for demo).
    """
    date = _parse_date(date_str)
    weekday = date.weekday()

    if weekday not in BUSINESS_HOURS:
        return {"available": False, "message": "Sorry, the clinic is closed on Sundays.", "slots": []}

    start_hour, end_hour = BUSINESS_HOURS[weekday]

    # Build all possible slots
    all_slots = []
    current = datetime.datetime(date.year, date.month, date.day, start_hour, 0)
    end_time = datetime.datetime(date.year, date.month, date.day, end_hour, 0)
    while current + datetime.timedelta(minutes=SLOT_DURATION_MINUTES) <= end_time:
        all_slots.append(current)
        current += datetime.timedelta(minutes=SLOT_DURATION_MINUTES)

    # Query Google Calendar for existing events
    settings = get_settings()
    try:
        service = _get_calendar_service()
        # Use timezone-aware bounds so Google returns events in the correct day
        day_start = datetime.datetime(date.year, date.month, date.day, 0, 0, tzinfo=TZ)
        day_end = datetime.datetime(date.year, date.month, date.day, 23, 59, 59, tzinfo=TZ)

        events_result = service.events().list(
            calendarId=settings.google_calendar_id,
            timeMin=day_start.isoformat(),
            timeMax=day_end.isoformat(),
            singleEvents=True,
            orderBy="startTime",
            timeZone=TIMEZONE,
        ).execute()
        events = events_result.get("items", [])
    except Exception as e:
        logger.error("Failed to query Google Calendar: %s", e)
        return {"available": False, "message": f"Error checking calendar: {e}", "slots": []}

    # Find busy times — convert everything to clinic-local naive datetimes
    busy_ranges = []
    for event in events:
        start = event["start"].get("dateTime", event["start"].get("date"))
        end = event["end"].get("dateTime", event["end"].get("date"))
        try:
            busy_start = datetime.datetime.fromisoformat(start).astimezone(TZ).replace(tzinfo=None)
            busy_end = datetime.datetime.fromisoformat(end).astimezone(TZ).replace(tzinfo=None)
            busy_ranges.append((busy_start, busy_end))
        except Exception:
            continue

    # Filter out busy slots
    free_slots = []
    for slot in all_slots:
        slot_end = slot + datetime.timedelta(minutes=SLOT_DURATION_MINUTES)
        is_busy = any(
            slot < busy_end and slot_end > busy_start
            for busy_start, busy_end in busy_ranges
        )
        if not is_busy:
            free_slots.append(slot.strftime("%I:%M %p"))

    if not free_slots:
        return {
            "available": False,
            "message": f"Sorry, there are no available slots on {date.strftime('%A, %B %d, %Y')}.",
            "slots": [],
        }

    dentist_msg = f" with {dentist}" if dentist else ""
    return {
        "available": True,
        "message": f"Available slots on {date.strftime('%A, %B %d, %Y')}{dentist_msg}:",
        "slots": free_slots,
    }


def book_appointment(
    date_str: str,
    time_str: str,
    patient_name: str,
    patient_phone: str,
    service_type: str,
    dentist: str | None = None,
) -> dict:
    """
    Book an appointment by creating a Google Calendar event.

    Args:
        date_str: Date in YYYY-MM-DD format.
        time_str: Time in HH:MM (24h) or h:MM AM/PM format.
        patient_name: Patient's full name.
        patient_phone: Patient's phone number.
        service_type: Type of dental service.
        dentist: Optional dentist name.
    """
    date = _parse_date(date_str)
    weekday = date.weekday()

    if weekday not in BUSINESS_HOURS:
        return {"success": False, "message": "Sorry, the clinic is closed on that day."}

    # Parse time
    try:
        # Try 24h format first
        time_obj = datetime.datetime.strptime(time_str.strip(), "%H:%M").time()
    except ValueError:
        try:
            time_obj = datetime.datetime.strptime(time_str.strip(), "%I:%M %p").time()
        except ValueError:
            try:
                time_obj = datetime.datetime.strptime(time_str.strip(), "%I:%M%p").time()
            except ValueError:
                return {"success": False, "message": f"Could not parse time '{time_str}'. Please use HH:MM format."}

    start_hour, end_hour = BUSINESS_HOURS[weekday]
    appt_start = datetime.datetime.combine(date, time_obj)
    appt_end = appt_start + datetime.timedelta(minutes=SLOT_DURATION_MINUTES)

    if time_obj.hour < start_hour or (appt_end.hour > end_hour or (appt_end.hour == end_hour and appt_end.minute > 0)):
        return {
            "success": False,
            "message": f"That time is outside business hours. On {date.strftime('%A')}s we're open {start_hour}:00 AM to {end_hour % 12 or 12}:00 {'PM' if end_hour >= 12 else 'AM'}.",
        }

    settings = get_settings()
    dentist_text = f" with {dentist}" if dentist else ""
    summary = f"Dental Appointment - {patient_name}"
    description = (
        f"Patient: {patient_name}\n"
        f"Phone: {patient_phone}\n"
        f"Service: {service_type}\n"
        f"Dentist: {dentist or 'Any available'}"
    )

    event = {
        "summary": summary,
        "description": description,
        "start": {
            "dateTime": appt_start.isoformat(),
            "timeZone": TIMEZONE,
        },
        "end": {
            "dateTime": appt_end.isoformat(),
            "timeZone": TIMEZONE,
        },
    }

    try:
        service = _get_calendar_service()
        created_event = service.events().insert(
            calendarId=settings.google_calendar_id, body=event
        ).execute()
        return {
            "success": True,
            "message": (
                f"Appointment booked successfully!\n"
                f"Date: {date.strftime('%A, %B %d, %Y')}\n"
                f"Time: {appt_start.strftime('%I:%M %p')}\n"
                f"Service: {service_type}{dentist_text}\n"
                f"Patient: {patient_name}"
            ),
            "event_id": created_event.get("id"),
        }
    except Exception as e:
        logger.error("Failed to book appointment: %s", e)
        return {"success": False, "message": f"Error booking appointment: {e}"}


def check_appointment(patient_name: str | None = None, patient_phone: str | None = None) -> dict:
    """
    Look up upcoming appointments for a patient by name or phone.
    """
    if not patient_name and not patient_phone:
        return {"found": False, "message": "Please provide a patient name or phone number to look up."}

    settings = get_settings()
    try:
        service = _get_calendar_service()
        now = datetime.datetime.now(TZ).isoformat()

        events_result = service.events().list(
            calendarId=settings.google_calendar_id,
            timeMin=now,
            maxResults=50,
            singleEvents=True,
            orderBy="startTime",
            timeZone=TIMEZONE,
        ).execute()
        events = events_result.get("items", [])
    except Exception as e:
        logger.error("Failed to check appointments: %s", e)
        return {"found": False, "message": f"Error checking appointments: {e}"}

    search_terms = []
    if patient_name:
        search_terms.append(patient_name.lower())
    if patient_phone:
        search_terms.append(patient_phone.lower())
    matching = []
    for event in events:
        text = (event.get("summary", "") + " " + event.get("description", "")).lower()
        if any(term in text for term in search_terms):
            start = event["start"].get("dateTime", event["start"].get("date"))
            try:
                dt = datetime.datetime.fromisoformat(start).astimezone(TZ)
                matching.append({
                    "date": dt.strftime("%A, %B %d, %Y"),
                    "time": dt.strftime("%I:%M %p"),
                    "summary": event.get("summary", ""),
                })
            except Exception:
                continue

    if not matching:
        return {"found": False, "message": f"No upcoming appointments found for '{patient_name or patient_phone}'."}

    appt_lines = [f"- {a['date']} at {a['time']}: {a['summary']}" for a in matching]
    return {
        "found": True,
        "message": f"Found {len(matching)} upcoming appointment(s):\n" + "\n".join(appt_lines),
        "appointments": matching,
    }


def _find_patient_event(patient_name: str | None, patient_phone: str | None):
    """Find a patient's nearest upcoming event. Returns (service, event) or (service, None)."""
    if not patient_name and not patient_phone:
        return None, None

    settings = get_settings()
    service = _get_calendar_service()
    now = datetime.datetime.now(TZ).isoformat()

    events_result = service.events().list(
        calendarId=settings.google_calendar_id,
        timeMin=now,
        maxResults=50,
        singleEvents=True,
        orderBy="startTime",
        timeZone=TIMEZONE,
    ).execute()

    search_terms = []
    if patient_name:
        search_terms.append(patient_name.lower())
    if patient_phone:
        search_terms.append(patient_phone.lower())

    for event in events_result.get("items", []):
        text = (event.get("summary", "") + " " + event.get("description", "")).lower()
        if any(term in text for term in search_terms):
            return service, event

    return service, None


def cancel_appointment(patient_name: str | None = None, patient_phone: str | None = None) -> dict:
    """Cancel a patient's nearest upcoming appointment."""
    if not patient_name and not patient_phone:
        return {"success": False, "message": "Please provide a patient name or phone number to cancel."}

    try:
        service, event = _find_patient_event(patient_name, patient_phone)
        if not event:
            return {"success": False, "message": f"No upcoming appointment found for '{patient_name or patient_phone}'."}

        settings = get_settings()
        start = event["start"].get("dateTime", event["start"].get("date"))
        dt = datetime.datetime.fromisoformat(start).astimezone(TZ)
        summary = event.get("summary", "Appointment")

        service.events().delete(
            calendarId=settings.google_calendar_id,
            eventId=event["id"],
        ).execute()

        return {
            "success": True,
            "message": (
                f"Appointment cancelled successfully.\n"
                f"Cancelled: {summary}\n"
                f"Was scheduled for: {dt.strftime('%A, %B %d, %Y')} at {dt.strftime('%I:%M %p')}"
            ),
        }
    except Exception as e:
        logger.error("Failed to cancel appointment: %s", e)
        return {"success": False, "message": f"Error cancelling appointment: {e}"}


def reschedule_appointment(
    patient_name: str | None = None,
    patient_phone: str | None = None,
    new_date: str = "",
    new_time: str = "",
) -> dict:
    """Reschedule a patient's nearest upcoming appointment to a new date/time."""
    if not patient_name and not patient_phone:
        return {"success": False, "message": "Please provide a patient name or phone number."}
    if not new_date or not new_time:
        return {"success": False, "message": "Please provide both a new date and time for rescheduling."}

    try:
        service, event = _find_patient_event(patient_name, patient_phone)
        if not event:
            return {"success": False, "message": f"No upcoming appointment found for '{patient_name or patient_phone}'."}

        # Parse new date/time
        date = _parse_date(new_date)
        weekday = date.weekday()
        if weekday not in BUSINESS_HOURS:
            return {"success": False, "message": "Sorry, the clinic is closed on that day."}

        try:
            time_obj = datetime.datetime.strptime(new_time.strip(), "%H:%M").time()
        except ValueError:
            try:
                time_obj = datetime.datetime.strptime(new_time.strip(), "%I:%M %p").time()
            except ValueError:
                try:
                    time_obj = datetime.datetime.strptime(new_time.strip(), "%I:%M%p").time()
                except ValueError:
                    return {"success": False, "message": f"Could not parse time '{new_time}'. Please use HH:MM format."}

        start_hour, end_hour = BUSINESS_HOURS[weekday]
        new_start = datetime.datetime.combine(date, time_obj)
        new_end = new_start + datetime.timedelta(minutes=SLOT_DURATION_MINUTES)

        if time_obj.hour < start_hour or (new_end.hour > end_hour or (new_end.hour == end_hour and new_end.minute > 0)):
            return {
                "success": False,
                "message": f"That time is outside business hours. On {date.strftime('%A')}s we're open {start_hour}:00 AM to {end_hour % 12 or 12}:00 {'PM' if end_hour >= 12 else 'AM'}.",
            }

        # Get old time for confirmation message
        old_start = event["start"].get("dateTime", event["start"].get("date"))
        old_dt = datetime.datetime.fromisoformat(old_start).astimezone(TZ)

        # Update the event
        settings = get_settings()
        event["start"] = {"dateTime": new_start.isoformat(), "timeZone": TIMEZONE}
        event["end"] = {"dateTime": new_end.isoformat(), "timeZone": TIMEZONE}

        service.events().update(
            calendarId=settings.google_calendar_id,
            eventId=event["id"],
            body=event,
        ).execute()

        return {
            "success": True,
            "message": (
                f"Appointment rescheduled successfully!\n"
                f"Previous: {old_dt.strftime('%A, %B %d, %Y')} at {old_dt.strftime('%I:%M %p')}\n"
                f"New: {date.strftime('%A, %B %d, %Y')} at {new_start.strftime('%I:%M %p')}"
            ),
        }
    except Exception as e:
        logger.error("Failed to reschedule appointment: %s", e)
        return {"success": False, "message": f"Error rescheduling appointment: {e}"}
