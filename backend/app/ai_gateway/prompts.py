"""Prompt loader: Markdown files with a YAML header, a '# System' and a '# User' section."""

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"
PLACEHOLDER_RE = re.compile(r"\{\{\s*(\w+)\s*\}\}")


@dataclass
class Prompt:
    """A rendered prompt ready for a provider."""

    name: str
    version: int
    tier: str
    system: str
    user: str


# Pick the highest version file for a name like "advisor/extract_need".
def find_prompt_file(prompt_name: str) -> Path:
    """Return prompts/<name>.v<highest>.md."""
    folder, _, base = prompt_name.rpartition("/")
    candidates = sorted((PROMPTS_DIR / folder).glob(f"{base}.v*.md"))
    if not candidates:
        raise FileNotFoundError(f"No prompt file for {prompt_name}")
    return max(candidates, key=lambda path: int(path.stem.rsplit(".v", 1)[1]))


# Replace {{variable}} markers with the given (already masked) text.
def fill(text: str, variables: dict) -> str:
    """Substitute every placeholder from variables."""
    return PLACEHOLDER_RE.sub(lambda m: str(variables.get(m.group(1), "")), text)


# Read the file, split header and sections, and fill in the variables.
def load_prompt(prompt_name: str, variables: dict) -> Prompt:
    """Load and render one prompt."""
    raw = find_prompt_file(prompt_name).read_text(encoding="utf-8")
    _, header, body = raw.split("---", 2)
    meta = yaml.safe_load(header)
    system_part, _, user_part = body.partition("# User")
    system = system_part.replace("# System", "", 1).strip()
    return Prompt(
        name=meta["name"],
        version=int(meta["version"]),
        tier=meta["tier"],
        system=fill(system, variables),
        user=fill(user_part.strip(), variables),
    )
