import uuid

from rest_framework.exceptions import ValidationError


def parse_uuid(value: str, field_name: str) -> uuid.UUID:
    """Validate and parse a UUID string, raising DRF ValidationError on invalid input."""
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError) as exc:
        raise ValidationError({field_name: f'Invalid UUID value: {value}'}) from exc


def filter_by_uuid_param(queryset, request, param_name: str, lookup: str | None = None):
    """Filter a queryset by an optional UUID query parameter."""
    raw = request.query_params.get(param_name)
    if raw in (None, ''):
        return queryset
    parsed = parse_uuid(raw, param_name)
    return queryset.filter(**{lookup or param_name: parsed})
