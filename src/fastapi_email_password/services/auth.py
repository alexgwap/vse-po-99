from fastapi_email_password.db.repos.user import UserRepo
from fastapi_email_password.infra.email import ResendEmail


class AuthService:
    def __init__(self, repo: UserRepo, email_provider: ResendEmail, signer: Signer):
        self._repo = repo
        self._email_sender = email_provider
