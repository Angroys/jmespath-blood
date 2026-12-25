"""The parser and its cache of compiled expressions."""
from . import _native, ast, exceptions, lexer, visitor


class ParsedResult(object):
    """A compiled expression. `parsed` is the syntax tree as dicts, made when it is first asked for."""

    def __init__(self, expression, parsed):
        self.expression = expression
        self.parsed = parsed

    @property
    def parsed(self):
        if self._prog is not None:
            # From here on the dicts count, since the caller may change them.
            self.parsed = _native.ast(self._prog)
        return self._tree

    @parsed.setter
    def parsed(self, tree):
        self._tree = tree
        self._prog = None

    def search(self, value, options=None):
        return _native.run(self, value, options)

    def _render_dot_file(self):
        """The syntax tree in the Graphviz language, for debugging."""
        return visitor.GraphvizVisitor().visit(self.parsed)

    def __repr__(self):
        return repr(self.parsed)


class Parser(object):
    BINDING_POWER = {kind: power for kind, power, _ in _native.TOKENS}
    _PROJECTION_STOP = 10
    _CACHE = {}
    _MAX_SIZE = 512

    def __init__(self, lookahead=2):
        pass

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        lost = [n for n in vars(cls) if n in ("BINDING_POWER", "_PROJECTION_STOP", "_expression", "_do_parse", "_match")
                or n.startswith(("_token_", "_parse", "_lookahead", "_error_", "_raise_"))]
        if lost:
            raise NotImplementedError(f"jmespath-blood parses natively and would not use {', '.join(lost)}")

    def parse(self, expression):
        return _native.parse(expression, self._CACHE, self._MAX_SIZE)

    @classmethod
    def purge(cls):
        """Forget all compiled expressions."""
        cls._CACHE.clear()


_native.bind("c_result", ParsedResult)
_native.bind("c_parser", Parser)
