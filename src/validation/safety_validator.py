from sqlglot import exp


BLOCKED_NODES = {
    "insert",
    "update",
    "delete",
    "drop",
    "alter",
    "create",
    "truncate",
    "truncatetable",
    "merge",
    "command",
    "transaction",
    "commit",
    "rollback",
    "grant",
    "revoke",
    "copy",
    "execute",
    "set",
    "into",
    "lock",
    "loaddata"
}


ALLOWED_FUNCTIONS = {
    # Aggregate functions
    "COUNT",
    "SUM",
    "AVG",
    "MIN",
    "MAX",
    "STDDEV",
    "VARIANCE",
    "STRING_AGG",
    "GROUP_CONCAT",
    "DATE",
    "SPLIT_PART",

    # Type conversion
    "CAST",
    "TRY_CAST",

    # Mathematical functions
    "ROUND",
    "ABS",
    "CEIL",
    "FLOOR",
    "POWER",
    "POW",
    "SQRT",
    "MOD",

    # Conditional expressions
    "CASE",
    "IF",
    "COALESCE",
    "NULLIF",
    "GREATEST",
    "LEAST",

    # String functions
    "LOWER",
    "UPPER",
    "LENGTH",
    "TRIM",
    "LTRIM",
    "RTRIM",
    "SUBSTRING",
    "SUBSTR",
    "CONCAT",
    "REPLACE",
    "LEFT",
    "RIGHT",

    # Date and time functions
    "EXTRACT",
    "DATE_TRUNC",
    "TIMESTAMP_TRUNC",
    "YEAR",
    "MONTH",
    "DAY",
    "TO_CHAR",
    "TO_DATE",
    "TIME_TO_STR",
    "STR_TO_DATE",
    "CURRENT_DATE",
    "CURRENT_TIMESTAMP",

    # Window functions
    "ROW_NUMBER",
    "RANK",
    "DENSE_RANK",
    "LAG",
    "LEAD",
    "FIRST_VALUE",
    "LAST_VALUE",
    "NTILE"
}


ALLOWED_OPERATORS = (
    exp.And,
    exp.Or,
    exp.Not,
    exp.Exists
)


def validate_safety(expression):

    # STEP 1: Allow only SELECT-based queries

    allowed_roots = (
        exp.Select,
        exp.Union,
        exp.Intersect,
        exp.Except
    )

    if not isinstance(expression, allowed_roots):

        return False, "NON_SELECT_QUERY"

    # STEP 2: Detect prohibited operations

    for node in expression.walk():

        node_type = node.key.lower()

        if node_type in BLOCKED_NODES:

            return (
                False,
                f"PROHIBITED_OPERATION: {node_type}"
            )

    # STEP 3: Reject explicitly qualified functions

    for node in expression.find_all(exp.Dot):

        if isinstance(node.expression, exp.Func):

            return (
                False,
                "QUALIFIED_FUNCTION_NOT_ALLOWED"
            )

    # STEP 4: Validate functions

    for function in expression.find_all(exp.Func):

        # Logical operators are not unsafe functions

        if isinstance(function, ALLOWED_OPERATORS):

            continue

        if isinstance(function, exp.Anonymous):

            name = function.name.upper()

        else:

            name = function.sql_name().upper()

        if name not in ALLOWED_FUNCTIONS:

            return (
                False,
                f"FUNCTION_NOT_ALLOWED: {name}"
            )

    # STEP 5: All safety checks passed

    return True, None