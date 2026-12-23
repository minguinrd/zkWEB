"""Spanish for text the server writes. Everything is written, logged and stored in English and
translated only when shown, so entries made in either language read the same."""

import re
from collections.abc import Callable
from itertools import permutations

from fastapi import Request

ROLES = {"viewer": "consulta", "operator": "operador", "admin": "administrador"}
UNCONFIRMED = " (not confirmed by the K20)"

# {a}, {b}... stand for the values inserted into the message.
ES = {
    # Errors
    "Log in first.": "Inicie sesión primero.",
    "Wrong username or password.": "Usuario o contraseña incorrectos.",
    "The current password is wrong.": "La contraseña actual es incorrecta.",
    "Only an operator or an administrator can do this.": (
        "Solo un operador o un administrador puede hacer esto."
    ),
    "Only an administrator can do this.": "Solo un administrador puede hacer esto.",
    "Only an administrator can make someone a K20 administrator.": (
        "Solo un administrador puede nombrar administradores del K20."
    ),
    "There is no backup from {a}.": "No hay ninguna copia de seguridad del {a}.",
    "That account no longer exists.": "Esa cuenta ya no existe.",
    "The username {a} is already taken.": "El nombre de usuario {a} ya está en uso.",
    "This is the only administrator. Make someone else one first.": (
        "Este es el único administrador. Primero nombre a otro."
    ),
    "ID {a} belongs to {b} in the history. Use another ID, "
    "or enter the name {c} to add the same person again.": (
        "El ID {a} pertenece a {b} en el historial. Use otro ID, "
        "o escriba el nombre {c} para agregar de nuevo a la misma persona."
    ),
    "ID {a} is already in use on the K20.": "El ID {a} ya está en uso en el K20.",
    "No user with ID {a} on the K20.": "No hay ningún usuario con el ID {a} en el K20.",
    "{a} has a special role on the K20. Ask an administrator.": (
        "{a} tiene un rol especial en el K20. Pídaselo a un administrador."
    ),
    "Name is too long: this K20 stores {a} bytes, and accented letters use 2.": (
        "El nombre es demasiado largo: este K20 guarda {a} bytes, y las letras con tilde usan 2."
    ),
    "PIN is too long: this K20 stores {a} digits.": (
        "El PIN es demasiado largo: este K20 guarda {a} dígitos."
    ),
    "The K20 is busy with another operation. Try again shortly.": (
        "El K20 está ocupado con otra operación. Intente de nuevo en un momento."
    ),
    "Could not connect to the K20 ({a}). Check that it is on and that "
    "DEVICE_IP and DEVICE_COMM_KEY are right.": (
        "No se pudo conectar con el K20 ({a}). Compruebe que está encendido y que "
        "DEVICE_IP y DEVICE_COMM_KEY son correctos."
    ),
    "The K20 did not respond correctly: {a}": "El K20 no respondió correctamente: {a}",
    "Incomplete read: got {a} of {b} users.": (
        "Lectura incompleta: se recibieron {a} de {b} usuarios."
    ),
    "Incomplete read: got {a} of {b} punches.": (
        "Lectura incompleta: se recibieron {a} de {b} marcaciones."
    ),
    # From pydantic, for values the forms let through
    "String should have at least {a} character": "Debe tener al menos {a} carácter",
    "String should have at least {a} characters": "Debe tener al menos {a} caracteres",
    "String should have at most {a} characters": "Debe tener como máximo {a} caracteres",
    "String should match pattern {a}": "El formato no es válido",
    "Input should be less than or equal to {a}": "El valor máximo es {a}",
    # Activity log
    "(server command)": "(comando del servidor)",
    UNCONFIRMED: " (sin confirmar por el K20)",
    "Changed own password": "Cambió su propia contraseña",
    "Added account": "Cuenta agregada",
    "Edited account": "Cuenta editada",
    "Deleted account": "Cuenta eliminada",
    "Reset account to administrator": "Cuenta restablecida como administrador",
    "Added K20 user": "Usuario del K20 agregado",
    "Edited K20 user": "Usuario del K20 editado",
    "Deleted K20 user": "Usuario del K20 eliminado",
    "Downloaded backup": "Copia de seguridad descargada",
    "Set K20 clock": "Reloj del K20 ajustado",
    "Restarted K20": "K20 reiniciado",
    "Cleared punches from K20": "Marcaciones borradas del K20",
    "{a} punches": "{a} marcaciones",
    "no changes": "sin cambios",
    "password": "contraseña",
    "name was {a}": "antes se llamaba {a}",
    "card": "tarjeta",
    "now K20 administrator": "ahora es administrador del K20",
    "no longer K20 administrator": "ya no es administrador del K20",
    "special role removed": "rol especial quitado",
    **ROLES,
    **{f"role {a} to {b}": f"rol de {ROLES[a]} a {ROLES[b]}" for a, b in permutations(ROLES, 2)},
    # Reports
    "Check-in": "Entrada",
    "Check-out": "Salida",
    "Break out": "Salida a descanso",
    "Break in": "Regreso de descanso",
    "Overtime in": "Entrada de horas extra",
    "Overtime out": "Salida de horas extra",
    "Code {a}": "Código {a}",
    "Punches": "Marcaciones",
    "Daily attendance": "Asistencia diaria",
    "Name": "Nombre",
    "Date": "Fecha",
    "Time": "Hora",
    "State": "Estado",
    "Verify code": "Código de verificación",
    "First": "Primera",
    "Last": "Última",
    "Hours": "Horas",
    "All punches": "Todas las marcaciones",
    "All dates": "Todas las fechas",
    "from": "desde",
    "to": "hasta",
    "{a} rows": "{a} filas",
    "{a} rows are too many to print. Choose a shorter period or one person.": (
        "{a} filas son demasiadas para imprimir. Elija un período más corto o una sola persona."
    ),
    "punches": "marcaciones",  # file names
    "daily": "asistencia-diaria",
}
PATTERNS = [
    (re.compile(re.sub(r"\\{(\w)\\}", r"(?P<\1>.+?)", re.escape(english)), re.DOTALL), spanish)
    for english, spanish in ES.items()
    if "{a}" in english
]

Translator = Callable[[str], str]


def translate(text: str, lang: str | None) -> str:
    """The text in that language, or unchanged if there is no translation."""
    if lang != "es":
        return text
    if text in ES:
        return ES[text]
    for pattern, spanish in PATTERNS:
        if match := pattern.fullmatch(text):
            return spanish.format(**match.groupdict())
    return text


def translator(request: Request) -> Translator:
    """Follows the cookie the web page sets, which plain download links send too."""
    lang = request.cookies.get("lang")
    return lambda text: translate(text, lang)


def translate_entry(entry: dict, t: Translator) -> dict:
    """An activity entry, leaving the names of people and accounts alone."""
    action = entry["action"].removesuffix(UNCONFIRMED)
    unconfirmed = t(UNCONFIRMED) if action != entry["action"] else ""
    separator = ", " if action == "Added account" else ": "
    who, found, changes = entry["detail"].partition(separator)
    if action == "Cleared punches from K20":
        who = t(who)
    return entry | {
        "username": t(entry["username"])
        if entry["username"].startswith("(")
        else entry["username"],
        "action": t(action) + unconfirmed,
        "detail": who + found + ", ".join(t(c) for c in changes.split(", ")),
    }
