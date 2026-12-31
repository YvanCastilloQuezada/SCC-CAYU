"""
Registro y Versionado de Prompts para SCC-CAYU.
Trata los prompts como código, permitiendo auditoría y rollback.
"""
import yaml
import json
from pathlib import Path
from typing import Optional
from dataclasses import dataclass

@dataclass
class PromptVersion:
    version: str
    prompt_text: str
    config: dict
    metadata: dict

class PromptRegistry:
    def __init__(self, prompts_dir: str = "prompts"):
        self.prompts_dir = Path(prompts_dir)
    
    def get_prompt(self, prompt_name: str, version: Optional[str] = None) -> PromptVersion:
        """Obtiene una versión específica de un prompt. Si no se especifica, usa 'current'."""
        target_dir = self.prompts_dir / prompt_name
        
        if version:
            version_dir = target_dir / version
        else:
            version_dir = target_dir / "current"
            if version_dir.is_symlink():
                version_dir = version_dir.resolve()
        
        if not version_dir.exists():
            raise FileNotFoundError(f"Prompt version not found: {version_dir}")
        
        # Leer texto del prompt
        prompt_file = version_dir / "prompt.txt"
        with open(prompt_file, 'r', encoding='utf-8') as f:
            prompt_text = f.read()
        
        # Leer configuración
        config_file = version_dir / "config.yaml"
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        return PromptVersion(
            version=config.get("version", "unknown"),
            prompt_text=prompt_text,
            config=config,
            metadata={"path": str(version_dir)}
        )
    
    def list_versions(self, prompt_name: str) -> list:
        """Lista todas las versiones disponibles de un prompt."""
        target_dir = self.prompts_dir / prompt_name
        if not target_dir.exists():
            return []
        return [d.name for d in target_dir.iterdir() if d.is_dir() and d.name != "current"]
