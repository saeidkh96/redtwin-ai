from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from redtwin import __version__
from redtwin.events import EventStore, capability_document
from redtwin.insights import InsightService
from redtwin.runtime import TwinRuntime
from redtwin.scenarios import ScenarioEngine

app = FastAPI(title="RedTwin AI", version=__version__, description="Smart Factory Digital Twin")
runtime = TwinRuntime()
scenarios = ScenarioEngine()
insights = InsightService()
events = EventStore()


class TickRequest(BaseModel):
    steps: int = Field(default=1, ge=1, le=100)


class ScenarioRequest(BaseModel):
    name: str
    machine_id: str


@app.get("/health")
def health() -> dict[str, object]:
    return {"status": "ok", "service": "redtwin-ai", "version": __version__}


@app.get("/v1/twin/state")
def state() -> dict[str, object]:
    return runtime.factory.snapshot()


@app.post("/v1/twin/tick")
def tick(request: TickRequest) -> dict[str, object]:
    result = runtime.tick(request.steps)
    events.publish("redtwin.tick.completed", {"factory_id": runtime.factory.id, "tick": runtime.factory.tick})
    return result


@app.post("/v1/scenarios/run")
def run_scenario(request: ScenarioRequest) -> dict[str, object]:
    try:
        result = scenarios.run(runtime, request.name, request.machine_id)
    except (KeyError, ValueError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    response = {"name": result.name, "target_machine": result.target_machine, "outcome": result.outcome, "state": result.state}
    events.publish("redtwin.scenario.completed", response)
    return response


@app.get("/v1/insights")
def get_insights() -> dict[str, object]:
    return {"factory_id": runtime.factory.id, "insights": insights.evaluate(runtime)}


@app.get("/v1/capabilities")
def capabilities() -> dict[str, object]:
    return capability_document()


@app.get("/v1/events")
def get_events() -> dict[str, object]:
    return {"events": events.recent()}


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def dashboard() -> str:
    return Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")
