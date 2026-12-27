"""Cuentas: registro, invitaciones, contrasenas, roles y asignacion de estanques."""

from datetime import timedelta
from typing import Any, Dict, Iterable, List, Optional, Tuple
import re
import secrets

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import clock, rate_limit
from app.core.config import settings
from app.core.security import (
    has_usable_password, hash_password, unusable_password, verify_password, waste_verification_time,
)
from app.db.session import transaction
from app.repositories import audit_logs_repository, pond_assignments_repository, user_tokens_repository, users_repository
from app.repositories.ponds_repository import get_pond_by_id, list_pond_names
from app.repositories.user_tokens_repository import hash_token as token_hash
from app.services import data_service, demo_store, email_service


MEMORY_TOKENS: Dict[str, Dict] = {}
MEMORY_AUDIT_LOGS: List[Dict] = []

INVITE_HOURS = 72
RESET_HOURS = 24

# Una cuenta cerrada solo la puede volver a abrir un administrador.
CLOSED = {"disabled", "deleted"}


def slug_user_id(email: str) -> str:
    local = email.split("@", 1)[0].lower()
    slug = re.sub(r"[^a-z0-9]+", "-", local).strip("-") or "user"
    return "user-{0}".format(slug)


def _new_user_id(db: Optional[Session], email: str) -> str:
    user_id = slug_user_id(email)
    return "{0}-{1}".format(user_id, secrets.token_hex(3)) if get_user(db, user_id) else user_id


def invite_url(token: str) -> str:
    return "{0}/accept-invite?token={1}".format(settings.frontend_url, token)


def reset_url(token: str) -> str:
    return "{0}/reset-password?token={1}".format(settings.frontend_url, token)


def _visible_token(raw_token: str) -> Optional[str]:
    """El enlace solo se devuelve en local; afuera llega nada mas que por correo."""
    return raw_token if settings.is_local else None


def _now() -> str:
    return clock.iso(clock.utc_now())


def audit(
    db: Optional[Session], actor_user_id: Optional[str], action: str, target_type: str, target_id: str,
    metadata: Optional[Dict] = None,
) -> None:
    if data_service.use_database(db):
        audit_logs_repository.create_audit_log(db, actor_user_id, action, target_type, target_id, metadata)
        return
    MEMORY_AUDIT_LOGS.append({
        "id": len(MEMORY_AUDIT_LOGS) + 1,
        "actor_user_id": actor_user_id,
        "action": action,
        "target_type": target_type,
        "target_id": target_id,
        "metadata": metadata or {},
        "created_at": _now(),
    })


# ── Consulta ─────────────────────────────────────────────────────────────────

def get_user(db: Optional[Session], user_id: str):
    if data_service.use_database(db):
        return users_repository.get_user_by_id(db, user_id)
    return demo_store.get_user_by_id(user_id)


def get_user_by_email(db: Optional[Session], email: str):
    if data_service.use_database(db):
        return users_repository.get_user_by_email(db, email)
    return demo_store.USERS.get(email)


def _with_ponds(user: Dict, ponds: List[Tuple[str, str, str]], assignments: List[Dict]) -> Dict:
    """Agrega a una persona sus asignaciones y los estanques que puede ver, con el motivo."""
    if user["role"] == "admin":
        seen = {pond_id: (name, "admin") for pond_id, name, _ in ponds}
    else:
        seen = {pond_id: (name, "owner") for pond_id, name, owner_id in ponds if owner_id == user["id"]}
        seen.update({item["pond_id"]: (item["pond_name"], "assignment") for item in assignments})
    return {
        **user,
        "pond_assignments": [{"pond_id": item["pond_id"], "pond_name": item["pond_name"]} for item in assignments],
        "effective_ponds": [
            {"pond_id": pond_id, "pond_name": name, "access_source": source}
            for pond_id, (name, source) in sorted(seen.items())
        ],
    }


def _describe_all(db: Session, users: Iterable) -> List[Dict]:
    """Tres consultas en total, sin importar cuantas personas haya."""
    ponds = list_pond_names(db)
    assignments: Dict[str, List[Dict]] = {}
    for item in pond_assignments_repository.list_assignments(db):
        assignments.setdefault(item["user_id"], []).append(item)
    return [_with_ponds(users_repository.public_user(user), ponds, assignments.get(user.id, [])) for user in users]


def _memory_ponds() -> List[Tuple[str, str, str]]:
    return [
        (pond_id, pond["name"], owner_id)
        for owner_id, data in demo_store.USER_DATA.items()
        for pond_id, pond in data["ponds"].items()
    ]


def memory_public_user(user: Dict) -> Dict:
    data = {
        **demo_store.public_user(user),
        "is_active": user.get("is_active", True),
        "invite_status": user.get("invite_status", "active"),
        "last_login_at": user.get("last_login_at"),
        "created_at": user.get("created_at"),
        "updated_at": user.get("updated_at"),
    }
    return _with_ponds(data, _memory_ponds(), user.get("pond_assignments", []))


def user_response(db: Optional[Session], user) -> Dict:
    return _describe_all(db, [user])[0] if data_service.use_database(db) else memory_public_user(user)


def list_users(db: Optional[Session]) -> List[Dict]:
    if data_service.use_database(db):
        return _describe_all(db, users_repository.list_users(db))
    return [memory_public_user(user) for user in demo_store.USERS.values()]


def list_audit_logs(db: Optional[Session], limit: int = 100) -> List[Dict]:
    if data_service.use_database(db):
        return audit_logs_repository.list_audit_logs(db, limit)
    return list(reversed(MEMORY_AUDIT_LOGS[-limit:]))


# ── Entrar y registrarse ─────────────────────────────────────────────────────

def authenticate(db: Optional[Session], email: str, password: str) -> Optional[Dict]:
    """La persona, si el correo y la contrasena coinciden. PermissionError si la cuenta esta cerrada."""
    user = get_user_by_email(db, email)
    if user is None:
        waste_verification_time(password)
        return None
    if data_service.use_database(db):
        if not verify_password(password, user.password_hash):
            return None
        if not user.is_active:
            raise PermissionError("Account is inactive")
        with transaction(db):
            users_repository.record_login(db, user)
            return users_repository.public_user(user)
    if not _check_memory_password(user, password):
        return None
    if not user.get("is_active", True):
        raise PermissionError("Account is inactive")
    user["last_login_at"] = _now()
    return demo_store.public_user(user)


def _check_memory_password(user: Dict, password: str) -> bool:
    # Las cuentas de demostracion traen la clave escrita; las demas, cifrada.
    return verify_password(password, user.get("password_hash") or "plain:{0}".format(user["password"]))


def _add_memory_user(user_id: str, email: str, name: str, role: str, **state: Any) -> Dict:
    now = _now()
    user = {
        "id": user_id, "email": email, "name": name, "role": role,
        "created_at": now, "updated_at": now, "pond_assignments": [], **state,
    }
    demo_store.USERS[email] = user
    return user


def register(db: Optional[Session], payload) -> Dict:
    if get_user_by_email(db, payload.email):
        raise ValueError("User already exists")
    user_id = _new_user_id(db, payload.email)
    if not data_service.use_database(db):
        user = _add_memory_user(
            user_id, payload.email, payload.name, "owner",
            password_hash=hash_password(payload.password), is_active=True, invite_status="active",
        )
        audit(db, user_id, "user_register", "user", user_id)
        return demo_store.public_user(user)
    try:
        with transaction(db):
            user = users_repository.create_user(db, user_id, payload.email, payload.name, "owner", payload.password)
            audit(db, user_id, "user_register", "user", user_id)
            return users_repository.public_user(user)
    except IntegrityError:
        raise ValueError("User already exists")


# ── Invitar y editar ─────────────────────────────────────────────────────────

def _memory_token(user_id: str, token_type: str, hours: int) -> str:
    raw_token = secrets.token_urlsafe(32)
    MEMORY_TOKENS[token_hash(raw_token)] = {
        "user_id": user_id,
        "token_type": token_type,
        "expires_at": clock.utc_now() + timedelta(hours=hours),
        "used_at": None,
    }
    return raw_token


def _cancel_memory_tokens(user_id: str) -> None:
    for token in MEMORY_TOKENS.values():
        if token["user_id"] == user_id and token["used_at"] is None:
            token["used_at"] = clock.utc_now()


def create_user(db: Optional[Session], actor_user_id: str, payload) -> Dict:
    if get_user_by_email(db, payload.email):
        raise ValueError("User already exists")
    rate_limit.emails_by_actor.spend(actor_user_id)
    user_id = _new_user_id(db, payload.email)
    detail = {"email": payload.email, "role": payload.role}

    if not data_service.use_database(db):
        raw_token = _memory_token(user_id, "invite", INVITE_HOURS)
        email_service.send_invitation_email(payload.email, payload.name, invite_url(raw_token))
        user = _add_memory_user(
            user_id, payload.email, payload.name, payload.role,
            password_hash=unusable_password(), is_active=False, invite_status="pending_invite",
        )
        audit(db, actor_user_id, "admin_create_user", "user", user_id, detail)
        return {**memory_public_user(user), "invite_token": _visible_token(raw_token)}

    try:
        with transaction(db):
            user = users_repository.create_invited_user(db, user_id, payload.email, payload.name, payload.role)
            raw_token = user_tokens_repository.create_user_token(db, user_id, "invite", INVITE_HOURS)
            audit(db, actor_user_id, "admin_create_user", "user", user_id, detail)
            # El correo va antes de guardar: si falla no queda una cuenta que nadie puede activar.
            email_service.send_invitation_email(payload.email, payload.name, invite_url(raw_token))
            return {**user_response(db, user), "invite_token": _visible_token(raw_token)}
    except IntegrityError:
        raise ValueError("User already exists")


def update_user(db: Optional[Session], actor_user_id: str, user_id: str, payload) -> Optional[Dict]:
    user = get_user(db, user_id)
    if not user:
        return None
    in_database = data_service.use_database(db)
    current = users_repository.public_user(user) if in_database else memory_public_user(user)
    sent = payload.model_dump(exclude_unset=True, exclude_none=True)
    data = {key: value for key, value in sent.items() if value != current[key]}

    if "invite_status" in data:
        raise ValueError("Use activate, deactivate or invite to change the account status")
    if "email" in data and get_user_by_email(db, data["email"]):
        raise ValueError("User already exists")
    if "role" in data:
        _ensure_other_admin(db, current, "demote")

    if not in_database:
        if "email" in data:
            demo_store.USERS[data["email"]] = demo_store.USERS.pop(user["email"])
        user.update(data, updated_at=_now())
        audit(db, actor_user_id, "admin_update_user", "user", user_id, data)
        return memory_public_user(user)
    try:
        with transaction(db):
            users_repository.update_user(db, user, data)
            audit(db, actor_user_id, "admin_update_user", "user", user_id, data)
            return user_response(db, user)
    except IntegrityError:
        raise ValueError("User already exists")


def _ensure_other_admin(db: Optional[Session], target: Dict, action: str) -> None:
    if target["role"] != "admin" or not target["is_active"]:
        return
    if data_service.use_database(db):
        active = users_repository.count_active_admins(db)
    else:
        active = sum(u["role"] == "admin" and u.get("is_active", True) for u in demo_store.USERS.values())
    if active <= 1:
        raise ValueError("Cannot {0} the only active admin".format(action))


def _set_state(db: Optional[Session], actor_user_id: str, user, is_active: bool, status: str, action: str) -> Dict:
    if not data_service.use_database(db):
        user.update(is_active=is_active, invite_status=status, updated_at=_now())
        if not is_active:
            _cancel_memory_tokens(user["id"])
        audit(db, actor_user_id, action, "user", user["id"])
        return memory_public_user(user)
    with transaction(db):
        users_repository.set_state(db, user, is_active, status)
        if not is_active:
            user_tokens_repository.cancel_pending(db, user.id)
        audit(db, actor_user_id, action, "user", user.id)
        return user_response(db, user)


def activate_user(db: Optional[Session], actor_user_id: str, user_id: str) -> Optional[Dict]:
    user = get_user(db, user_id)
    if not user:
        return None
    in_database = data_service.use_database(db)
    status = user.invite_status if in_database else user.get("invite_status", "active")
    usable = has_usable_password(user.password_hash) if in_database else (
        "password_hash" not in user or has_usable_password(user["password_hash"])
    )
    if usable:
        return _set_state(db, actor_user_id, user, True, "active", "admin_activate_user")
    if status in CLOSED:
        # Nunca acepto la invitacion: vuelve a quedar pendiente y se le puede reenviar.
        return _set_state(db, actor_user_id, user, False, "pending_invite", "admin_activate_user")
    raise ValueError("The user must accept the invitation first")


def close_user(db: Optional[Session], actor_user_id: str, user_id: str, status: str) -> Optional[Dict]:
    """Cierra una cuenta ("disabled" o "deleted"). No borra sus datos ni su historial."""
    user = get_user(db, user_id)
    if not user:
        return None
    verb, action = ("delete", "admin_delete_user") if status == "deleted" else ("disable", "admin_deactivate_user")
    if actor_user_id == user_id:
        raise ValueError("Admin cannot {0} itself".format(verb))
    current = users_repository.public_user(user) if data_service.use_database(db) else memory_public_user(user)
    _ensure_other_admin(db, current, verb)
    return _set_state(db, actor_user_id, user, False, status, action)


# ── Enlaces por correo ───────────────────────────────────────────────────────

def send_link(db: Optional[Session], actor_user_id: str, user_id: str, token_type: str) -> Optional[Dict]:
    """Un administrador reenvia la invitacion o pide un cambio de contrasena."""
    user = get_user(db, user_id)
    if not user:
        return None
    in_database = data_service.use_database(db)
    current = users_repository.public_user(user) if in_database else memory_public_user(user)
    if current["invite_status"] in CLOSED:
        raise ValueError("The account is closed. Activate it first")
    rate_limit.emails_by_actor.spend(actor_user_id)

    if token_type == "invite":
        send, url, hours, action = email_service.send_invitation_email, invite_url, INVITE_HOURS, "admin_resend_invite"
    else:
        send, url, hours, action = (
            email_service.send_password_reset_email, reset_url, RESET_HOURS, "admin_force_password_reset",
        )

    if not in_database:
        _cancel_memory_tokens(user_id)
        raw_token = _memory_token(user_id, token_type, hours)
        send(current["email"], current["name"], url(raw_token))
        if token_type != "invite":
            user["invite_status"] = "password_reset_required"
        audit(db, actor_user_id, action, "user", user_id)
        return {"ok": True, "token": _visible_token(raw_token)}

    with transaction(db):
        user_tokens_repository.cancel_pending(db, user_id)
        raw_token = user_tokens_repository.create_user_token(db, user_id, token_type, hours)
        if token_type != "invite":
            users_repository.set_state(db, user, user.is_active, "password_reset_required")
        audit(db, actor_user_id, action, "user", user_id)
        send(current["email"], current["name"], url(raw_token))
        return {"ok": True, "token": _visible_token(raw_token)}


def forgot_password(db: Optional[Session], email: str) -> Optional[Tuple[str, str, str]]:
    """(correo, nombre, enlace) por enviar, o None. Quien lo pide no se entera de cual fue."""
    user = get_user_by_email(db, email)
    if user is None:
        return None
    in_database = data_service.use_database(db)
    current = users_repository.public_user(user) if in_database else memory_public_user(user)
    if not current["is_active"] or not rate_limit.reset_by_account.allow(email):
        return None
    if in_database:
        with transaction(db):
            user_tokens_repository.cancel_pending(db, current["id"])
            raw_token = user_tokens_repository.create_user_token(db, current["id"], "password_reset", RESET_HOURS)
    else:
        _cancel_memory_tokens(current["id"])
        raw_token = _memory_token(current["id"], "password_reset", RESET_HOURS)
    return current["email"], current["name"], reset_url(raw_token)


# ── Contrasenas ──────────────────────────────────────────────────────────────

def _set_memory_password(user: Dict, password: str) -> None:
    user.pop("password", None)
    user.update(password_hash=hash_password(password), password_changed_at=clock.utc_now(), updated_at=_now())
    _cancel_memory_tokens(user["id"])


def set_password_from_token(db: Optional[Session], raw_token: str, token_type: str, password: str) -> bool:
    action = "user_accept_invite" if token_type == "invite" else "user_reset_password"
    if not data_service.use_database(db):
        token = MEMORY_TOKENS.get(token_hash(raw_token))
        if not token or token["token_type"] != token_type or token["used_at"] or token["expires_at"] < clock.utc_now():
            return False
        user = get_user(db, token["user_id"])
        if not user or user.get("invite_status") in CLOSED:
            return False
        _set_memory_password(user, password)
        user.update(is_active=True, invite_status="active")
        audit(db, user["id"], action, "user", user["id"])
        return True
    with transaction(db):
        token = user_tokens_repository.get_valid_token(db, raw_token, token_type)
        user = users_repository.get_user_by_id(db, token.user_id) if token else None
        if not user or user.invite_status in CLOSED:
            return False
        users_repository.set_password(db, user, password)
        users_repository.set_state(db, user, True, "active")
        user_tokens_repository.cancel_pending(db, user.id)
        audit(db, user.id, action, "user", user.id)
        return True


def change_password(db: Optional[Session], user_id: str, current_password: str, new_password: str) -> Optional[Dict]:
    """La persona, si la contrasena actual era correcta. Las demas sesiones quedan cerradas."""
    user = get_user(db, user_id)
    if not user:
        return None
    if not data_service.use_database(db):
        if not _check_memory_password(user, current_password):
            return None
        _set_memory_password(user, new_password)
        user["invite_status"] = "active"
        audit(db, user_id, "user_change_password", "user", user_id)
        return demo_store.public_user(user)
    if not verify_password(current_password, user.password_hash):
        return None
    with transaction(db):
        users_repository.set_password(db, user, new_password)
        users_repository.set_state(db, user, user.is_active, "active")
        user_tokens_repository.cancel_pending(db, user_id)
        audit(db, user_id, "user_change_password", "user", user_id)
        return users_repository.public_user(user)


# ── Asignacion de estanques ──────────────────────────────────────────────────

def assign_pond(db: Optional[Session], actor_user_id: str, user_id: str, payload) -> Optional[Dict]:
    user = get_user(db, user_id)
    if not user:
        return None
    target = "{0}:{1}".format(user_id, payload.pond_id)
    if data_service.use_database(db):
        with transaction(db):
            pond = get_pond_by_id(db, actor_user_id, payload.pond_id, is_admin=True)
            if not pond:
                return None
            row = pond_assignments_repository.save_assignment(
                db, user_id, payload.pond_id, payload.role, created_by=actor_user_id
            )
            audit(db, actor_user_id, "admin_assign_pond", "pond_assignment", target, {"role": payload.role})
            return pond_assignments_repository.assignment_to_dict(row, pond.name)

    names = {pond_id: name for pond_id, name, _ in _memory_ponds()}
    if payload.pond_id not in names:
        return None
    others = [item for item in user.get("pond_assignments", []) if item["pond_id"] != payload.pond_id]
    assignment = {"pond_id": payload.pond_id, "pond_name": names[payload.pond_id], "role": payload.role}
    user["pond_assignments"] = [*others, assignment]
    audit(db, actor_user_id, "admin_assign_pond", "pond_assignment", target, {"role": payload.role})
    return {"user_id": user_id, "created_by": actor_user_id, **assignment}


def remove_pond_assignment(db: Optional[Session], actor_user_id: str, user_id: str, pond_id: str) -> bool:
    target = "{0}:{1}".format(user_id, pond_id)
    if data_service.use_database(db):
        with transaction(db):
            removed = pond_assignments_repository.delete_assignment(db, user_id, pond_id)
            if removed:
                audit(db, actor_user_id, "admin_remove_pond_assignment", "pond_assignment", target)
            return removed
    user = get_user(db, user_id) or {}
    assignments = user.get("pond_assignments", [])
    remaining = [item for item in assignments if item["pond_id"] != pond_id]
    if len(remaining) == len(assignments):
        return False
    user["pond_assignments"] = remaining
    audit(db, actor_user_id, "admin_remove_pond_assignment", "pond_assignment", target)
    return True
