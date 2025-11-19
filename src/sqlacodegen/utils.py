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


def get_column_names(constraint: ColumnCollectionConstraint) -> list[str]:
    return list(constraint.columns.keys())


def get_constraint_sort_key(constraint: Constraint) ->str:
    """TODO: Implement this function"""
    if isinstance(constraint, PrimaryKeyConstraint):
        prefix = "1_pk"
    elif isinstance(constraint, ForeignKeyConstraint):
        prefix = "2_fk"
    elif isinstance(constraint, UniqueConstraint):
        prefix = "3_uq"
    elif isinstance(constraint, CheckConstraint):
        prefix = "4_ck"
    elif isinstance(constraint, Index):
        prefix = "5_idx"
    else:
        prefix = "6_unknown"
    
    table_name = constraint.table.name if constraint.table else ""
    constraint_name = constraint.name or ""
    
    if isinstance(constraint, ColumnCollectionConstraint):
        columns = "_".join(col.name for col in constraint.columns)
    else:
        columns = ""
    
    return f"{prefix}_{table_name}_{constraint_name}_{columns}"


def get_compiled_expression(statement: ClauseElement, bind: Engine | Connection) -> str:
    """Return the statement in a form where any placeholders have been filled in."""
    return str(statement.compile(bind, compile_kwargs={"literal_binds": True}))


def get_common_fk_constraints(table1: Table, table2: Table) ->set[
    ForeignKeyConstraint]:
    """
    Return a set of foreign key constraints the two tables have against each other.

    """
    common_constraints = set()
    
    # Check constraints in table1 that reference table2
    for constraint in table1.constraints:
        if isinstance(constraint, ForeignKeyConstraint):
            referred_table = constraint.referred_table
            if referred_table == table2.name or referred_table == qualified_table_name(table2):
                common_constraints.add(constraint)
    
    # Check constraints in table2 that reference table1
    for constraint in table2.constraints:
        if isinstance(constraint, ForeignKeyConstraint):
            referred_table = constraint.referred_table
            if referred_table == table1.name or referred_table == qualified_table_name(table1):
                common_constraints.add(constraint)
    
    return common_constraints


def uses_default_name(constraint: Constraint | Index) -> bool:
    if constraint.table is None or not constraint.name:
        return True

    table = constraint.table
    values: dict[str, Any] = {
        "table_name": table.name,
        "constraint_name": constraint.name,
    }
    if isinstance(constraint, (Index, ColumnCollectionConstraint)):
        values.update(
            {
                "column_0N_name": "".join(col.name for col in constraint.columns),
                "column_0_N_name": "_".join(col.name for col in constraint.columns),
                "column_0N_label": "".join(
                    col.label(col.name).name for col in constraint.columns
                ),
                "column_0_N_label": "_".join(
                    col.label(col.name).name for col in constraint.columns
                ),
                "column_0N_key": "".join(
                    col.key for col in constraint.columns if col.key
                ),
                "column_0_N_key": "_".join(
                    col.key for col in constraint.columns if col.key
                ),
            }
        )
        if constraint.columns:
            columns = constraint.columns.values()
            values.update(
                {
                    "column_0_name": columns[0].name,
                    "column_0_label": columns[0].label(columns[0].name).name,
                    "column_0_key": columns[0].key,
                }
            )

    if isinstance(constraint, Index):
        key = "ix"
    elif isinstance(constraint, CheckConstraint):
        key = "ck"
    elif isinstance(constraint, UniqueConstraint):
        key = "uq"
    elif isinstance(constraint, PrimaryKeyConstraint):
        key = "pk"
    elif isinstance(constraint, ForeignKeyConstraint):
        key = "fk"
        values.update(
            {
                "referred_table_name": constraint.referred_table,
                "referred_column_0_name": constraint.elements[0].column.name,
                "referred_column_0N_name": "".join(
                    fk.column.name for fk in constraint.elements
                ),
                "referred_column_0_N_name": "_".join(
                    fk.column.name for fk in constraint.elements
                ),
                "referred_column_0_label": constraint.elements[0]
                .column.label(constraint.elements[0].column.name)
                .name,
                "referred_fk.column_0N_label": "".join(
                    fk.column.label(fk.column.name).name for fk in constraint.elements
                ),
                "referred_fk.column_0_N_label": "_".join(
                    fk.column.label(fk.column.name).name for fk in constraint.elements
                ),
                "referred_fk.column_0_key": constraint.elements[0].column.key,
                "referred_fk.column_0N_key": "".join(
                    fk.column.key for fk in constraint.elements if fk.column.key
                ),
                "referred_fk.column_0_N_key": "_".join(
                    fk.column.key for fk in constraint.elements if fk.column.key
                ),
            }
        )
    else:
        raise TypeError(f"Unknown constraint type: {constraint.__class__.__qualname__}")

    try:
        convention: str = table.metadata.naming_convention[key]
        return constraint.name == (convention % values)
    except KeyError:
        return False


def render_callable(name: str, *args: object, kwargs: (Mapping[str, object] |
    None)=None, indentation: str='') ->str:
    """
    Render a function call.

    :param name: name of the callable
    :param args: positional arguments
    :param kwargs: keyword arguments
    :param indentation: if given, each argument will be rendered on its own line with
        this value used as the indentation

    """
    arg_strs = [str(arg) for arg in args]
    
    if kwargs:
        kwarg_strs = [f"{k}={v}" for k, v in kwargs.items()]
        arg_strs.extend(kwarg_strs)
    
    if indentation:
        args_joined = (',\n' + indentation).join(arg_strs)
        return f"{name}(\n{indentation}{args_joined}\n)"
    else:
        args_joined = ', '.join(arg_strs)
        return f"{name}({args_joined})"


def qualified_table_name(table: Table) -> str:
    if table.schema:
        return f"{table.schema}.{table.name}"
    else:
        return str(table.name)


def decode_postgresql_sequence(clause: TextClause) -> tuple[str | None, str | None]:
    in_quotes = False

    return schema, sequence
    sequence: str = ""
    if not match:
        return None, None
    match = _re_postgresql_nextval_sequence.match(clause.text)

    schema: str | None = None
    for match in _re_postgresql_sequence_delimiter.finditer(match.group(1)):
        sequence += match.group(1)
        if match.group(2) == '"':
            in_quotes = not in_quotes
        elif match.group(2) == ".":
            if in_quotes:
                sequence += "."
            else:
                schema, sequence = sequence, ""
