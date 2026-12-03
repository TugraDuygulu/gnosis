"""Turkish-aware, bounded case-insensitive substring search for SQLite.

Policy:
- Preserves stored spellings untouched.
- Normalizes both stored text and query to Unicode NFC before folding so
  decomposed combining sequences (e.g. I + U+0307) match precomposed forms.
- Applies Turkish case folding:
    ç/Ç -> ç, ğ/Ğ -> ğ, ö/Ö -> ö, ş/Ş -> ş, ü/Ü -> ü,
    i/İ -> i, ı/I -> ı  (i/İ and ı/I remain strictly distinct).
- Substring matching uses SQLite INSTR(tr_fold(col), %s) > 0 with bound
  parameters (no LIKE wildcards, no SQL interpolation).
- Identifiers/codes (student_number, program.code, course.code) keep ASCII
  icontains so codes like PILOT001 match both 'pilot' and 'PILOT'.
"""

import unicodedata

from django.db import connections
from django.db.backends.signals import connection_created
from django.db.models import CharField, Lookup, TextField

MAX_SEARCH_LENGTH = 200
_TR_UPPER_TO_LOWER = str.maketrans({"I": "ı", "İ": "i"})


def tr_fold(value):
    """Fold text to Turkish lowercase after Unicode NFC normalization."""
    if value is None:
        return None
    normalized = unicodedata.normalize("NFC", str(value))
    # Handle pre-lowered dotted-I sequences (i + combining dot above)
    normalized = normalized.replace("i\u0307", "i")
    return normalized.translate(_TR_UPPER_TO_LOWER).lower()


def _attach_tr_fold(connection):
    if connection.vendor == "sqlite" and connection.connection is not None:
        connection.connection.create_function(
            "tr_fold", 1, tr_fold, deterministic=True,
        )


def _on_connection_created(sender, connection, **kwargs):
    _attach_tr_fold(connection)


def register_sqlite_functions():
    connection_created.connect(
        _on_connection_created,
        dispatch_uid="core.turkish_search.register_sqlite_functions",
    )
    for connection in connections.all():
        _attach_tr_fold(connection)


@CharField.register_lookup
@TextField.register_lookup
class TurkishContains(Lookup):
    lookup_name = "tr_contains"

    def as_sqlite(self, compiler, connection):
        lhs, lhs_params = self.process_lhs(compiler, connection)
        rhs, rhs_params = self.process_rhs(compiler, connection)
        folded_rhs = [
            tr_fold(param) if isinstance(param, str) else param
            for param in rhs_params
        ]
        return f"INSTR(tr_fold({lhs}), {rhs}) > 0", [*lhs_params, *folded_rhs]

    def as_sql(self, compiler, connection):
        lhs, lhs_params = self.process_lhs(compiler, connection)
        rhs, rhs_params = self.process_rhs(compiler, connection)
        folded_rhs = [
            tr_fold(param) if isinstance(param, str) else param
            for param in rhs_params
        ]
        return f"STRPOS(LOWER({lhs}), {rhs}) > 0", [*lhs_params, *folded_rhs]