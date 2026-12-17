import json
import sys
from typing import Any, Dict, Optional

class DAPServer:
    def __init__(self):
        self.debugger = None
        self.seq = 1

    def send_response(self, request: Dict[str, Any], body: Optional[Dict[str, Any]] = None, success: bool = True, message: Optional[str] = None):
        response = {
            "seq": self.seq,
            "type": "response",
            "request_seq": request.get("seq", 0),
            "success": success,
            "command": request.get("command", "evaluate")
        }
        self.seq += 1
        if message:
            response["message"] = message
        if body is not None:
            response["body"] = body
        sys.stdout.write(json.dumps(response) + "\r\n\r\n")
        sys.stdout.flush()

    def handle_evaluate(self, request: Dict[str, Any]) -> None:
        args = request.get("arguments", {})
        expression = args.get("expression", "")
        
        if self.debugger is not None and hasattr(self.debugger, "evaluate"):
            eval_result = self.debugger.evaluate(expression)
            if isinstance(eval_result, tuple) and len(eval_result) == 2:
                val, err = eval_result
                if err is not None:
                    result_str = f"Error: {err}"
                else:
                    result_str = str(val)
            else:
                result_str = str(eval_result)
        else:
            result_str = "No active debugger"

        body = {
            "result": result_str,
            "variablesReference": 0
        }
        self.send_response(request, body=body)