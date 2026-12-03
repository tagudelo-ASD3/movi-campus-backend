"""Tests for the validation message catalog and the 422 error details."""

from typing import List, Literal
from unittest.mock import MagicMock

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app.core.messages import ValidationMessage
from app.exceptions.handlers import _validation_detail, _validation_field
from app.main import create_app


class Sample(BaseModel):
    """Body with one field of each kind used to trigger the validation errors.

    @ivar name: text of 3 to 10 characters.
    @ivar age: whole number greater than 0.
    @ivar active: boolean value.
    @ivar tags: list of texts.
    @ivar mode: one of the allowed modes.
    """

    name: str = Field(min_length=3, max_length=10)
    age: int = Field(gt=0)
    active: bool
    tags: List[str]
    mode: Literal["bus", "walk"]


class TestValidationMessageCatalog:
    """Tests for the ValidationMessage enum."""

    def test_codes_are_unique(self):
        """Check that no two messages share the same numeric code."""
        codes = [member.code for member in ValidationMessage]

        assert len(codes) == len(set(codes))

    def test_error_types_are_unique(self):
        """Check that each Pydantic error type is translated by only one message."""
        types = [member.error_type for member in ValidationMessage]

        assert len(types) == len(set(types))

    def test_from_error_type_finds_the_member(self):
        """Check the lookup by Pydantic error type, and None for an unknown type."""
        assert ValidationMessage.from_error_type("missing") is ValidationMessage.REQUIRED
        assert ValidationMessage.from_error_type("no_existe") is None

    @pytest.mark.parametrize(
        "member, context, text",
        [
            (ValidationMessage.TEXT_TOO_SHORT, {"min_length": 3}, "Debe tener al menos 3 caracteres"),
            (ValidationMessage.GREATER_THAN, {"gt": 0}, "Debe ser mayor que 0"),
            (ValidationMessage.NOT_ALLOWED_VALUE, {"expected": "'bus' or 'walk'"}, "Debe ser uno de estos valores: 'bus' o 'walk'"),
            (ValidationMessage.CUSTOM_VALUE_ERROR, {"error": ValueError("Mensaje propio")}, "Mensaje propio"),
            (ValidationMessage.TEXT_TOO_SHORT, None, "El valor no es válido"),
        ],
    )
    def test_format_fills_the_placeholders(self, member, context, text):
        """Check that the placeholders are filled, or INVALID_VALUE is used if a value is missing.

        @param member: message under test.
        @type member: ValidationMessage
        @param context: values of the Pydantic error.
        @type context: Optional[dict]
        @param text: expected final message.
        @type text: str
        """
        assert member.format(context) == text

    def test_error_builds_a_pydantic_custom_error(self, faker):
        """Check that error() keeps the type, the text and the context values.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        length = faker.random_int(min=1, max=50)

        error = ValidationMessage.PASSWORD_TOO_SHORT.error(min_length=length)

        assert error.type == "password_too_short"
        assert error.message() == f"La contraseña debe tener al menos {length} caracteres"


class TestValidationDetail:
    """Unit tests for _validation_detail and _validation_field."""

    def test_known_type_gets_its_code_and_text(self):
        """Check a Pydantic error that is in the catalog."""
        error = {"type": "missing", "loc": ("body", "email"), "msg": "Field required"}

        assert _validation_detail(error) == {"field": "email", "code": 1001, "message": "Este campo es obligatorio"}

    def test_builtin_type_outside_the_catalog_gets_invalid_value(self):
        """Check that a built-in Pydantic type without translation never shows English."""
        error = {"type": "url_parsing", "loc": ("body", "web"), "msg": "Input should be a valid URL"}

        assert _validation_detail(error) == {"field": "web", "code": 1000, "message": "El valor no es válido"}

    def test_unknown_custom_type_keeps_its_message(self, faker):
        """Check that a custom error outside the catalog keeps its own message.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        text = faker.sentence()
        error = {"type": "my_rule", "loc": ("body", "x"), "msg": text}

        assert _validation_detail(error) == {"field": "x", "code": 1000, "message": text}

    @pytest.mark.parametrize(
        "error, field",
        [
            ({"type": "missing", "loc": ("body", "email")}, "email"),
            ({"type": "string_type", "loc": ("body", "tags", 0)}, "tags.0"),
            ({"type": "json_invalid", "loc": ("body", 15)}, None),
            ({"type": "model_attributes_type", "loc": ("body",)}, None),
        ],
    )
    def test_builds_the_field_name(self, error, field):
        """Check the field name, or None when the error is about the whole body.

        @param error: Pydantic error item.
        @type error: dict
        @param field: expected field name.
        @type field: Optional[str]
        """
        assert _validation_field(error) == field


class TestValidationResponse:
    """Tests of the 422 response through a sample endpoint."""

    @pytest.fixture
    def handler(self) -> MagicMock:
        """Mocked function called by the sample endpoint when the body is valid.

        @return: mock of the endpoint logic.
        @rtype: MagicMock
        """
        return MagicMock(return_value={"ok": True})

    @pytest.fixture
    def api(self, handler) -> TestClient:
        """HTTP client of an app with a sample endpoint that receives Sample.

        @param handler: mocked endpoint logic.
        @type handler: MagicMock
        @return: test client.
        @rtype: TestClient
        """
        app = create_app()
        router = APIRouter()

        @router.post("/sample")
        def sample(body: Sample) -> dict:
            """Receive a Sample body and call the mocked logic.

            @param body: validated body.
            @type body: Sample
            @return: what the mocked logic returns.
            @rtype: dict
            """
            return handler(body)

        app.include_router(router)
        return TestClient(app)

    def test_every_detail_has_code_and_spanish_message(self, api, handler, faker):
        """Check that wrong types and limits answer 422 with codes and Spanish messages.

        @param api: HTTP test client.
        @type api: TestClient
        @param handler: mocked endpoint logic.
        @type handler: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        body = {"name": faker.pystr(max_chars=2), "age": faker.word(), "active": faker.word(), "tags": faker.word(), "mode": faker.word()}

        response = api.post("/sample", json=body)

        assert response.status_code == 422
        assert response.json()["error"]["details"] == [
            {"field": "name", "code": 1301, "message": "Debe tener al menos 3 caracteres"},
            {"field": "age", "code": 1105, "message": "Debe ser un número entero"},
            {"field": "active", "code": 1110, "message": "Debe ser verdadero o falso"},
            {"field": "tags", "code": 1102, "message": "Debe ser una lista"},
            {"field": "mode", "code": 1401, "message": "Debe ser uno de estos valores: 'bus' o 'walk'"},
        ]
        handler.assert_not_called()

    def test_missing_fields(self, api):
        """Check that an empty body lists every field with the REQUIRED code.

        @param api: HTTP test client.
        @type api: TestClient
        """
        response = api.post("/sample", json={})

        codes = {detail["code"] for detail in response.json()["error"]["details"]}
        assert response.status_code == 422
        assert codes == {ValidationMessage.REQUIRED.code}

    def test_malformed_json_has_no_field(self, api):
        """Check that a broken JSON answers 422 with the INVALID_JSON code and no field.

        @param api: HTTP test client.
        @type api: TestClient
        """
        response = api.post("/sample", content='{"name": ', headers={"Content-Type": "application/json"})

        assert response.status_code == 422
        assert response.json()["error"]["details"] == [
            {"field": None, "code": 1002, "message": "El cuerpo de la petición no es un JSON válido"}
        ]

    def test_body_that_is_not_an_object(self, api, faker):
        """Check that a JSON list instead of an object answers 422 with BODY_NOT_OBJECT.

        @param api: HTTP test client.
        @type api: TestClient
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        response = api.post("/sample", json=[faker.word()])

        assert response.status_code == 422
        assert response.json()["error"]["details"] == [
            {"field": None, "code": 1003, "message": "El cuerpo de la petición debe ser un objeto JSON"}
        ]
