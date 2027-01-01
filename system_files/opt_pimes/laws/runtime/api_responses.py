from datetime import datetime


def success(data):

    return {
        "status": "success",
        "timestamp": datetime.utcnow().isoformat(),
        "data": data,
    }


def failure(message):

    return {
        "status": "error",
        "timestamp": datetime.utcnow().isoformat(),
        "message": message,
    }

