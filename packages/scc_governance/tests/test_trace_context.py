from scc_core.trace_context import traceparent_from_wsgi, validated_traceparent


VALID = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"


def test_valid_w3c_traceparent_is_preserved() -> None:
    assert validated_traceparent(VALID) == VALID


def test_wsgi_traceparent_is_extracted_from_standard_header() -> None:
    assert traceparent_from_wsgi({"HTTP_TRACEPARENT": VALID}) == VALID


def test_missing_or_non_string_traceparent_is_ignored() -> None:
    assert validated_traceparent(None) is None
    assert validated_traceparent(42) is None
    assert traceparent_from_wsgi({}) is None


def test_invalid_traceparent_is_rejected() -> None:
    invalid = (
        "",
        "00-" + "0" * 32 + "-00f067aa0ba902b7-01",
        "00-4bf92f3577b34da6a3ce929d0e0e4736-" + "0" * 16 + "-01",
        "ff-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01",
        "01-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01",
        "00-4BF92F3577B34DA6A3CE929D0E0E4736-00f067aa0ba902b7-01",
        VALID + "-extra",
    )
    for value in invalid:
        assert validated_traceparent(value) is None
