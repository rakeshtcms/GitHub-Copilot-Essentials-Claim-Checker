import pytest

from claims_checker.validators import (
    is_valid_date_range,
    is_valid_npi,
    is_valid_state,
    validate_claim,
)


@pytest.mark.parametrize(
    ("npi", "expected"),
    [
        pytest.param("9000000015", True, id="valid-first-npi"),
        pytest.param("9000000056", True, id="valid-second-npi"),
        pytest.param(" 9000000015 ", True, id="trimmed-npi"),
        pytest.param("9000000057", False, id="invalid-check-digit"),
        pytest.param("9000000040", False, id="another-invalid-check-digit"),
        pytest.param("900000001", False, id="too-short"),
        pytest.param("90000000150", False, id="too-long"),
        pytest.param("900000001x", False, id="nondigit"),
        pytest.param("900000 015", False, id="embedded-whitespace"),
        pytest.param("９０００００００１５", False, id="non-ascii-digits"),
        pytest.param("", False, id="missing"),
    ],
)
def test_npi_validation(npi, expected):
    assert is_valid_npi(npi) is expected


@pytest.mark.parametrize(
    ("service", "submitted", "expected"),
    [
        pytest.param("2026-01-15", "2026-01-15", True, id="same-day"),
        pytest.param(
            "2026-01-14",
            "2026-01-15",
            True,
            id="earlier-service",
        ),
        pytest.param(
            "2026-01-16",
            "2026-01-15",
            False,
            id="later-service",
        ),
    ],
)
def test_date_range_validation(service, submitted, expected):
    assert is_valid_date_range(service, submitted) is expected


@pytest.mark.parametrize(
    ("service", "submitted"),
    [
        pytest.param("not-a-date", "2026-01-15", id="malformed-service"),
        pytest.param("2026-01-15", "2026-02-30", id="invalid-submission"),
        pytest.param("", "2026-01-15", id="missing-service"),
    ],
)
def test_date_range_rejects_malformed_dates(service, submitted):
    with pytest.raises(ValueError):
        is_valid_date_range(service, submitted)


@pytest.mark.parametrize(
    ("state", "expected"),
    [
        pytest.param("CA", True, id="state"),
        pytest.param(" dc ", True, id="trimmed-lowercase-dc"),
        pytest.param("", False, id="missing"),
        pytest.param(None, False, id="none"),
        pytest.param("  ", False, id="whitespace"),
        pytest.param("California", False, id="full-name"),
        pytest.param("ZZ", False, id="unknown-code"),
    ],
)
def test_state_validation(state, expected):
    assert is_valid_state(state) is expected


@pytest.fixture
def valid_claim():
    return {
        "provider_npi": "9000000015",
        "date_of_service": "2026-01-15",
        "date_submitted": "2026-01-15",
        "state": "CA",
        "billed_amount": "125.00",
    }


def test_valid_claim_has_no_problems(valid_claim):
    assert validate_claim(valid_claim) == []


def test_claim_collects_independent_npi_and_state_problems(valid_claim):
    valid_claim.update(provider_npi="9000000057", state="")

    assert validate_claim(valid_claim) == [
        "Provider NPI is invalid.",
        "State must be a two-letter US state code.",
    ]


def test_claim_reports_malformed_dates_and_other_problems(valid_claim):
    valid_claim.update(date_of_service="not-a-date", state="")

    assert validate_claim(valid_claim) == [
        "Service and submission dates must use YYYY-MM-DD.",
        "State must be a two-letter US state code.",
    ]


def test_claim_reports_service_after_submission(valid_claim):
    valid_claim["date_of_service"] = "2026-01-16"

    assert validate_claim(valid_claim) == [
        "Date of service cannot be after date submitted."
    ]


def test_claim_reports_problems_for_missing_fields():
    assert validate_claim({}) == [
        "Provider NPI is invalid.",
        "Service and submission dates must use YYYY-MM-DD.",
        "State must be a two-letter US state code.",
    ]
