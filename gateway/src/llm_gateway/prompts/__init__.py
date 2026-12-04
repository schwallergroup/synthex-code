"""Prompt texts. base/: the original's, copied byte for byte.
sets/: guidance for one kind of chemistry, added to the base prompts."""
from importlib.resources import files


def load(name: str) -> str:
    return files(__name__).joinpath("base", name).read_text(encoding="utf-8")
