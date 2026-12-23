"""Deliberately small Python subset for the three controlled repair contracts.

This reduces the attack surface; it is not a sandbox for arbitrary Python.
Rejecting unsupported code is preferable to executing a broader language.
"""
import ast

SIGNATURES = {'mean': ['values'], 'slug': ['text'], 'chunks': ['values', 'size']}
ALLOWED_METHODS = ('join', 'lower', 'replace', 'split')
ALLOWED_BUILTINS = ('ValueError', 'len', 'range', 'sum')
NODES = (ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.If,
         ast.Raise, ast.Expr, ast.Constant, ast.Name, ast.Load, ast.Store,
         ast.Call, ast.Attribute, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare,
         ast.IfExp, ast.List, ast.Tuple, ast.ListComp, ast.comprehension,
         ast.Subscript, ast.Slice, ast.Add, ast.Sub, ast.Mult, ast.Div,
         ast.Mod, ast.Not, ast.USub, ast.UAdd, ast.And, ast.Or,
         ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE)

def validate_source(source):
    tree = ast.parse(source)
    if len(list(ast.walk(tree))) > 400:
        raise ValueError('Source exceeds the controlled-language complexity limit')
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        raise ValueError('Only one controlled repair function is allowed')
    function = tree.body[0]
    args = function.args
    if (function.name not in SIGNATURES or [a.arg for a in args.args] != SIGNATURES[function.name]
        or args.posonlyargs or args.kwonlyargs or args.defaults or args.kw_defaults
        or args.vararg or args.kwarg or function.decorator_list or function.returns
        or getattr(function, 'type_params', [])):
        raise ValueError('Unsupported function signature')
    for node in ast.walk(tree):
        if not isinstance(node, NODES):
            raise ValueError('Unsupported controlled-language operation: '+type(node).__name__)
        if isinstance(node, ast.FunctionDef) and node is not function:
            raise ValueError('Nested functions are disabled')
        if isinstance(node, ast.arg) and node.annotation:
            raise ValueError('Annotations are disabled')
        if isinstance(node, ast.Name) and node.id not in {'values','text','size','i',*ALLOWED_BUILTINS}:
            raise ValueError('Unsupported name: '+node.id)
        if isinstance(node, ast.Attribute) and node.attr not in ALLOWED_METHODS:
            raise ValueError('Attribute access is restricted')
        if isinstance(node, ast.Call):
            if node.keywords or not isinstance(node.func, (ast.Name, ast.Attribute)):
                raise ValueError('Unsupported call')
            if isinstance(node.func, ast.Name) and node.func.id not in ALLOWED_BUILTINS:
                raise ValueError('Only approved builtins may be called')
        if isinstance(node, ast.comprehension):
            if node.is_async or not isinstance(node.target, ast.Name) or node.target.id != 'i':
                raise ValueError('Only the bounded chunk comprehension is allowed')
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (str, bytes)) and len(node.value) > 512:
                raise ValueError('Constant too large')
            if isinstance(node.value, (int, float)) and abs(node.value) > 10000:
                raise ValueError('Numeric constant too large')
    return tree
