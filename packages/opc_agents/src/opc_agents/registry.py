"""Read-only catalog. Definitions do not grant permissions or start agents."""
import json
from pathlib import Path


class AgentRegistry:
    def __init__(self, catalog_path=None):
        path = Path(catalog_path) if catalog_path else Path(__file__).parents[2] / "catalog.json"
        self.data = json.loads(path.read_text(encoding="utf-8"))
        self.specialist_keywords = {row[0]: tuple(row[2]) for row in self.data["dynamic_specialists"]}
        self._ids = {
            row[0]
            for group in ("organizational_agents", "software_lifecycle_agents")
            for row in self.data[group]
        }
        self._ids.update(self.specialist_keywords)

    @property
    def version(self):
        return self.data["version"]

    def ids(self):
        return set(self._ids)

    def group(self, name):
        if name not in {"organizational_agents", "software_lifecycle_agents", "dynamic_specialists"}:
            raise KeyError(name)
        return list(self.data[name])
