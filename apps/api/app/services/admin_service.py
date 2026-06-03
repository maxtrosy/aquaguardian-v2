from datetime import datetime, timedelta
from typing import Dict, List, Optional
import hashlib
import secrets
import re

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.repositories import audit_logs_repository, pond_assignments_repository, user_tokens_repository, users_repository
from app.repositories.ponds_repository import get_pond_by_id, list_all_ponds, list_owned_ponds
from app.services import data_service, demo_store, email_service


MEMORY_TOKENS: Dict[str, Dict] = {}
MEMORY_AUDIT_LOGS: List[Dict] = []


def slug_user_id(email: str) -> str:
    local = email.split("@", 1)[0].lower()
    slug = re.sub(r"[^a-z0-9]+", "-", local).strip("-") or "user"
    return "user-{0}".format(slug)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def invite_url(token: str) -> str:
    return "{0}/accept-invite?token={1}".format(settings.frontend_url, token)


def reset_url(token: str) -> str:
    return "{0}/reset-password?token={1}".format(settings.frontend_url, token)


def audit(db: Optional[Session], actor_user_id: Optional[str], action: str, target_type: str, target_id: str, metadata: Optional[Dict] = None) -> Dict:
    if data_service.use_database(db):
        row = audit_logs_repository.create_audit_log(db, actor_user_id, action, target_type, target_id, metadata)
        return audit_logs_repository.audit_to_dict(row)
    item = {
        "id": len(MEMORY_AUDIT_LOGS) + 1,
        "actor_user_id": actor_user_id,
        "action": action,
        "target_type": target_type,
        "target_id": target_id,
        "metadata": metadata or {},
        "created_at": datetime.utcnow().isoformat(),
    }
    MEMORY_AUDIT_LOGS.append(item)
    return item


def memory_public_user(user: Dict) -> Dict:
    assignments = user.get("pond_assignments", [])
    return {
        "id": user["id"],
        "email": user["email"],
        "name": user["name"],
        "role": user["role"],
        "is_active": user.get("is_active", True),
        "invite_status": user.get("invite_status", "active"),
        "last_login_at": user.get("last_login_at"),
        "created_at": user.get("created_at"),
        "updated_at": user.get("updated_at"),
        "pond_assignments": normalize_memory_assignments(assignments),
        "effective_ponds": memory_effective_ponds(user),
    }


def normalize_memory_assignments(assignments: List) -> List[Dict]:
    result = []
    for item in assignments or []:
        pond_id = item.get("pond_id") if isinstance(item, dict) else item
        if not pond_id:
            continue
        pond_name = item.get("pond_name") if isinstance(item, dict) else memory_pond_name(pond_id)
        result.append({"pond_id": pond_id, "pond_name": pond_name})
    return result


def memory_pond_name(pond_id: str) -> Optional[str]:
    for data in demo_store.USER_DATA.values():
        pond = data.get("ponds", {}).get(pond_id)
        if pond:
            return pond.get("name")
    return None


def memory_effective_ponds(user: Dict) -> List[Dict]:
    user_id = user["id"]
    role = user.get("role")
    results: Dict[str, Dict] = {}

    if role == "admin":
        for data in demo_store.USER_DATA.values():
            for pond_id, pond in data.get("ponds", {}).items():
                results[pond_id] = {
                    "pond_id": pond_id,
                    "pond_name": pond.get("name"),
                    "access_source": "admin",
                }
        return sorted(results.values(), key=lambda item: item["pond_id"])

    for pond_id, pond in demo_store.get_user_store(user_id).get("ponds", {}).items():
        results[pond_id] = {
            "pond_id": pond_id,
            "pond_name": pond.get("name"),
            "access_source": "owner",
        }

    for assignment in normalize_memory_assignments(user.get("pond_assignments", [])):
        results[assignment["pond_id"]] = {
            "pond_id": assignment["pond_id"],
            "pond_name": assignment.get("pond_name"),
            "access_source": "assignment",
        }

    return sorted(results.values(), key=lambda item: item["pond_id"])


def effective_ponds(db: Optional[Session], user) -> List[Dict]:
    if not data_service.use_database(db):
        return memory_effective_ponds(user)

    results: Dict[str, Dict] = {}
    if user.role == "admin":
        for pond in list_all_ponds(db):
            results[pond["pond_id"]] = {
                "pond_id": pond["pond_id"],
                "pond_name": pond.get("name"),
                "access_source": "admin",
            }
        return sorted(results.values(), key=lambda item: item["pond_id"])

    for pond in list_owned_ponds(db, user.id):
        results[pond["pond_id"]] = {
            "pond_id": pond["pond_id"],
            "pond_name": pond.get("name"),
            "access_source": "owner",
        }

    for assignment in pond_assignments_repository.list_assignments_by_user(db, user.id):
        results[assignment["pond_id"]] = {
            "pond_id": assignment["pond_id"],
            "pond_name": assignment.get("pond_name"),
            "access_source": "assignment",
        }

    return sorted(results.values(), key=lambda item: item["pond_id"])


def user_response(db: Optional[Session], user) -> Dict:
    if data_service.use_database(db):
        data = users_repository.public_user(user)
        data["pond_assignments"] = [
            {
                "pond_id": item["pond_id"],
                "pond_name": item.get("pond_name"),
            }
            for item in pond_assignments_repository.list_assignments_by_user(db, user.id)
        ]
        data["effective_ponds"] = effective_ponds(db, user)
        return data
    return memory_public_user(user)


def list_users(db: Optional[Session]) -> List[Dict]:
    if data_service.use_database(db):
        return [user_response(db, user) for user in users_repository.list_users(db)]
    return [memory_public_user(user) for user in demo_store.USERS.values()]


def get_user(db: Optional[Session], user_id: str):
    if data_service.use_database(db):
        return users_repository.get_user_by_id(db, user_id)
    return demo_store.get_user_by_id(user_id)


def get_user_by_email(db: Optional[Session], email: str):
    if data_service.use_database(db):
        return users_repository.get_user_by_email(db, email)
    return demo_store.USERS.get(email)


def create_user(db: Optional[Session], actor_user_id: str, payload) -> Dict:
    existing = get_user_by_email(db, payload.email)
    if existing:
        raise ValueError("User already exists")

    user_id = slug_user_id(payload.email)
    if get_user(db, user_id):
        user_id = "{0}-{1}".format(user_id, secrets.token_hex(3))

    if data_service.use_database(db):
        user = users_repository.create_invited_user(db, user_id, payload.email, payload.name, payload.role)
        raw_token, _ = user_tokens_repository.create_user_token(db, user.id, "invite", expires_in_hours=72)
        email_service.send_invitation_email(user.email, user.name, invite_url(raw_token))
        audit(db, actor_user_id, "admin_create_user", "user", user.id, {"email": user.email, "role": user.role})
        response = user_response(db, user)
        response["invite_token"] = raw_token if settings.environment != "production" else None
        return response

    now = datetime.utcnow().isoformat()
    raw_token = secrets.token_urlsafe(32)
    user = {
        "id": user_id,
        "email": payload.email,
        "name": payload.name,
        "role": payload.role,
        "password": "",
        "password_hash": hash_password("pending-invite"),
        "is_active": False,
        "invite_status": "pending_invite",
        "created_at": now,
        "updated_at": now,
        "pond_assignments": [],
    }
    demo_store.USERS[payload.email] = user
    MEMORY_TOKENS[token_hash(raw_token)] = {
        "user_id": user_id,
        "token_type": "invite",
        "expires_at": datetime.utcnow() + timedelta(hours=72),
        "used_at": None,
    }
    email_service.send_invitation_email(user["email"], user["name"], invite_url(raw_token))
    audit(db, actor_user_id, "admin_create_user", "user", user_id, {"email": payload.email, "role": payload.role})
    response = memory_public_user(user)
    response["invite_token"] = raw_token
    return response


def update_user(db: Optional[Session], actor_user_id: str, user_id: str, payload) -> Optional[Dict]:
    user = get_user(db, user_id)
    if not user:
        return None
    data = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else payload.dict(exclude_unset=True)
    if data_service.use_database(db):
        updated = users_repository.update_user(db, user, data)
        audit(db, actor_user_id, "admin_update_user", "user", user_id, data)
        return user_response(db, updated)
    for key, value in data.items():
        if value is not None:
            user[key] = value
    user["updated_at"] = datetime.utcnow().isoformat()
    audit(db, actor_user_id, "admin_update_user", "user", user_id, data)
    return memory_public_user(user)


def ensure_can_disable_or_delete(db: Optional[Session], actor_user_id: str, target_user, action: str) -> None:
    target_id = target_user.id if data_service.use_database(db) else target_user["id"]
    target_role = target_user.role if data_service.use_database(db) else target_user.get("role")
    target_active = target_user.is_active if data_service.use_database(db) else target_user.get("is_active", True)

    if actor_user_id == target_id:
        raise ValueError("Admin cannot {0} itself".format(action))

    if target_role == "admin" and target_active:
        if data_service.use_database(db):
            active_admins = users_repository.count_active_admins(db)
        else:
            active_admins = sum(
                1
                for item in demo_store.USERS.values()
                if item.get("role") == "admin" and item.get("is_active", True)
            )
        if active_admins <= 1:
            raise ValueError("Cannot {0} the only active admin".format(action))


def set_user_active(db: Optional[Session], actor_user_id: str, user_id: str, is_active: bool) -> Optional[Dict]:
    user = get_user(db, user_id)
    if not user:
        return None
    status = "active" if is_active else "disabled"
    if not is_active:
        ensure_can_disable_or_delete(db, actor_user_id, user, "disable")
    if data_service.use_database(db):
        updated = users_repository.set_active(db, user, is_active, status)
        audit(db, actor_user_id, "admin_activate_user" if is_active else "admin_deactivate_user", "user", user_id)
        return user_response(db, updated)
    user["is_active"] = is_active
    user["invite_status"] = status
    user["updated_at"] = datetime.utcnow().isoformat()
    audit(db, actor_user_id, "admin_activate_user" if is_active else "admin_deactivate_user", "user", user_id)
    return memory_public_user(user)


def delete_user(db: Optional[Session], actor_user_id: str, user_id: str) -> bool:
    user = get_user(db, user_id)
    if not user:
        return False
    ensure_can_disable_or_delete(db, actor_user_id, user, "delete")
    if data_service.use_database(db):
        users_repository.set_active(db, user, False, "deleted")
    else:
        user["is_active"] = False
        user["invite_status"] = "deleted"
        user["updated_at"] = datetime.utcnow().isoformat()
    audit(db, actor_user_id, "admin_delete_user", "user", user_id)
    return True


def create_token_for_user(db: Optional[Session], actor_user_id: Optional[str], user_id: str, token_type: str) -> Optional[Dict]:
    user = get_user(db, user_id)
    if not user:
        return None
    if data_service.use_database(db):
        raw_token, _ = user_tokens_repository.create_user_token(db, user.id, token_type, expires_in_hours=24)
        target_url = invite_url(raw_token) if token_type == "invite" else reset_url(raw_token)
        if token_type == "invite":
            email_service.send_invitation_email(user.email, user.name, target_url)
        else:
            email_service.send_password_reset_email(user.email, user.name, target_url)
            users_repository.set_active(db, user, user.is_active, "password_reset_required")
        audit(db, actor_user_id, "admin_resend_invite" if token_type == "invite" else "admin_force_password_reset", "user", user.id)
        return {"ok": True, "token": raw_token if settings.environment != "production" else None}

    raw_token = secrets.token_urlsafe(32)
    MEMORY_TOKENS[token_hash(raw_token)] = {
        "user_id": user_id,
        "token_type": token_type,
        "expires_at": datetime.utcnow() + timedelta(hours=24),
        "used_at": None,
    }
    target_url = invite_url(raw_token) if token_type == "invite" else reset_url(raw_token)
    if token_type == "invite":
        email_service.send_invitation_email(user["email"], user["name"], target_url)
    else:
        user["invite_status"] = "password_reset_required"
        email_service.send_password_reset_email(user["email"], user["name"], target_url)
    audit(db, actor_user_id, "admin_resend_invite" if token_type == "invite" else "admin_force_password_reset", "user", user_id)
    return {"ok": True, "token": raw_token}


def consume_token(db: Optional[Session], raw_token: str, token_type: str):
    if data_service.use_database(db):
        token_row = user_tokens_repository.get_valid_token(db, raw_token, token_type)
        if not token_row:
            return None, None
        return token_row, users_repository.get_user_by_id(db, token_row.user_id)
    token_data = MEMORY_TOKENS.get(token_hash(raw_token))
    if not token_data or token_data["token_type"] != token_type or token_data["used_at"] is not None or token_data["expires_at"] < datetime.utcnow():
        return None, None
    return token_data, get_user(db, token_data["user_id"])


def set_password_from_token(db: Optional[Session], raw_token: str, token_type: str, password: str) -> bool:
    token_row, user = consume_token(db, raw_token, token_type)
    if not token_row or not user:
        return False
    if data_service.use_database(db):
        users_repository.set_password(db, user, password, "active")
        user_tokens_repository.mark_used(db, token_row)
        audit(db, user.id, "user_accept_invite" if token_type == "invite" else "user_reset_password", "user", user.id)
        return True
    user["password"] = password
    user["password_hash"] = hash_password(password)
    user["is_active"] = True
    user["invite_status"] = "active"
    user["updated_at"] = datetime.utcnow().isoformat()
    token_row["used_at"] = datetime.utcnow()
    audit(db, user["id"], "user_accept_invite" if token_type == "invite" else "user_reset_password", "user", user["id"])
    return True


def forgot_password(db: Optional[Session], email: str) -> None:
    user = get_user_by_email(db, email)
    if user:
        user_id = user.id if data_service.use_database(db) else user["id"]
        create_token_for_user(db, None, user_id, "password_reset")


def change_password(db: Optional[Session], user_id: str, current_password: str, new_password: str) -> bool:
    user = get_user(db, user_id)
    if not user:
        return False
    if data_service.use_database(db):
        if not verify_password(current_password, user.password_hash):
            return False
        users_repository.set_password(db, user, new_password, "active")
        audit(db, user_id, "user_change_password", "user", user_id)
        return True
    stored_hash = user.get("password_hash") or hash_password(user.get("password", ""))
    if not verify_password(current_password, stored_hash) and current_password != user.get("password"):
        return False
    user["password"] = new_password
    user["password_hash"] = hash_password(new_password)
    user["invite_status"] = "active"
    audit(db, user_id, "user_change_password", "user", user_id)
    return True


def assign_pond(db: Optional[Session], actor_user_id: str, user_id: str, payload) -> Optional[Dict]:
    user = get_user(db, user_id)
    if not user:
        return None
    if data_service.use_database(db):
        pond = get_pond_by_id(db, actor_user_id, payload.pond_id, is_admin=True)
        if not pond:
            return None
        row = pond_assignments_repository.create_assignment(db, user_id, payload.pond_id, payload.role, created_by=actor_user_id)
        audit(db, actor_user_id, "admin_assign_pond", "pond_assignment", "{0}:{1}".format(user_id, payload.pond_id))
        return pond_assignments_repository.assignment_to_dict(row, pond.name)
    user.setdefault("pond_assignments", [])
    assigned_ids = {item["pond_id"] for item in normalize_memory_assignments(user["pond_assignments"])}
    if payload.pond_id not in assigned_ids:
        user["pond_assignments"].append({"pond_id": payload.pond_id, "pond_name": memory_pond_name(payload.pond_id)})
    audit(db, actor_user_id, "admin_assign_pond", "pond_assignment", "{0}:{1}".format(user_id, payload.pond_id))
    return {"user_id": user_id, "pond_id": payload.pond_id, "pond_name": memory_pond_name(payload.pond_id), "role": payload.role, "created_by": actor_user_id}


def remove_pond_assignment(db: Optional[Session], actor_user_id: str, user_id: str, pond_id: str) -> bool:
    if data_service.use_database(db):
        ok = pond_assignments_repository.delete_assignment(db, user_id, pond_id)
        if ok:
            audit(db, actor_user_id, "admin_remove_pond_assignment", "pond_assignment", "{0}:{1}".format(user_id, pond_id))
        return ok
    user = get_user(db, user_id)
    if not user:
        return False
    assignments = user.setdefault("pond_assignments", [])
    assigned_ids = {item["pond_id"] for item in normalize_memory_assignments(assignments)}
    if pond_id not in assigned_ids:
        return False
    user["pond_assignments"] = [
        item
        for item in assignments
        if (item.get("pond_id") if isinstance(item, dict) else item) != pond_id
    ]
    audit(db, actor_user_id, "admin_remove_pond_assignment", "pond_assignment", "{0}:{1}".format(user_id, pond_id))
    return True


def list_audit_logs(db: Optional[Session], limit: int = 100) -> List[Dict]:
    if data_service.use_database(db):
        return audit_logs_repository.list_audit_logs(db, limit)
    return list(reversed(MEMORY_AUDIT_LOGS[-limit:]))
