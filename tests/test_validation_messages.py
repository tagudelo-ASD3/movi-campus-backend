"""Tests for the Spanish validation messages of the exception handler."""

from typing import List, Literal
from unittest.mock import MagicMock

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app.exceptions.handlers import PYDANTIC_ERROR_TYPES, _validation_field, _validation_message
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


class TestValidationMessageTranslation:
    """Unit tests for _validation_message and _validation_field."""

    @pytest.mark.parametrize(
        "error, message",
        [
            ({"type": "missing", "loc": ("body", "x"), "msg": "Field required"}, "Este campo es obligatorio"),
            ({"type": "string_too_short", "loc": ("body", "x"), "msg": "", "ctx": {"min_length": 3}}, "Debe tener al menos 3 caracteres"),
            ({"type": "greater_than", "loc": ("body", "x"), "msg": "", "ctx": {"gt": 0}}, "Debe ser mayor que 0"),
            ({"type": "value_error", "loc": ("body", "x"), "msg": "Value error, x", "ctx": {"error": ValueError("Mensaje propio")}}, "Mensaje propio"),
            ({"type": "url_parsing", "loc": ("body", "x"), "msg": "Input should be a valid URL"}, "El valor no es válido"),
            ({"type": "string_too_short", "loc": ("body", "x"), "msg": ""}, "El valor no es válido"),
        ],
    )
    def test_translates_pydantic_errors(self, error, message):
        """Check the Spanish message of each kind of Pydantic error.

        @param error: Pydantic error item.
        @type error: dict
        @param message: expected message in Spanish.
        @type message: str
        """
        assert _validation_message(error) == message

    def test_keeps_the_message_of_custom_errors(self, faker):
        """Check that our own PydanticCustomError messages are returned unchanged.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        custom_message = faker.sentence()
        error = {"type": "email_invalid", "loc": ("body", "email"), "msg": custom_message}

        assert "email_invalid" not in PYDANTIC_ERROR_TYPES
        assert _validation_message(error) == custom_message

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

    def test_every_message_is_in_spanish(self, api, handler, faker):
        """Check that wrong types and limits answer 422 with Spanish messages.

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
            {"field": "name", "message": "Debe tener al menos 3 caracteres"},
            {"field": "age", "message": "Debe ser un número entero"},
            {"field": "active", "message": "Debe ser verdadero o falso"},
            {"field": "tags", "message": "Debe ser una lista"},
            {"field": "mode", "message": "Debe ser uno de estos valores: 'bus' o 'walk'"},
        ]
        handler.assert_not_called()

    def test_missing_fields_are_in_spanish(self, api):
        """Check that an empty body lists every field as required in Spanish.

        @param api: HTTP test client.
        @type api: TestClient
        """
        response = api.post("/sample", json={})

        messages = {detail["message"] for detail in response.json()["error"]["details"]}
        assert response.status_code == 422
        assert messages == {"Este campo es obligatorio"}

    def test_malformed_json_has_no_field(self, api):
        """Check that a broken JSON answers 422 with a Spanish message and no field.

        @param api: HTTP test client.
        @type api: TestClient
        """
        response = api.post("/sample", content='{"name": ', headers={"Content-Type": "application/json"})

        assert response.status_code == 422
        assert response.json()["error"]["details"] == [
            {"field": None, "message": "El cuerpo de la petición no es un JSON válido"}
        ]

    def test_body_that_is_not_an_object(self, api, faker):
        """Check that a JSON list instead of an object answers 422 in Spanish.

        @param api: HTTP test client.
        @type api: TestClient
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        response = api.post("/sample", json=[faker.word()])

        assert response.status_code == 422
        assert response.json()["error"]["details"] == [
            {"field": None, "message": "El cuerpo de la petición debe ser un objeto JSON"}
        ]
