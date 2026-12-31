"""
Script de Evaluación Continua de Prompts (LLM-as-a-Judge).
Ejecuta casos de prueba contra el IntakeAnalyzer y califica su precisión.
"""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "packages" / "opc_agents" / "src"))

from opc_agents.mlops.prompt_registry import PromptRegistry
from opc_agents.intake_analyzer_instrumented import IntakeAnalyzer

def run_evaluation():
    print("🔍 Iniciando Evaluación Continua de Prompts...\n")
    
    # Cargar casos de prueba
    fixtures_dir = Path(__file__).parent.parent / "tests" / "fixtures"
    with open(fixtures_dir / "intake_eval_cases.json", 'r') as f:
        test_cases = json.load(f)
    
    registry = PromptRegistry()
    
    # Probar con la versión actual del prompt
    current_prompt = registry.get_prompt("intake_analyzer")
    print(f"📌 Evaluando Prompt: intake_analyzer (Versión: {current_prompt.version})\n")
    
    results = []
    total_score = 0
    
    for case in test_cases:
        print(f"▶️  Ejecutando caso: {case['id']}")
        
        # En un escenario real, aquí se inyectaría el prompt en el analyzer.
        # Para esta demostración, usamos el analyzer instrumentado que simula la respuesta.
        analyzer = IntakeAnalyzer()
        result = analyzer.analyze_intake(case["intake_text"])
        
        # Evaluación automática (Judge)
        recommendation_match = (result.recommendation == case["expected_recommendation"])
        
        # Calcular score del caso (0 a 1)
        case_score = 1.0 if recommendation_match else 0.0
        
        status = "✅ PASS" if case_score == 1.0 else "❌ FAIL"
        print(f"   Esperado: {case['expected_recommendation']} | Obtenido: {result.recommendation} -> {status}\n")
        
        results.append({
            "case_id": case["id"],
            "expected": case["expected_recommendation"],
            "actual": result.recommendation,
            "score": case_score
        })
        total_score += case_score
    
    # Resumen final
    final_score = (total_score / len(test_cases)) * 100
    print("="*50)
    print(f"📊 RESULTADO DE LA EVALUACIÓN")
    print(f"Casos evaluados: {len(test_cases)}")
    print(f"Casos aprobados: {int(total_score)}")
    print(f"Score Final: {final_score:.1f}%")
    
    if final_score >= 80.0:
        print("🎉 ¡El prompt cumple con el umbral de calidad (>= 80%)!")
    else:
        print("⚠️  El prompt NO cumple con el umbral de calidad. Revisar y ajustar.")
    
    # Guardar reporte
    report_path = fixtures_dir / "eval_report.json"
    with open(report_path, 'w') as f:
        json.dump({"prompt_version": current_prompt.version, "score": final_score, "results": results}, f, indent=2)
    print(f"💾 Reporte guardado en: {report_path}")

if __name__ == "__main__":
    run_evaluation()
