"""Password requirements for new credentials."""
import re
from string import punctuation


PASSWORD_REQUIREMENTS = (
    'Use 10 to 128 characters including an uppercase English letter, '
    'a lowercase English letter, a digit, and a special character such as ! or #.'
)


def valid_password(password):
    return (
        isinstance(password, str)
        and 10 <= len(password) <= 128
        and password.isprintable()
        and re.search(r'[A-Z]', password) is not None
        and re.search(r'[a-z]', password) is not None
        and re.search(r'[0-9]', password) is not None
        and any(character in punctuation for character in password)
    )
