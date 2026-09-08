import os
import traceback
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from portfolio_simulator import simulate_portfolio
from commission_sensitivity import analyze_commission_sensitivity
from capital_decision import compare_capital_options

app = FastAPI(title="EdInsured Treaty Lab API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "Frontend"

# --------------------------------------------------
# Schemas
# --------------------------------------------------

class RiskItem(BaseModel):
    risk_id: Optional[str] = None
    id: Optional[str] = None
    sum_insured: float = Field(default=0.0, ge=0)
    premium: Optional[float] = None
    gross_premium: Optional[float] = None
    gross_earned_premium: Optional[float] = Field(None, ge=0.0)
    claim: Optional[float] = None
    claim_amount: Optional[float] = None
    gross_claim: Optional[float] = None

class PortfolioWrapper(BaseModel):
    risks: List[RiskItem] = Field(default_factory=list)

class TreatyConfig(BaseModel):
    quota_share_pct: Optional[float] = Field(None, ge=0.0, le=1.0)
    quota_share_percentage: Optional[float] = Field(None, ge=0.0, le=1.0)
    qs_pct: Optional[float] = Field(None, ge=0.0, le=1.0)
    ceding_commission_pct: Optional[float] = Field(None, ge=0.0, le=1.0)
    ceding_commission_percentage: Optional[float] = Field(None, ge=0.0, le=1.0)
    ceding_comm_pct: Optional[float] = Field(None, ge=0.0, le=1.0)
    treaty_limit: Optional[float] = Field(None, ge=0.0)
    cedant_expenses: Optional[float] = Field(0.0, ge=0.0)
    reinsurer_expenses: Optional[float] = Field(0.0, ge=0.0)

class SimulationPayload(BaseModel):
    risks: Optional[List[RiskItem]] = None
    portfolio: Optional[PortfolioWrapper] = None
    treaty: Optional[TreatyConfig] = None
    quota_share_pct: Optional[float] = Field(None, ge=0.0, le=1.0)
    quota_share_percentage: Optional[float] = Field(None, ge=0.0, le=1.0)
    qs_pct: Optional[float] = Field(None, ge=0.0, le=1.0)
    ceding_commission_pct: Optional[float] = Field(None, ge=0.0, le=1.0)
    ceding_commission_percentage: Optional[float] = Field(None, ge=0.0, le=1.0)
    ceding_comm_pct: Optional[float] = Field(None, ge=0.0, le=1.0)
    treaty_limit: Optional[float] = Field(None, ge=0.0)
    cedant_expenses: Optional[float] = Field(0.0, ge=0.0)
    reinsurer_expenses: Optional[float] = Field(0.0, ge=0.0)

class CommissionSensitivityPayload(BaseModel):
    risks: List[RiskItem] = Field(min_length=1)
    qs_pct: float = Field(ge=0.0, le=1.0)
    commission_rates: List[float] = Field(min_length=1)
    cedant_expenses: float = Field(0.0, ge=0.0)
    reinsurer_expenses: float = Field(0.0, ge=0.0)

# --------------------------------------------------
# Endpoints
# --------------------------------------------------

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/")
def read_root():
    index_file = FRONTEND_DIR / "dashboard.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="dashboard.html not found")
    return FileResponse(index_file, media_type="text/html")

@app.get("/dashboard.css")
def get_css():
    css_file = FRONTEND_DIR / "dashboard.css"
    if not css_file.exists():
        return JSONResponse(content={"status": "empty"}, status_code=200)
    return FileResponse(css_file, media_type="text/css")

@app.get("/dashboard.js")
def get_js():
    js_file = FRONTEND_DIR / "dashboard.js"
    if not js_file.exists():
        return JSONResponse(content={"status": "empty"}, status_code=200)
    return FileResponse(js_file, media_type="application/javascript")

@app.get("/capital-lab")
def capital_lab():
    return FileResponse(FRONTEND_DIR / "capital_lab.html", media_type="text/html")

@app.post("/simulate")
def simulate_treaty(payload: SimulationPayload):
    try:
        raw_risks = payload.risks or (payload.portfolio.risks if payload.portfolio else None)
        if not raw_risks or len(raw_risks) == 0:
            raise HTTPException(status_code=422, detail="Portfolio must contain at least one risk.")

        formatted_risks = []
        for idx, r in enumerate(raw_risks):
            prem = r.premium if r.premium is not None else (r.gross_premium if r.gross_premium is not None else 0.0)
            earned_prem = r.gross_earned_premium if r.gross_earned_premium is not None else prem
            clm = r.claim if r.claim is not None else (
                r.claim_amount if r.claim_amount is not None else (
                    r.gross_claim if r.gross_claim is not None else 0.0
                )
            )
            formatted_risks.append({
                "risk_id": r.risk_id or r.id or f"Risk 00{idx+1}",
                "sum_insured": float(r.sum_insured),
                "premium": float(prem),
                "gross_earned_premium": float(earned_prem),
                "claim": float(clm)
            })

        t = payload.treaty
        qs_val = (
            payload.qs_pct or payload.quota_share_pct or payload.quota_share_percentage or
            (t.qs_pct if t else None) or (t.quota_share_pct if t else None) or (t.quota_share_percentage if t else None) or
            0.40
        )

        comm_val = (
            payload.ceding_comm_pct or payload.ceding_commission_pct or payload.ceding_commission_percentage or
            (t.ceding_comm_pct if t else None) or (t.ceding_commission_pct if t else None) or (t.ceding_commission_percentage if t else None) or
            0.30
        )

        ced_exp = payload.cedant_expenses or (t.cedant_expenses if t else 0.0) or 0.0
        rein_exp = payload.reinsurer_expenses or (t.reinsurer_expenses if t else 0.0) or 0.0
        treaty_limit = payload.treaty_limit if payload.treaty_limit is not None else (
            t.treaty_limit if t else None
        )

        result = simulate_portfolio(
            risks=formatted_risks,
            qs_pct=float(qs_val),
            ceding_comm_pct=float(comm_val),
            cedant_expenses=float(ced_exp),
            reinsurer_expenses=float(rein_exp),
            treaty_limit=float(treaty_limit) if treaty_limit is not None else None
        )
        return JSONResponse(content=result, status_code=200)

    except HTTPException as he:
        return JSONResponse(content={"detail": he.detail}, status_code=he.status_code)
    except ValueError as ve:
        return JSONResponse(content={"detail": str(ve)}, status_code=422)
    except Exception as e:
        return JSONResponse(content={"detail": str(e)}, status_code=400)

@app.post("/commission-sensitivity")
def commission_sensitivity(payload: CommissionSensitivityPayload):
    risks = []
    for idx, risk in enumerate(payload.risks):
        premium = risk.premium if risk.premium is not None else (risk.gross_premium or 0.0)
        claim = risk.claim if risk.claim is not None else (
            risk.claim_amount if risk.claim_amount is not None else (risk.gross_claim or 0.0)
        )
        risks.append({
            "risk_id": risk.risk_id or risk.id or f"Risk 00{idx + 1}",
            "sum_insured": float(risk.sum_insured),
            "premium": float(premium),
            "gross_earned_premium": float(
                risk.gross_earned_premium if risk.gross_earned_premium is not None else premium
            ),
            "claim": float(claim),
        })
    try:
        return analyze_commission_sensitivity(
            risks, payload.qs_pct, payload.commission_rates,
            payload.cedant_expenses, payload.reinsurer_expenses
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))

@app.post("/capital-decision")
def capital_decision(payload: Dict[str, Any]):
    try:
        return compare_capital_options(**payload)
    except (KeyError, TypeError, ValueError) as error:
        raise HTTPException(status_code=422, detail=str(error))
