#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("PydanticBackedJSONSchema",)

from typing import Any, Type

from pydantic import TypeAdapter, BaseModel
from pydantic.json_schema import GenerateJsonSchema, JsonSchemaValue

from prawn.protocols.JSONSchema import JSONSchema


class PydanticBackedJSONSchema:
    @staticmethod
    def from_base_model(output_type: Type[BaseModel]) -> JSONSchema:
        return BaseModelBackedJSONSchema(output_type)

    @staticmethod
    def adapted_for_type(output_type: Type[Any]) -> JSONSchema:
        return TypeAdapterBackedJSONSchema(output_type)

    def __init__(self) -> None:
        raise NotImplementedError


class BaseModelBackedJSONSchema[T: BaseModel](JSONSchema):
    def __init__(self, output_type: Type[T]):
        self.__output_type = output_type

    def json_schema(self) -> dict[str, Any]:
        return self.__output_type.model_json_schema(
            schema_generator=StrictJSONSchemaGenerator
        )

    def validate_against_schema(self, data: Any) -> T:
        return self.__output_type.model_validate(data)

    def serialize_to_json(self, obj: T) -> dict[str, Any]:
        return obj.model_dump()


class TypeAdapterBackedJSONSchema[T](JSONSchema):
    def __init__(self, output_type: Type[T]):
        self.__adapted_type = TypeAdapter(output_type)

    def json_schema(self) -> dict[str, Any]:
        return self.__adapted_type.json_schema(
            schema_generator=StrictJSONSchemaGenerator
        )

    def validate_against_schema(self, data: Any) -> T:
        if isinstance(data, (str, bytes)):
            return self.__adapted_type.validate_json(data)
        return self.__adapted_type.validate_python(data)

    def serialize_to_json(self, obj: T) -> dict[str, Any]:
        return self.__adapted_type.dump_python(obj)


class StrictJSONSchemaGenerator(GenerateJsonSchema):
    def generate_inner(self, schema: Any) -> JsonSchemaValue:
        json_schema = super().generate_inner(schema)
        self._add_additional_properties(json_schema)
        return json_schema

    def _add_additional_properties(self, schema: Any) -> None:
        if not isinstance(schema, dict):
            return

        if schema.get("type") == "object":
            schema["additionalProperties"] = False

        # Recursively process nested structures
        for key, value in schema.items():
            if key == "properties" and isinstance(value, dict):
                for prop_value in value.values():
                    self._add_additional_properties(prop_value)
            elif key == "items" and isinstance(value, dict):
                self._add_additional_properties(value)
            elif key == "allOf" and isinstance(value, list):
                for item in value:
                    self._add_additional_properties(item)
