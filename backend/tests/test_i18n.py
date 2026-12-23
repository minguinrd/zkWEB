import ast
import io
from pathlib import Path

import openpyxl
import pytest

from app.i18n import translate

ERRORS = {
    "HTTPException",
    "DeviceError",
    "DeviceBusy",
    "UserExists",
    "UserNotFound",
    "InvalidUser",
    "ProtectedUser",
    "AccountError",
    "AccountNotFound",
}


def shown_texts():
    """Every error message and logged action in the source, with 1 for each inserted value."""
    for file in Path("app").glob("*.py"):
        for node in ast.walk(ast.parse(file.read_text())):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)):
                continue
            if node.func.id not in ERRORS | {"recorded"}:
                continue
            for arg in node.args[-1:] if node.func.id in ERRORS else node.args[2:3]:
                if isinstance(arg, ast.Constant):
                    yield arg.value
                elif isinstance(arg, ast.JoinedStr):
                    yield "".join(
                        v.value if isinstance(v, ast.Constant) else "1" for v in arg.values
                    )


def test_every_message_has_a_spanish_version():
    texts = set(shown_texts())
    assert len(texts) > 25
    assert [t for t in texts if translate(t, "es") == t] == []


@pytest.fixture
def spanish(client):
    client.cookies.set("lang", "es")
    return client


def test_english_without_a_known_language(client):
    for lang in (None, "en", "fr"):
        if lang:
            client.cookies.set("lang", lang)
        assert client.delete("/api/users/999").json()["detail"] == "No user with ID 999 on the K20."


def test_errors(spanish, anon):
    detail = spanish.delete("/api/users/999").json()["detail"]
    assert detail == "No hay ningún usuario con el ID 999 en el K20."
    bad = {"username": "admin", "password": "x"}
    detail = anon.post("/api/login", json=bad, headers={"Cookie": "lang=es"}).json()["detail"]
    assert detail == "Usuario o contraseña incorrectos."


def test_invalid_fields_still_come_as_a_list(spanish):
    body = {"user_id": "50", "name": " ", "card": 9999999999}
    response = spanish.post("/api/users", json=body)
    assert response.status_code == 422
    assert [e["msg"] for e in response.json()["detail"]] == [
        "Debe tener al menos 1 carácter",
        "El valor máximo es 4294967295",
    ]


def test_status_errors(spanish, fake, db):
    db.execute("UPDATE sync_state SET last_error = 'Incomplete read: got 3 of 20 punches.'")
    db.commit()
    fake.offline = True
    status = spanish.get("/api/status").json()
    assert status["error"].startswith("No se pudo conectar con el K20 (")
    assert status["last_error"] == "Lectura incompleta: se recibieron 3 de 20 marcaciones."


def test_activity(spanish, db):
    rows = [
        ("Added account", "admin, viewer"),
        ("Edited account", "olga: role viewer to operator, password"),
        ("Edited K20 user", "Eva (50): name was Pérez, Eva, card, PIN, now K20 administrator"),
        ("Edited K20 user", "Eva (50): no changes"),
        ("Deleted K20 user (not confirmed by the K20)", "ID 2"),
        ("Cleared punches from K20", "20 punches"),
        ("Added K20 user", "Card, viewer (7)"),
    ]
    db.executemany("INSERT INTO activity (username, action, detail) VALUES ('a', ?, ?)", rows)
    db.execute(
        "INSERT INTO activity (username, action, detail) "
        "VALUES ('(server command)', 'Reset account to administrator', 'olga')"
    )
    db.commit()
    items = spanish.get("/api/activity").json()["items"][::-1]
    assert [(i["action"], i["detail"]) for i in items] == [
        ("Cuenta agregada", "admin, consulta"),
        ("Cuenta editada", "olga: rol de consulta a operador, contraseña"),
        (
            "Usuario del K20 editado",
            "Eva (50): antes se llamaba Pérez, Eva, tarjeta, PIN, ahora es administrador del K20",
        ),
        ("Usuario del K20 editado", "Eva (50): sin cambios"),
        ("Usuario del K20 eliminado (sin confirmar por el K20)", "ID 2"),
        ("Marcaciones borradas del K20", "20 marcaciones"),
        ("Usuario del K20 agregado", "Card, viewer (7)"),
        ("Cuenta restablecida como administrador", "olga"),
    ]
    assert items[-1]["username"] == "(comando del servidor)"


def test_exports_and_states(spanish, db):
    db.execute("INSERT INTO punches VALUES ('1', '2026-01-05T08:00:00', 1, 0)")
    db.execute("INSERT INTO punches VALUES ('1', '2026-01-05T09:00:00', 1, 9)")
    db.commit()
    states = {p["state"] for p in spanish.get("/api/punches").json()["items"]}
    assert states == {"Entrada", "Código 9"}
    csv = spanish.get("/api/punches.csv?from=2026-01-05")
    assert csv.text.splitlines()[0] == "\ufeffID,Nombre,Fecha,Hora,Estado,Código de verificación"
    assert ",Entrada," in csv.text
    assert 'filename="marcaciones_desde-2026-01-05.csv"' in csv.headers["content-disposition"]
    book = openpyxl.load_workbook(io.BytesIO(spanish.get("/api/daily.xlsx").content))
    header = [c.value for c in book.active[1]]
    assert header == [
        "ID",
        "Nombre",
        "Fecha",
        "Primera",
        "Última",
        "Horas",
        "Todas las marcaciones",
    ]
    page = spanish.get("/api/daily.html").text
    assert '<html lang="es">' in page
    assert "Asistencia diaria" in page
    assert "Todas las fechas · 1 filas" in page
