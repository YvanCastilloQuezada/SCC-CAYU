"""
Generador de Software Bill of Materials (SBOM) para SCC-CAYU.
Genera un reporte de dependencias en formato SPDX o CycloneDX.
"""
import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime

def generate_sbom_spdx(output_file: str = "sbom/scc-cayu-spdx.json"):
    """
    Genera SBOM en formato SPDX usando syft (si está disponible).
    Si syft no está disponible, genera un SBOM básico manual.
    """
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Intentar usar syft
    try:
        result = subprocess.run(
            ["syft", "packages", "dir:.", "-o", "spdx-json"],
            capture_output=True,
            text=True,
            timeout=60
        )
        if result.returncode == 0:
            with open(output_path, 'w') as f:
                f.write(result.stdout)
            print(f"✅ SBOM generado con syft: {output_file}")
            return True
    except (subprocess.TimeoutExpired, FileNotFoundError):
        print("⚠️  syft no disponible, generando SBOM básico...")
    
    # Fallback: SBOM básico manual
    sbom = {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": "SCC-CAYU",
        "documentNamespace": f"https://github.com/YvanCastilloQuezada/SCC-CAYU-{datetime.now().strftime('%Y%m%d')}",
        "creationInfo": {
            "created": datetime.now().isoformat(),
            "creators": ["Tool: SCC-CAYU-SBOM-Generator-1.0"]
        },
        "packages": [
            {
                "SPDXID": "SPDXRef-Package-opc-agents",
                "name": "opc_agents",
                "versionInfo": "1.0.0",
                "downloadLocation": "NOASSERTION",
                "filesAnalyzed": False
            },
            {
                "SPDXID": "SPDXRef-Package-scc-governance",
                "name": "scc_governance",
                "versionInfo": "1.0.0",
                "downloadLocation": "NOASSERTION",
                "filesAnalyzed": False
            }
        ],
        "relationships": []
    }
    
    with open(output_path, 'w') as f:
        json.dump(sbom, f, indent=2)
    
    print(f"✅ SBOM básico generado: {output_file}")
    return True

def generate_sbom_cyclonedx(output_file: str = "sbom/scc-cayu-cyclonedx.json"):
    """Genera SBOM en formato CycloneDX."""
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    sbom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.4",
        "version": 1,
        "metadata": {
            "timestamp": datetime.now().isoformat(),
            "tools": [{"vendor": "SCC-CAYU", "name": "SBOM-Generator", "version": "1.0"}],
            "component": {
                "type": "application",
                "name": "SCC-CAYU",
                "version": "1.0.0"
            }
        },
        "components": [
            {
                "type": "library",
                "name": "opc_agents",
                "version": "1.0.0",
                "purl": "pkg:pypi/opc-agents@1.0.0"
            },
            {
                "type": "library",
                "name": "scc_governance",
                "version": "1.0.0",
                "purl": "pkg:pypi/scc-governance@1.0.0"
            }
        ]
    }
    
    with open(output_path, 'w') as f:
        json.dump(sbom, f, indent=2)
    
    print(f"✅ SBOM CycloneDX generado: {output_file}")
    return True

if __name__ == "__main__":
    print("🔍 Generando SBOM para SCC-CAYU...\n")
    generate_sbom_spdx()
    generate_sbom_cyclonedx()
    print("\n🎉 SBOMs generados exitosamente.")
