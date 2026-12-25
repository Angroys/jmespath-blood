"""The errors of JMESPath. The Blood library raises them; the texts are the original's."""


def _marked(text, column):
    return f"{text}\n{' ' * column}^"


def _count(n):
    return f"{n} argument" if n == 1 else f"{n} arguments"


class JMESPathError(ValueError):
    pass


class ParseError(JMESPathError):
    _ERROR_MESSAGE = "Invalid jmespath expression"

    def __init__(self, lex_position, token_value, token_type, msg=_ERROR_MESSAGE):
        super().__init__(lex_position, token_value, token_type)
        self.lex_position, self.token_value, self.token_type = lex_position, token_value, token_type.upper()
        self.msg = msg
        self.expression = None

    def __str__(self):
        head = (f'{self.msg}: Parse error at column {self.lex_position}, token "{self.token_value}" '
                f"({self.token_type}), for expression:\n")
        return head + _marked(f'"{self.expression}"', self.lex_position + 1)


class IncompleteExpressionError(ParseError):
    def set_expression(self, expression):
        self.expression, self.lex_position = expression, len(expression)
        self.token_type = self.token_value = None

    def __str__(self):
        return "Invalid jmespath expression: Incomplete expression:\n" + _marked(
            f'"{self.expression}"', self.lex_position + 1)


class LexerError(ParseError):
    def __init__(self, lexer_position, lexer_value, message, expression=None):
        super().__init__(lexer_position, lexer_value, message)
        self.lexer_position, self.lexer_value, self.message = lexer_position, lexer_value, message
        self.expression = expression

    def __str__(self):
        return f"Bad jmespath expression: {self.message}:\n" + _marked(f"{self.expression}", self.lexer_position)


class ArityError(ParseError):
    _expected = "Expected"

    def __init__(self, expected, actual, name):
        self.expected_arity, self.actual_arity, self.function_name = expected, actual, name
        self.expression = None

    def __str__(self):
        return (f"{self._expected} {_count(self.expected_arity)} for function {self.function_name}(), "
                f"received {self.actual_arity}")


class VariadictArityError(ArityError):
    _expected = "Expected at least"


class JMESPathTypeError(JMESPathError):
    def __init__(self, function_name, current_value, actual_type, expected_types):
        self.function_name, self.current_value = function_name, current_value
        self.actual_type, self.expected_types = actual_type, expected_types

    def __str__(self):
        return (f"In function {self.function_name}(), invalid type for value: {self.current_value}, "
                f'expected one of: {self.expected_types}, received: "{self.actual_type}"')


class EmptyExpressionError(JMESPathError):
    def __init__(self):
        super().__init__("Invalid JMESPath expression: cannot be empty.")


class UnknownFunctionError(JMESPathError):
    pass
