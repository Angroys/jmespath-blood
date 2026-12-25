"""The lexer."""
import string

from . import _native
from .exceptions import EmptyExpressionError, LexerError


class Lexer(object):
    START_IDENTIFIER = {*string.ascii_letters, "_"}
    VALID_NUMBER = {*string.digits}
    VALID_IDENTIFIER = START_IDENTIFIER | VALID_NUMBER
    WHITESPACE = {*" \t\n\r"}
    SIMPLE_TOKENS = {text: kind for kind, _, text in _native.TOKENS if text and text in ".*],:@(){}"}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        lost = [n for n in vars(cls) if n.startswith(("_consume_", "_match_or", "_next", "START_", "VALID_", "WHITE", "SIMPLE_"))]
        if lost:
            raise NotImplementedError(f"jmespath-blood reads tokens natively and would not use {', '.join(lost)}")

    def tokenize(self, expression):
        """Yields the tokens as dicts. An error comes after the tokens before it."""
        tokens, error = _native.tokenize(expression)
        yield from tokens
        if error is not None:
            raise error
