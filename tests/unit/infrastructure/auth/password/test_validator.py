import pytest

from vse_po_99.application.errors import PasswordPolicyError
from vse_po_99.config.password import PasswordConfig
from vse_po_99.infrastructure.auth.password.validator import SimplePasswordValidator

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("password", "context", "violation"),
    [
        ("A1!", [], "must be at least 8 characters long"),
        ("A1!" + "x" * 100, [], "must be at most 64 characters long"),
        ("123456789!", [], "must contain a letter"),
        ("lowercase9!", [], "must contain an uppercase letter"),
        ("UPPERCASE9!", [], "must contain a lowercase letter"),
        ("MixedCase!", [], "must contain a digit"),
        ("MixedCase9", [], "must contain a special character"),
        ("Password1", [], "is too common"),
        (
            "Ax9!WoLf-test",
            ["  wolf@example.org "],
            "must not contain your personal information",
        ),
        (
            "Q4!ExAmPlE-run",
            ["other@example.org"],
            "must not contain your personal information",
        ),
    ],
)
def test_password_rule_diagnostics(password, context, violation):
    validator = SimplePasswordValidator(
        PasswordConfig(
            min_length=8,
            max_length=64,
            require_letter=True,
            require_upper=True,
            require_lower=True,
            require_digit=True,
            require_special=True,
            block_common=True,
            block_context=True,
        )
    )
    with pytest.raises(PasswordPolicyError) as rejected:
        validator.validate(password, context=context)
    assert violation in rejected.value.violations
    assert password not in str(rejected.value)
