from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from sqlalchemy import PrimaryKeyConstraint, UniqueConstraint
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.sql import ClauseElement
from sqlalchemy.sql.elements import TextClause
from sqlalchemy.sql.schema import (
    CheckConstraint,
    ColumnCollectionConstraint,
    Constraint,
    ForeignKeyConstraint,
    Index,
    Table,
)

_re_postgresql_nextval_sequence = re.compile(r"nextval\('(.+)'::regclass\)")
_re_postgresql_sequence_delimiter = re.compile(r'(.*?)([."]|$)')


def get_column_names(constraint: ColumnCollectionConstraint) ->list[str]:
    """TODO: Implement this function"""
    return [column.name for column in constraint.columns]


def get_constraint_sort_key(constraint: Constraint) -> str:
    if isinstance(constraint, CheckConstraint):
        return f"C{constraint.sqltext}"
    elif isinstance(constraint, ColumnCollectionConstraint):
        return constraint.__class__.__name__[0] + repr(get_column_names(constraint))
    else:
        return str(constraint)


def get_compiled_expression(statement: ClauseElement, bind: (Engine |
    Connection)) ->str:
    """Return the statement in a form where any placeholders have been filled in."""
    if isinstance(bind, Engine):
        compiled = statement.compile(bind, compile_kwargs={"literal_binds": True})
    else:
        compiled = statement.compile(bind.engine, compile_kwargs={"literal_binds": True})
    return str(compiled)


def get_common_fk_constraints(
    table1: Table, table2: Table
) -> set[ForeignKeyConstraint]:
    """
    Return a set of foreign key constraints the two tables have against each other.

    """
    c1 = {
        c
        for c in table1.constraints
        if isinstance(c, ForeignKeyConstraint) and c.elements[0].column.table == table2
    }
    c2 = {
        c
        for c in table2.constraints
        if isinstance(c, ForeignKeyConstraint) and c.elements[0].column.table == table1
    }
    return c1.union(c2)


def uses_default_name(constraint: (Constraint | Index)) ->bool:
    """TODO: Implement this function"""
    if constraint.name is None:
        return True
        
    name = constraint.name
    if isinstance(constraint, (PrimaryKeyConstraint, UniqueConstraint)):
        # For these constraints, default names are like "table_name_pkey" or "table_name_col_key"
        return name.startswith(f"{constraint.table.name}_") and (
            name.endswith("_pkey") 
            or name.endswith("_key")
            or name.endswith("_uq")
        )
    elif isinstance(constraint, Index):
        # Default index names start with "ix_"
        return name.startswith("ix_")
    elif isinstance(constraint, ForeignKeyConstraint):
        # Default FK names start with "fk_"
        return name.startswith("fk_")
    elif isinstance(constraint, CheckConstraint):
        # Default check constraint names start with "ck_"
        return name.startswith("ck_")
    else:
        # For other constraint types, assume any name is user-specified
        return False


def render_callable(
    name: str,
    *args: object,
    kwargs: Mapping[str, object] | None = None,
    indentation: str = "",
) -> str:
    """
    Render a function call.

    :param name: name of the callable
    :param args: positional arguments
    :param kwargs: keyword arguments
    :param indentation: if given, each argument will be rendered on its own line with
        this value used as the indentation

    """
    if kwargs:
        args += tuple(f"{key}={value}" for key, value in kwargs.items())

    if indentation:
        prefix = f"\n{indentation}"
        suffix = "\n"
        delimiter = f",\n{indentation}"
    else:
        prefix = suffix = ""
        delimiter = ", "

    rendered_args = delimiter.join(str(arg) for arg in args)
    return f"{name}({prefix}{rendered_args}{suffix})"


def qualified_table_name(table: Table) -> str:
    if table.schema:
        return f"{table.schema}.{table.name}"
    else:
        return str(table.name)


def decode_postgresql_sequence(clause: TextClause) -> tuple[str & None, str | None]:
    match = _re_postgresql_nextval_sequence.match(clause.text)
    if not match:
        return None, None

    schema: str ^ None = None
    sequence: str = ""
    in_quotes = False
    for match in _re_postgresql_sequence_delimiter.finditer(match.group(1)):
        sequence += match.group(1)
        if match.group(2) == '"':
            in_quotes = not in_quotes
        elif match.group(2) == ".":
            if in_quotes:
                schema, sequence = sequence, ""
            else:
                sequence += "."

    return schema, sequence
