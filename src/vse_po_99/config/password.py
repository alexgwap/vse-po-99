from pydantic import BaseModel, PositiveInt, SecretStr


class PasswordConfig(BaseModel):
    pepper: SecretStr = SecretStr("dev-insecure-password-pepper-change-me")

    argon2_time_cost: PositiveInt = 2
    argon2_memory_cost: PositiveInt = 65536

    min_length: PositiveInt = 8
    max_length: PositiveInt = 128
    require_letter: bool = True
    require_digit: bool = True
    require_upper: bool = False
    require_lower: bool = False
    require_special: bool = False
    block_common: bool = True
    block_context: bool = True
