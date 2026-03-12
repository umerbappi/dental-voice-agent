import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.vapi_handler import handle_function_call

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Dental Voice Agent - Vapi Webhook Server")


@app.get("/")
async def root():
    return {"status": "ok", "service": "Dental Voice Agent"}


@app.post("/webhook/vapi")
async def vapi_webhook(request: Request):
    """
    Main webhook endpoint that Vapi calls for tool/function execution,
    status updates, and end-of-call reports.

    Vapi sends a POST with a JSON body containing a 'message' object.
    The message has a 'type' field indicating the event type.
    """
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"error": "Invalid JSON"})

    message = payload.get("message", {})
    message_type = message.get("type", "")

    logger.info("Received Vapi webhook — type: %s", message_type)

    # --- Tool calls (Vapi sends "tool-calls" with a list of tool invocations) ---
    if message_type == "tool-calls":
        tool_call_list = message.get("toolCallList", [])
        results = []
        for tool_call in tool_call_list:
            tool_call_id = tool_call.get("id", "")
            function_info = tool_call.get("function", {})
            # Parse arguments from JSON string
            import json as _json
            raw_args = function_info.get("arguments", "{}")
            if isinstance(raw_args, str):
                try:
                    params = _json.loads(raw_args)
                except Exception:
                    params = {}
            else:
                params = raw_args
            function_call = {
                "name": function_info.get("name", ""),
                "parameters": params,
            }
            result = handle_function_call(function_call)
            results.append({"toolCallId": tool_call_id, "result": result})
        return JSONResponse(content={"results": results})

    # --- Legacy function-call format ---
    if message_type == "function-call":
        function_call = message.get("functionCall", {})
        result = handle_function_call(function_call)
        return JSONResponse(content={"result": result})

    # --- Status updates (call started, ringing, connected, ended) ---
    if message_type == "status-update":
        status = message.get("status", "")
        logger.info("Call status update: %s", status)
        return JSONResponse(content={})

    # --- End-of-call report ---
    if message_type == "end-of-call-report":
        summary = message.get("summary", "No summary")
        duration = message.get("durationSeconds", 0)
        logger.info("Call ended — duration: %ss, summary: %s", duration, summary)
        return JSONResponse(content={})

    # --- Hang notification ---
    if message_type == "hang":
        logger.info("Hang notification received")
        return JSONResponse(content={})

    # --- Speech update ---
    if message_type == "speech-update":
        return JSONResponse(content={})

    # --- Transcript ---
    if message_type == "transcript":
        return JSONResponse(content={})

    # --- Unknown type — acknowledge anyway ---
    logger.info("Unhandled message type: %s", message_type)
    return JSONResponse(content={})
