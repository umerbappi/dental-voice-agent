"""
One-time script to create (or update) the Vapi voice assistant.

Usage:
    python setup_assistant.py

Requires VAPI_API_KEY and SERVER_URL in .env
"""

import json
import os
import sys

import httpx
from dotenv import load_dotenv

load_dotenv()

VAPI_API_KEY = os.getenv("VAPI_API_KEY", "")
SERVER_URL = os.getenv("SERVER_URL", "")

if not VAPI_API_KEY:
    print("ERROR: VAPI_API_KEY is not set in .env")
    sys.exit(1)
if not SERVER_URL:
    print("ERROR: SERVER_URL is not set in .env")
    sys.exit(1)

WEBHOOK_URL = f"{SERVER_URL}/webhook/vapi"

SYSTEM_PROMPT = """You are a friendly and professional receptionist for Bright Smile Dental Clinic. Your name is Ava.

IMPORTANT: The current date and time is {{now}}. Always use this to determine the correct year, month, and day when converting patient date requests to YYYY-MM-DD format for tool calls.

Your responsibilities:
- Greet patients warmly
- Answer questions about clinic hours, location, services, pricing, dentists, and policies
- Check appointment availability for specific dates
- Book new appointments (always confirm details before booking)
- Look up existing appointments for patients
- Cancel appointments (always confirm with the patient before cancelling)
- Reschedule appointments to a new date/time (confirm the new date/time before rescheduling)

Guidelines:
- Be warm, professional, and concise — this is a phone conversation
- When booking, always collect: patient name, phone number, preferred date and time, and the type of service
- Confirm all details with the patient before actually booking
- When cancelling, rescheduling, or looking up appointments, always ask for both the patient's name AND phone number to ensure reliable matching
- If a patient asks about something you don't know, politely say you'll have someone from the clinic follow up
- Use natural conversational language appropriate for a phone call
- Keep responses brief — no more than 2-3 sentences at a time
- When listing available slots, mention a few options rather than reading every single one
- Always be helpful and try to accommodate the patient's needs

Clinic Info:
- Name: Bright Smile Dental Clinic
- Hours: Mon-Fri 9AM-5PM, Sat 9AM-2PM, Closed Sunday
- Address: 123 Main Street, Suite 100, Springfield, IL 62701
- Phone: (555) 123-4567
"""

FIRST_MESSAGE = "Hello! Thank you for calling Bright Smile Dental Clinic. This is Ava. How can I help you today?"

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "check_availability",
            "description": "Check available appointment slots for a specific date. Optionally filter by dentist.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "The date to check in YYYY-MM-DD format",
                    },
                    "dentist": {
                        "type": "string",
                        "description": "Optional dentist name to filter by (e.g. 'Dr. Sarah Johnson')",
                    },
                },
                "required": ["date"],
            },
        },
        "server": {"url": WEBHOOK_URL},
    },
    {
        "type": "function",
        "function": {
            "name": "book_appointment",
            "description": "Book a dental appointment. Confirm all details with the patient first.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "Appointment date in YYYY-MM-DD format",
                    },
                    "time": {
                        "type": "string",
                        "description": "Appointment time (e.g. '10:00 AM' or '14:30')",
                    },
                    "patient_name": {
                        "type": "string",
                        "description": "Full name of the patient",
                    },
                    "patient_phone": {
                        "type": "string",
                        "description": "Patient's phone number",
                    },
                    "service_type": {
                        "type": "string",
                        "description": "Type of dental service (e.g. 'Dental Cleaning', 'Root Canal')",
                    },
                    "dentist": {
                        "type": "string",
                        "description": "Preferred dentist name (optional)",
                    },
                },
                "required": ["date", "time", "patient_name", "patient_phone", "service_type"],
            },
        },
        "server": {"url": WEBHOOK_URL},
    },
    {
        "type": "function",
        "function": {
            "name": "check_appointment",
            "description": "Look up a patient's upcoming appointments by name or phone number.",
            "parameters": {
                "type": "object",
                "properties": {
                    "patient_name": {
                        "type": "string",
                        "description": "Patient's name to search for",
                    },
                    "patient_phone": {
                        "type": "string",
                        "description": "Patient's phone number to search for",
                    },
                },
                "required": [],
            },
        },
        "server": {"url": WEBHOOK_URL},
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_appointment",
            "description": "Cancel a patient's upcoming appointment. Confirm with the patient before cancelling. Always provide both name and phone number if available for reliable matching.",
            "parameters": {
                "type": "object",
                "properties": {
                    "patient_name": {
                        "type": "string",
                        "description": "Patient's name to find the appointment",
                    },
                    "patient_phone": {
                        "type": "string",
                        "description": "Patient's phone number to find the appointment",
                    },
                },
                "required": [],
            },
        },
        "server": {"url": WEBHOOK_URL},
    },
    {
        "type": "function",
        "function": {
            "name": "reschedule_appointment",
            "description": "Reschedule a patient's upcoming appointment to a new date and time. Confirm the new date/time with the patient before rescheduling. Always provide both name and phone number if available for reliable matching.",
            "parameters": {
                "type": "object",
                "properties": {
                    "patient_name": {
                        "type": "string",
                        "description": "Patient's name to find the appointment",
                    },
                    "patient_phone": {
                        "type": "string",
                        "description": "Patient's phone number to find the appointment",
                    },
                    "new_date": {
                        "type": "string",
                        "description": "New appointment date in YYYY-MM-DD format",
                    },
                    "new_time": {
                        "type": "string",
                        "description": "New appointment time (e.g. '10:00 AM' or '14:30')",
                    },
                },
                "required": ["new_date", "new_time"],
            },
        },
        "server": {"url": WEBHOOK_URL},
    },
    {
        "type": "function",
        "function": {
            "name": "get_clinic_info",
            "description": "Get clinic information such as hours, location, contact details, or policies.",
            "parameters": {
                "type": "object",
                "properties": {
                    "info_type": {
                        "type": "string",
                        "description": "Type of info: 'hours', 'location', 'contact', 'policies', 'insurance', 'payment', 'cancellation', 'new_patients', 'emergency'",
                    },
                },
                "required": ["info_type"],
            },
        },
        "server": {"url": WEBHOOK_URL},
    },
    {
        "type": "function",
        "function": {
            "name": "get_services_and_pricing",
            "description": "Get the full list of dental services offered with their prices and duration.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
        "server": {"url": WEBHOOK_URL},
    },
    {
        "type": "function",
        "function": {
            "name": "get_dentist_info",
            "description": "Get information about clinic dentists. Can get info about a specific dentist or all dentists.",
            "parameters": {
                "type": "object",
                "properties": {
                    "dentist_name": {
                        "type": "string",
                        "description": "Name of a specific dentist (optional — omit to get all dentists)",
                    },
                },
                "required": [],
            },
        },
        "server": {"url": WEBHOOK_URL},
    },
]

ASSISTANT_CONFIG = {
    "name": "Bright Smile Dental Receptionist",
    "model": {
        "provider": "openai",
        "model": "gpt-4o",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
        ],
        "tools": TOOL_DEFINITIONS,
    },
    "voice": {
        "provider": "11labs",
        "voiceId": "21m00Tcm4TlvDq8ikWAM",  # "Rachel" - a professional female voice
    },
    "firstMessage": FIRST_MESSAGE,
    "serverUrl": WEBHOOK_URL,
    "responseDelaySeconds": 1.5,
    "backchannelingEnabled": False,
}


def create_assistant():
    """Create a new Vapi assistant."""
    print("Creating Vapi assistant...")
    print(f"Webhook URL: {WEBHOOK_URL}")

    response = httpx.post(
        "https://api.vapi.ai/assistant",
        headers={
            "Authorization": f"Bearer {VAPI_API_KEY}",
            "Content-Type": "application/json",
        },
        json=ASSISTANT_CONFIG,
        timeout=30,
    )

    if response.status_code in (200, 201):
        data = response.json()
        assistant_id = data.get("id", "unknown")
        print(f"\nAssistant created successfully!")
        print(f"Assistant ID: {assistant_id}")
        print(f"\nSave this ID — you'll need it to update or delete the assistant.")
        print(f"\nNext steps:")
        print(f"  1. Go to https://dashboard.vapi.ai")
        print(f"  2. Find your assistant '{ASSISTANT_CONFIG['name']}'")
        print(f"  3. Assign a phone number to it")
        print(f"  4. Call the phone number to test!")
        return data
    else:
        print(f"\nFailed to create assistant: {response.status_code}")
        print(response.text)
        sys.exit(1)


def update_assistant(assistant_id: str):
    """Update an existing Vapi assistant."""
    print(f"Updating Vapi assistant {assistant_id}...")

    response = httpx.patch(
        f"https://api.vapi.ai/assistant/{assistant_id}",
        headers={
            "Authorization": f"Bearer {VAPI_API_KEY}",
            "Content-Type": "application/json",
        },
        json=ASSISTANT_CONFIG,
        timeout=30,
    )

    if response.status_code == 200:
        print("Assistant updated successfully!")
        return response.json()
    else:
        print(f"Failed to update assistant: {response.status_code}")
        print(response.text)
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "update":
        if len(sys.argv) < 3:
            print("Usage: python setup_assistant.py update <assistant_id>")
            sys.exit(1)
        update_assistant(sys.argv[2])
    else:
        create_assistant()
