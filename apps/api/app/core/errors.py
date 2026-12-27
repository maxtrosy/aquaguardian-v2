"""Lo que puede salir mal por lo que pidio la persona o el sensor, no por una falla.

`main.py` las convierte en respuesta. Van aparte de LookupError y ValueError para que un
error de programacion nunca se disfrace de "no existe".
"""


class RequestError(Exception):
    status_code = 400


class NotFound(RequestError):
    status_code = 404


class NotAllowed(RequestError):
    status_code = 403


class Conflict(RequestError):
    status_code = 409


class Invalid(RequestError):
    status_code = 422
