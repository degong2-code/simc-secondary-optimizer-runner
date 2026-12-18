"""Optimized reader of the existing v217 dependency fingerprint contract."""
from __future__ import annotations
import ast,pathlib
from contextlib import contextmanager
from contextvars import ContextVar
import v217_stage_execution_engine as engine


_PREPARATION_IMPORTS=ContextVar("ssfindout_preparation_imports",default=None)


@contextmanager
def preparation_import_scope():
    """Reuse only parsed imports within one synchronous profile preview."""
    token=_PREPARATION_IMPORTS.set({})
    try:
        yield
    finally:
        _PREPARATION_IMPORTS.reset(token)


def reader_parsed_imports():
    """Standalone readers retain their own fresh memo."""
    memo=_PREPARATION_IMPORTS.get()
    return {} if memo is None else memo

def _import_statements(tree):
    # Imports are statements, never descendants of expressions/patterns.
    # Full ast.parse still validates new source bytes. Keep v217 unchanged:
    # its own code bytes are dependencies of installed source seals.
    containers=(ast.mod,ast.stmt,ast.excepthandler,ast.match_case)
    pending=[tree]
    while pending:
        node=pending.pop()
        if isinstance(node,(ast.Import,ast.ImportFrom)):
            yield node
            continue
        pending.extend(child for child in ast.iter_child_nodes(node)
                       if isinstance(child,containers))


def module_dependency_fingerprint(entry_paths, *, parsed_imports=None):
    """Same v217 contract. Optional caller-local memo stores only imports of exact bytes.

    Always read and hash every visited source and resolve imports again.
    No receipt, closure, generation, path or code SHA is cached across calls.
    """
    if parsed_imports is None:
        parsed_imports=_PREPARATION_IMPORTS.get()
    entries=[pathlib.Path(p).expanduser().resolve() for p in entry_paths]
    engine.need(bool(entries),"STAGE_CODE_ENTRY_REQUIRED")
    root=entries[0].parent
    engine.need(all(p.is_file() and not p.is_symlink() and p.parent==root for p in entries),
         "STAGE_CODE_ENTRY_INVALID")
    def local_module(name):
        if not name:return None
        if name.startswith("runner."):name=name[7:]
        parts=name.split(".")
        if any(not p.isidentifier() for p in parts):return None
        source=root.joinpath(*parts).with_suffix(".py")
        package=root.joinpath(*parts,"__init__.py")
        if source.is_file() and not source.is_symlink():return source.resolve()
        if package.is_file() and not package.is_symlink():return package.resolve()
        return None
    pending=list(entries);visited={}
    while pending:
        path=pending.pop()
        if path in visited:continue
        engine.need(path.is_file() and not path.is_symlink() and path.is_relative_to(root),
             "STAGE_CODE_DEPENDENCY_PATH_INVALID")
        raw=path.read_bytes()
        sha=engine.digest(raw)
        prior=None if parsed_imports is None else parsed_imports.get(path)
        if prior is not None and prior[0]==sha:
            imports=prior[1]
        else:
            try:tree=ast.parse(raw.decode("utf8"),filename=str(path))
            except (UnicodeDecodeError,SyntaxError) as exc:
                raise engine.StageExecutionBlocked("STAGE_CODE_DEPENDENCY_PARSE_FAILED:"+type(exc).__name__) from exc
            names=set()
            for node in _import_statements(tree):
                if isinstance(node,ast.Import):
                    names.update(alias.name for alias in node.names)
                elif isinstance(node,ast.ImportFrom) and node.level==0 and node.module:
                    names.add(node.module)
                    names.update(node.module+"."+alias.name for alias in node.names
                                 if alias.name!="*")
            imports=tuple(sorted(names))
            if parsed_imports is not None and (path in parsed_imports or
                    len(parsed_imports)<2*engine.MAX_CODE_MODULES):
                parsed_imports[path]=(sha,imports)
        visited[path]=sha
        engine.need(len(visited)<=engine.MAX_CODE_MODULES,"STAGE_CODE_DEPENDENCY_CLOSURE_TOO_LARGE")
        for name in sorted(imports):
            candidate=local_module(name)
            if candidate is not None and candidate not in visited:pending.append(candidate)
    files={p.relative_to(root).as_posix():v
           for p,v in sorted(visited.items(),key=lambda row:row[0].as_posix())}
    payload={"schema":engine.FINGERPRINT_SCHEMA,"files":files}
    return {**payload,"sha256":engine.digest(engine.canonical(payload).encode("utf8")),
            "module_count":len(files)}

