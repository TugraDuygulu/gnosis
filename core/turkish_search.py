"""Field-specific, bounded Turkish case-insensitive substring search for SQLite.

Policy:
- Preserves stored spellings untouched.
- Normalizes both stored text and query to Unicode NFC before folding so
  decomposed combining sequences (e.g. I + U+0307) match precomposed forms.
- Student and instructor names (tr_contains): strict Turkish case folding
  (tr_fold only).
    - ç/Ç -> ç, ğ/Ğ -> ğ, ö/Ö -> ö, ş/Ş -> ş, ü/Ü -> ü
    - Dotted i/İ -> i and dotless ı/I -> ı stay strictly distinct, including
      for one-character queries.
    - Names with capital I (e.g. Isabel, Instructor) require capital I or
      dotless ı at that position.
- Course titles and program names (tr_or_plain_contains): matches when either
  tr_fold or plain Unicode lowercase (plain_fold) matches, so English titles
  and program names (e.g. Introduction to Programming, Information Systems)
  match lowercase queries such as intro / introduction / information.
- Identifiers/codes (student_number, program.code, course.code): keep ASCII
  icontains, including leading zeros.
- Known limitation: ASCII approximations without diacritics (e.g. sule, isik)
  do not match Şule or Işık (on main or here).
- Substring matching uses parameterized SQLite INSTR calls (no LIKE wildcards,
  no SQL interpolation).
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


def plain_fold(value):
    """Fold text with standard Unicode lowercase after NFC normalization."""
    if value is None:
        return None
    return unicodedata.normalize("NFC", str(value)).lower()


def _attach_sqlite_functions(connection):
    if connection.vendor == "sqlite" and connection.connection is not None:
        connection.connection.create_function(
            "tr_fold", 1, tr_fold, deterministic=True,
        )
        connection.connection.create_function(
            "plain_fold", 1, plain_fold, deterministic=True,
        )


def _on_connection_created(sender, connection, **kwargs):
    _attach_sqlite_functions(connection)


def register_sqlite_functions():
    connection_created.connect(
        _on_connection_created,
        dispatch_uid="core.turkish_search.register_sqlite_functions",
    )
    for connection in connections.all():
        _attach_sqlite_functions(connection)


@CharField.register_lookup
@TextField.register_lookup
class TurkishContains(Lookup):
    """Strict Turkish case-insensitive substring lookup for person names."""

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


@CharField.register_lookup
@TextField.register_lookup
class TurkishOrPlainContains(Lookup):
    """Turkish or plain Unicode lowercase substring lookup for titles/programs."""

    lookup_name = "tr_or_plain_contains"

    def as_sqlite(self, compiler, connection):
        lhs, lhs_params = self.process_lhs(compiler, connection)
        rhs, rhs_params = self.process_rhs(compiler, connection)
        tr_params = [
            tr_fold(param) if isinstance(param, str) else param
            for param in rhs_params
        ]
        plain_params = [
            plain_fold(param) if isinstance(param, str) else param
            for param in rhs_params
        ]
        sql = f"(INSTR(tr_fold({lhs}), {rhs}) > 0 OR INSTR(plain_fold({lhs}), {rhs}) > 0)"
        return sql, [*lhs_params, *tr_params, *lhs_params, *plain_params]

    def as_sql(self, compiler, connection):
        lhs, lhs_params = self.process_lhs(compiler, connection)
        rhs, rhs_params = self.process_rhs(compiler, connection)
        folded_rhs = [
            plain_fold(param) if isinstance(param, str) else param
            for param in rhs_params
        ]
        return f"STRPOS(LOWER({lhs}), {rhs}) > 0", [*lhs_params, *folded_rhs]
