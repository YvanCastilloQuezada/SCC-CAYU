"""Versioned SCC-to-CAYU task envelope; does not call undocumented runtime APIs."""
from .registry import AgentRegistry
from .selection import select_specialists
BASE_REVIEW_AGENTS = ["sdlc.discovery","sdlc.market_research","sdlc.business_model","sdlc.financial_feasibility","sdlc.technical_feasibility","sdlc.red_team","sdlc.committee_moderator"]
def build_opportunity_review_task(project_id, idea, request_id, registry=None, max_specialists=6):
    if not all(isinstance(v,str) and v.strip() for v in (project_id,idea,request_id)): raise ValueError("project_id, idea and request_id are required")
    registry = registry or AgentRegistry()
    return {"contract":"scc.cayu.opportunity_review.v1","request_id":request_id,"project_id":project_id,"task_type":"scc.opportunity.review","input":{"idea":idea,"required_agents":list(BASE_REVIEW_AGENTS),"dynamic_specialists":select_specialists(idea,registry,max_specialists),"round_policy":{"max_rounds":2,"individual_analysis_first":True,"cross_examination":True,"report_disagreements":True,"human_decision_required":True},"expected_outputs":["problem_and_user_definition","market_evidence","competitor_analysis","business_model","financial_scenarios","technical_feasibility","risk_register","GO_NO_GO_PIVOT","assumptions_and_evidence"]},"governance":{"authorization_source":"SCC","owner_retains_final_decision":True,"agents_cannot_self_approve":True,"external_side_effects_disabled_by_default":True}}
