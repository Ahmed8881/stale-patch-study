"""Extract function/class definitions and call sites from Python code."""
import ast
import re

CALL = re.compile(r"\b([A-Za-z_]\w*)\s*\(")


def definitions(source):
    """Map qualified name (e.g. 'Session.request') to its signature string. Unparsable code gives {}."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return {}
    defs = {}

    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = prefix + child.name
                defs[name] = ast.unparse(child.args)
                walk(child, name + ".")
            elif isinstance(child, ast.ClassDef):
                name = prefix + child.name
                defs[name] = "class"
                walk(child, name + ".")

    walk(tree, "")
    return defs


def broken_interfaces(old_src, new_src):
    """Qualified names that were removed, or whose signature changed, between two versions of a file."""
    old, new = definitions(old_src), definitions(new_src)
    return {n for n, sig in old.items() if n not in new or new[n] != sig}


def calls(lines):
    """Unqualified names called in the given lines of code."""
    return {m.group(1) for line in lines for m in CALL.finditer(line)}


def short(qualified):
    return qualified.rsplit(".", 1)[-1]
