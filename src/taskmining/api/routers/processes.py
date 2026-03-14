from __future__ import annotations

import time

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from taskmining.api.deps import get_db
from taskmining.api.schemas import DiscoverRequestIn, ProcessModelOut
from taskmining.db.models import ProcessModel
from taskmining.discovery.conformance import check_conformance
from taskmining.discovery.dfg import discover_dfg
from taskmining.discovery.event_log import episodes_to_event_log
from taskmining.discovery.miners import (
    deserialize_petri_net,
    discover_process,
    serialize_petri_net,
)
from taskmining.discovery.render import render_dfg_svg, render_petri_net_svg
from taskmining.discovery.variants import get_variants

router = APIRouter(prefix="/api/processes", tags=["processes"])


@router.get("", response_model=list[ProcessModelOut])
def list_process_models(db: Session = Depends(get_db)):
    return db.query(ProcessModel).order_by(ProcessModel.created_at.desc()).all()


@router.get("/{model_id}", response_model=ProcessModelOut)
def get_process_model(model_id: int, db: Session = Depends(get_db)):
    model = db.get(ProcessModel, model_id)
    if not model:
        raise HTTPException(status_code=404, detail="Process model not found")
    return model


@router.get("/{model_id}/svg")
def get_process_svg(model_id: int, db: Session = Depends(get_db)):
    model = db.get(ProcessModel, model_id)
    if not model or not model.svg_data:
        raise HTTPException(status_code=404, detail="SVG not available")
    return Response(content=model.svg_data, media_type="image/svg+xml")


@router.post("/discover", response_model=ProcessModelOut)
def discover(req: DiscoverRequestIn, db: Session = Depends(get_db)):
    event_log = episodes_to_event_log(
        db,
        episode_ids=req.episode_ids,
        cluster_label=req.cluster_label,
        abstraction=req.abstraction,
    )
    if event_log.empty:
        raise HTTPException(status_code=400, detail="No events found for the given parameters")

    result = discover_process(event_log, req.miner_type)
    if not result:
        raise HTTPException(status_code=500, detail="Process discovery failed")

    net, im, fm = result
    svg = render_petri_net_svg(net, im, fm)

    model = ProcessModel(
        name=req.name,
        miner_type=req.miner_type,
        svg_data=svg,
        petri_net=serialize_petri_net(net, im, fm),
        created_at=time.time(),
    )
    db.add(model)
    db.commit()
    db.refresh(model)
    return model


@router.get("/{model_id}/variants")
def get_model_variants(model_id: int, db: Session = Depends(get_db)):
    model = db.get(ProcessModel, model_id)
    if not model:
        raise HTTPException(status_code=404, detail="Process model not found")

    event_log = episodes_to_event_log(db)
    variants = get_variants(event_log)
    return {"variants": variants or []}


@router.get("/{model_id}/conformance")
def get_model_conformance(model_id: int, db: Session = Depends(get_db)):
    model = db.get(ProcessModel, model_id)
    if not model or not model.petri_net:
        raise HTTPException(status_code=404, detail="Process model not found")

    net, im, fm = deserialize_petri_net(model.petri_net)
    event_log = episodes_to_event_log(db)
    result = check_conformance(event_log, net, im, fm)
    if not result:
        raise HTTPException(status_code=500, detail="Conformance check failed")
    return result


@router.post("/dfg")
def get_dfg_data(
    cluster_label: str | None = None,
    abstraction: str = "application",
    db: Session = Depends(get_db),
):
    event_log = episodes_to_event_log(db, cluster_label=cluster_label, abstraction=abstraction)
    if event_log.empty:
        raise HTTPException(status_code=400, detail="No events found")

    dfg_data = discover_dfg(event_log)
    svg = render_dfg_svg(event_log)
    return {"dfg": dfg_data, "svg": svg}
