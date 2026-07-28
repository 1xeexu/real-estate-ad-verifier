# app/core/response.py

def ok(data):
    return {
        "success": True,
        "data": data
    }

def fail(code: str, message: str):
    return {
        "success": False,
        "error": {
            "code": code, 
            "message": message
        }
    }