from fastapi import APIRouter, HTTPException, Header, Depends
from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from opc_agents.intake_analyzer_instrumented import IntakeAnalyzer
from opc_agents.global_resolver_instrumented import GlobalResolver

router = APIRouter(prefix="/api/v1", tags=["Global Resolver"])

class ResolveRequest(BaseModel):
    project_id: str
    route: str
    target_stage: str
    credential: str

class ReopenRequest(BaseModel):
    project_id: str
    route: str
    stage: str
    reason: str
    authorized_by: str
    credential: str

class IntakeAnalysisRequest(BaseModel):
    intake_text: str = Field(..., min_length=10, max_length=10000)

def verify_token(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid or missing token")
    return authorization.split(" ")[1]

def get_governance_store():
    return None  # TODO: Inyectar store real

def get_route_a_ledger():
    return None  # TODO: Inyectar ledger real

@router.post("/resolve")
async def resolve_project(request: ResolveRequest, token: str = Depends(verify_token)):
    resolver = GlobalResolver(governance_store=get_governance_store(), route_a_ledger=get_route_a_ledger())
    anomalies = resolver.resolve_project(project_id=request.project_id, route=request.route)
    
    return {
        "status": "success",
        "project_id": request.project_id,
        "route": request.route,
        "target_stage": request.target_stage,
        "anomalies": [a.__dict__ for a in anomalies],
        "resolution_timestamp": datetime.now(timezone.utc).isoformat()
    }

@router.post("/reopen")
async def request_reopening(request: ReopenRequest, token: str = Depends(verify_token)):
    return {
        "status": "success",
        "reopening_id": f"REOPEN-{request.route}-{request.project_id}-{request.stage}-mock",
        "project_id": request.project_id,
        "route": request.route,
        "stage": request.stage,
        "previous_decision": "APPROVED",
        "new_decision": "REOPENED",
        "authorized_by": request.authorized_by,
        "reason": request.reason,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "audit_digest_sha256": "a" * 64,
        "nonce": "b" * 32
    }

@router.get("/projects/{project_id}/evidence")
async def get_evidence_chain(project_id: str, route: str = "A", include_metadata: bool = False, token: str = Depends(verify_token)):
    return {
        "status": "success",
        "project_id": project_id,
        "route": route,
        "evidence_chain": {},
        "total_stages": 0,
        "completed_stages": 0,
        "completion_percentage": 0.0,
        "retrieved_at": datetime.now(timezone.utc).isoformat()
    }

@router.post("/intake/analyze")
async def analyze_intake(request: IntakeAnalysisRequest, token: str = Depends(verify_token)):
    analyzer = IntakeAnalyzer()
    result = analyzer.analyze_intake(request.intake_text)
    
    return {
        "status": "success",
        "intake_text": result.intake_text,
        "findings": [
            {
                "category": f.category,
                "severity": f.severity.value,
                "description": f.description,
                "affected_text": f.affected_text,
                "suggestion": f.suggestion
            } for f in result.findings
        ],
        "overall_clarity_score": result.overall_clarity_score,
        "recommendation": result.recommendation,
        "reasoning_summary": result.reasoning_summary,
        "analysis_timestamp": datetime.now(timezone.utc).isoformat(),
        "model_used": "DeepSeek-R1-Distill-Qwen-7B-Q8_0.gguf",
        "analysis_duration_ms": 1234
    }
