import logging

from app.calendar_service import get_available_slots, book_appointment, check_appointment, cancel_appointment, reschedule_appointment
from app.clinic_data import get_clinic_info_text, get_services_text, get_dentist_info_text

logger = logging.getLogger(__name__)


def handle_function_call(function_call: dict) -> str:
    """
    Route a Vapi function/tool call to the appropriate handler.

    Args:
        function_call: Dict with 'name' and 'parameters' from Vapi webhook.

    Returns:
        String result to send back to Vapi.
    """
    name = function_call.get("name", "")
    params = function_call.get("parameters", {})

    logger.info("Handling function call: %s with params: %s", name, params)

    try:
        if name == "check_availability":
            result = get_available_slots(
                date_str=params.get("date", ""),
                dentist=params.get("dentist"),
            )
            if result["available"]:
                slots_str = ", ".join(result["slots"])
                return f"{result['message']} {slots_str}"
            return result["message"]

        elif name == "book_appointment":
            result = book_appointment(
                date_str=params.get("date", ""),
                time_str=params.get("time", ""),
                patient_name=params.get("patient_name", ""),
                patient_phone=params.get("patient_phone", ""),
                service_type=params.get("service_type", "General Checkup"),
                dentist=params.get("dentist"),
            )
            return result["message"]

        elif name == "check_appointment":
            result = check_appointment(
                patient_name=params.get("patient_name"),
                patient_phone=params.get("patient_phone"),
            )
            return result["message"]

        elif name == "cancel_appointment":
            result = cancel_appointment(
                patient_name=params.get("patient_name"),
                patient_phone=params.get("patient_phone"),
            )
            return result["message"]

        elif name == "reschedule_appointment":
            result = reschedule_appointment(
                patient_name=params.get("patient_name"),
                patient_phone=params.get("patient_phone"),
                new_date=params.get("new_date", ""),
                new_time=params.get("new_time", ""),
            )
            return result["message"]

        elif name == "get_clinic_info":
            return get_clinic_info_text(params.get("info_type", "general"))

        elif name == "get_services_and_pricing":
            return get_services_text()

        elif name == "get_dentist_info":
            return get_dentist_info_text(params.get("dentist_name"))

        else:
            logger.warning("Unknown function call: %s", name)
            return f"Sorry, I don't know how to handle '{name}'."

    except Exception as e:
        logger.error("Error handling function call %s: %s", name, e)
        return f"Sorry, there was an error processing your request: {e}"
