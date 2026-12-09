"""Consistent application errors translated to JSON by the HTTP layer."""


class ApiForgeError(Exception):
    status = 500
    code = "internal_error"


class BadRequest(ApiForgeError):
    status = 400
    code = "bad_request"


class NotFound(ApiForgeError):
    status = 404
    code = "not_found"


class MethodNotAllowed(ApiForgeError):
    status = 405
    code = "method_not_allowed"


class Conflict(ApiForgeError):
    status = 409
    code = "conflict"
