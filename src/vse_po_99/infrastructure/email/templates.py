# ruff: noqa: RUF001 — the customer-facing copy is written in Russian.

from dataclasses import dataclass
from html import escape

_BRAND = "Всё по 99"


@dataclass(frozen=True, slots=True)
class EmailTemplate:
    title: str
    intro: str
    note: str
    action: str | None = None

    @property
    def subject(self) -> str:
        return f"{self.title} · {_BRAND}"

    def render(self, value: str) -> tuple[str, str]:
        """Return the plain-text and HTML versions of the same message."""
        safe_value = escape(value)
        if self.action:
            instructions = f"{self.action}:\n{value}"
            action_html = f"""
<p style="margin:26px 0 24px">
  <a href="{safe_value}" style="display:inline-block;background:#a83221;
    border-radius:12px;padding:14px 22px;color:#ffffff;font-size:16px;
    line-height:24px;font-weight:bold;text-decoration:none">{escape(self.action)}</a>
</p>
<p style="margin:0;color:#5e4d44;font-size:14px;line-height:22px">
  Если кнопка не открывается, скопируйте ссылку в адресную строку браузера.<br>
  <a href="{safe_value}"
    style="color:#a83221;overflow-wrap:anywhere;word-break:break-all">
    {safe_value}</a>
</p>"""
        else:
            instructions = value
            action_html = f"""
<p style="margin:26px 0 12px;padding:18px 12px;background:#fff2e9;
  border:1px solid #f0d7c7;border-radius:12px;text-align:center;
  color:#76271b;font-size:30px;font-size:clamp(24px,8vw,36px);line-height:44px;
  font-family:Consolas,'Courier New',monospace;font-weight:bold;
  letter-spacing:0.14em">{safe_value}</p>
<p style="margin:0;color:#5e4d44;font-size:14px;line-height:22px">
  Никому не сообщайте код.
</p>"""
        text = f"{self.title}\n\n{self.intro}\n\n{instructions}"
        if self.action is None:
            text += "\n\nНикому не сообщайте код."
        text += f"\n\n{self.note}\n\n{_BRAND}"

        html = f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(self.subject)}</title>
</head>
<body style="margin:0;padding:0;background:#f8f2e9;color:#29211c;
  font-family:Arial,Helvetica,sans-serif">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0"
    style="background:#f8f2e9">
    <tr><td align="center" style="padding:28px 12px">
      <!--[if mso]><table role="presentation" width="560"><tr><td><![endif]-->
      <table role="presentation" width="100%" cellspacing="0" cellpadding="0"
        style="max-width:560px;background:#fffdfa;border:1px solid #eadbce;
          border-radius:20px;text-align:left">
        <tr><td style="padding:20px 24px;background:#34231e;color:#ffe9d5;
          border-radius:19px 19px 0 0;font-size:22px;line-height:28px;font-weight:bold">
          {_BRAND}
        </td></tr>
        <tr><td style="padding:26px 24px 24px">
          <h1 style="margin:0 0 12px;color:#29211c;font-size:28px;line-height:34px">
            {escape(self.title)}
          </h1>
          <p style="margin:0;color:#483a33;font-size:16px;line-height:25px">
            {escape(self.intro)}
          </p>
          {action_html}
        </td></tr>
        <tr><td style="padding:18px 24px 20px;background:#fbf5ee;
          border-top:1px solid #eadbce;border-radius:0 0 19px 19px;
          color:#5e4d44;font-size:14px;line-height:22px">
          {escape(self.note)}
        </td></tr>
      </table>
      <!--[if mso]></td></tr></table><![endif]-->
    </td></tr>
  </table>
</body>
</html>"""
        return text, html


CONFIRM_EMAIL = EmailTemplate(
    title="Подтвердите почту",
    intro="Спасибо, что зарегистрировались во «Всё по 99». Подтвердите адрес, "
    "чтобы войти в личный кабинет.",
    note="Если вы не регистрировались, просто проигнорируйте это письмо.",
    action="Подтвердить почту",
)

LOGIN_CODE = EmailTemplate(
    title="Код для входа",
    intro="Введите одноразовый код на странице входа, чтобы открыть личный кабинет.",
    note="Если вы не пытались войти, просто проигнорируйте это письмо.",
)

EMAIL_CHANGE_CODE = EmailTemplate(
    title="Код для смены почты",
    intro="Введите этот одноразовый код в личном кабинете, "
    "чтобы подтвердить новый адрес.",
    note="Если вы не меняли адрес, просто проигнорируйте это письмо.",
)

VERIFICATION_CODE = EmailTemplate(
    title="Код подтверждения",
    intro="Введите этот одноразовый код в окне, где вы его запросили.",
    note="Если вы не запрашивали код, просто проигнорируйте это письмо.",
)

RESET_PASSWORD = EmailTemplate(
    title="Восстановление пароля",
    intro="Вы запросили сброс пароля. Перейдите по ссылке, чтобы задать новый пароль.",
    note="Если вы не запрашивали сброс, просто проигнорируйте это письмо. "
    "Ваш пароль останется прежним.",
    action="Задать новый пароль",
)
