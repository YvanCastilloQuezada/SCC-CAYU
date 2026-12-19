import pytest
from opc_agents import AgentRegistry, select_specialists, build_opportunity_review_task

def test_catalog_counts():
 r=AgentRegistry(); assert len(r.ids())==61
 assert len(r.group("organizational_agents"))==16
 assert len(r.group("software_lifecycle_agents"))==23
 assert len(r.group("dynamic_specialists"))==22

def test_dynamic_selection():
 s=select_specialists("SaaS BIM y GIS para urbanismo con inteligencia artificial",max_specialists=5)
 assert {"domain.architecture_bim","domain.urbanism","domain.geospatial","domain.ai_ml"} <= set(s)
 assert len(s)<=5

def test_task_governance():
 t=build_opportunity_review_task("P1","SaaS BIM para arquitectura","R1")
 assert t["task_type"]=="scc.opportunity.review"
 assert t["governance"]["owner_retains_final_decision"] is True
 assert t["input"]["round_policy"]["max_rounds"]==2

def test_invalid_input():
 with pytest.raises(ValueError): build_opportunity_review_task("","idea","R1")
