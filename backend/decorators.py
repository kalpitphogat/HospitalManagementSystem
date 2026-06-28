from functools import wraps
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from flask import jsonify

def roles_required(*roles):
    def wrapper(fn):
        @wraps(fn)
        def decorator(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt_identity()
            user_roles = claims.get('roles', [])
            if not any(role in user_roles for role in roles):
                return jsonify({"msg": "Access forbidden: insufficient privileges"}), 403
            return fn(*args, **kwargs)
        return decorator
    return wrapper
