"""
dmfr.query.api
--------------
FastAPI Query API for the DMFR edge gateway.
Implements all endpoints from docs/dmfr/query-api.md.
"""
from __future__ import annotations
import logging
from typing import Any
from dmf.models import DecisionUnit, SourceType
from dmfr.core.interfaces import DecisionEngine

logger = logging.getLogger("dmfr.query")


def build_app(engine: DecisionEngine) -> Any:
    try:
        from fastapi import FastAPI, HTTPException
    except ImportError:
        raise ImportError("pip install fastapi uvicorn")

    app = FastAPI(title="DMFR Query API", version="0.1.0")

    @app.get("/decisions")
    async def list_decisions():
        return [_summary(o) for o in engine.list_objects()]

    @app.get("/decisions/{du_id}")
    async def get_decision(du_id: str):
        obj = engine.get_object(du_id)
        if not obj:
            raise HTTPException(404, detail=f"'{du_id}' not found")
        return _detail(obj)

    @app.get("/decisions/{du_id}/verdicts/latest")
    async def latest_verdict(du_id: str):
        obj = engine.get_object(du_id)
        if not obj:
            raise HTTPException(404)
        if not obj.last_verdict:
            raise HTTPException(404, detail="No verdicts yet")
        return obj.last_verdict.model_dump()

    @app.get("/decisions/{du_id}/health")
    async def health(du_id: str, window: str = "P7D"):
        from dmft.audit.store import AuditStore
        return AuditStore().health(decision_id=du_id, window=window).to_dict()

    @app.post("/decisions/{du_id}/resolve")
    async def resolve(du_id: str, context: dict[str, Any]):
        obj = engine.get_object(du_id)
        if not obj:
            raise HTTPException(404)
        from dmft.resolve.resolver import ResolutionError, Resolver
        try:
            return Resolver().resolve(obj.du, context).model_dump()
        except ResolutionError as exc:
            raise HTTPException(422, detail=str(exc))

    @app.get("/graph")
    async def graph():
        objects  = engine.list_objects()
        all_ids  = {o.du.id for o in objects}
        nodes    = [{"id": o.du.id, "name": o.du.name,
                     "version": o.du.version, "state": o.state} for o in objects]
        edges    = []
        for obj in objects:
            for inp in obj.du.inputs:
                if inp.source_type == SourceType.DECISION_VERDICT and inp.source_ref in all_ids:
                    edges.append({"from": inp.source_ref, "to": obj.du.id,
                                  "via": "DECISION_VERDICT"})
        return {"nodes": nodes, "edges": edges}

    @app.get("/health")
    async def runtime_health():
        objects = engine.list_objects()
        return {"status": "ok", "loaded": len(objects),
                "active": sum(1 for o in objects if o.state == "ACTIVE")}

    return app


def _summary(obj: Any) -> dict:
    du = obj.du
    return {"id": du.id, "name": du.name, "version": du.version,
            "state": obj.state, "domain": du.domain.value,
            "activation_count": obj.activation_count, "tags": du.tags}


def _detail(obj: Any) -> dict:
    d = _summary(obj)
    du: DecisionUnit = obj.du
    d.update({
        "description":       du.description,
        "criteria_count":    len(du.criteria),
        "escalation_target": (du.escalation.escalation_target.value
                              if du.escalation.escalation_target else None),
        "ttl":               du.ttl,
        "last_verdict":      obj.last_verdict.model_dump() if obj.last_verdict else None,
    })
    return d
