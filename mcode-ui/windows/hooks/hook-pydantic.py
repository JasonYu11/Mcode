"""Pydantic v2 compatible PyInstaller hook."""

from PyInstaller.utils.hooks import collect_submodules, is_module_satisfies

hiddenimports = collect_submodules("pydantic")

if is_module_satisfies("pydantic >= 2.0"):
    hiddenimports += collect_submodules("pydantic_core")
