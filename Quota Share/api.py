import os
import traceback
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from portfolio_simulator import simulate_portfolio
from commission_sensitivity import analyze_commission_sensitivity
from capital_decision import compare_capital_options
from request_helpers import first_given, treaty_field, build_risk_list, format_validation_errors

app = FastAPI(title="EdInsured Treaty Lab API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request, exc):
    # A clean 422 with a readable message. The value the user sent is not echoed
    # back, because values such as NaN cannot be written as JSON and would crash.
    return JSONResponse(
        status_code=422,
        content={"detail": format_validation_errors(exc.errors())}
    )


BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "Frontend"

# --------------------------------------------------
# Schemas
# --------------------------------------------------

class RiskItem(BaseModel):
    risk_id: Optional[str] = None
    id: Optional[str] = None
    sum_insured: float = Field(ge=0, allow_inf_nan=False)
    premium: Optional[float] = Field(None, ge=0.0, allow_inf_nan=False)
    gross_premium: Optional[float] = Field(None, ge=0.0, allow_inf_nan=False)
    gross_earned_premium: Optional[float] = Field(None, ge=0.0, allow_inf_nan=False)
    claim: Optional[float] = Field(None, ge=0.0, allow_inf_nan=False)
    claim_amount: Optional[float] = Field(None, ge=0.0, allow_inf_nan=False)
    gross_claim: Optional[float] = Field(None, ge=0.0, allow_inf_nan=False)

class PortfolioWrapper(BaseModel):
    risks: List[RiskItem] = Field(default_factory=list)

class TreatyConfig(BaseModel):
    quota_share_pct: Optional[float] = Field(None, ge=0.0, le=1.0)
    quota_share_percentage: Optional[float] = Field(None, ge=0.0, le=1.0)
    qs_pct: Optional[float] = Field(None, ge=0.0, le=1.0)
    ceding_commission_pct: Optional[float] = Field(None, ge=0.0, le=1.0)
    ceding_commission_percentage: Optional[float] = Field(None, ge=0.0, le=1.0)
    ceding_comm_pct: Optional[float] = Field(None, ge=0.0, le=1.0)
    treaty_limit: Optional[float] = Field(None, ge=0.0, allow_inf_nan=False)
    cedant_expenses: Optional[float] = Field(None, ge=0.0, allow_inf_nan=False)
    reinsurer_expenses: Optional[float] = Field(None, ge=0.0, allow_inf_nan=False)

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
    treaty_limit: Optional[float] = Field(None, ge=0.0, allow_inf_nan=False)
    cedant_expenses: Optional[float] = Field(None, ge=0.0, allow_inf_nan=False)
    reinsurer_expenses: Optional[float] = Field(None, ge=0.0, allow_inf_nan=False)

class CommissionSensitivityPayload(BaseModel):
    risks: List[RiskItem] = Field(min_length=1)
    qs_pct: float = Field(ge=0.0, le=1.0)
    commission_rates: List[float] = Field(min_length=1)
    cedant_expenses: float = Field(0.0, ge=0.0, allow_inf_nan=False)
    reinsurer_expenses: float = Field(0.0, ge=0.0, allow_inf_nan=False)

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

        formatted_risks = build_risk_list(raw_risks)

        t = payload.treaty

        # first_given keeps a real 0 (0% is a valid entry). There are NO hidden
        # defaults: if the percentage is missing, the user is told so.
        qs_val = first_given(
            payload.qs_pct, payload.quota_share_pct, payload.quota_share_percentage,
            treaty_field(t, "qs_pct"), treaty_field(t, "quota_share_pct"),
            treaty_field(t, "quota_share_percentage")
        )
        comm_val = first_given(
            payload.ceding_comm_pct, payload.ceding_commission_pct,
            payload.ceding_commission_percentage,
            treaty_field(t, "ceding_comm_pct"), treaty_field(t, "ceding_commission_pct"),
            treaty_field(t, "ceding_commission_percentage")
        )
        if qs_val is None:
            raise HTTPException(status_code=422, detail="Quota Share percentage is required.")
        if comm_val is None:
            raise HTTPException(status_code=422, detail="Ceding commission percentage is required.")

        ced_exp = first_given(payload.cedant_expenses, treaty_field(t, "cedant_expenses"), 0.0)
        rein_exp = first_given(payload.reinsurer_expenses, treaty_field(t, "reinsurer_expenses"), 0.0)
        treaty_limit = first_given(payload.treaty_limit, treaty_field(t, "treaty_limit"))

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
    try:
        risks = build_risk_list(payload.risks)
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
