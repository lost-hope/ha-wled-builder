"""FastAPI app: serves the frontend and the build API.

Runs behind Home Assistant's Ingress proxy, so every route here is
reached through a dynamically-assigned prefix — the frontend only ever
uses paths relative to the current page/request, never absolute ones.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import builder, catalog

FRONTEND_DIR = Path(os.environ.get("FRONTEND_DIR", "/opt/frontend"))

app = FastAPI(title="WLED Firmware Builder")


class BuildRequest(BaseModel):
    board: str
    usermods: list[str] = []
    pins: dict[str, str] = {}
    color_order: Optional[str] = None
    feature_flags: list[str] = []
    network: dict[str, str] = {}
    extra_flags: str = ""


@app.get("/api/schema")
async def get_schema() -> dict:
    return catalog.get_schema()


@app.post("/api/build")
async def post_build(req: BuildRequest) -> dict:
    pins = dict(req.pins)
    if req.color_order:
        pins["color_order"] = f"COL_ORDER_{req.color_order}"

    try:
        job_id = await builder.start_build(
            req.board, req.usermods, pins, req.feature_flags, req.network, req.extra_flags
        )
    except RuntimeError as err:
        raise HTTPException(status_code=409, detail=str(err)) from err
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err

    return {"job_id": job_id}


@app.get("/api/build/{job_id}")
async def get_build_status(job_id: str, since: int = 0) -> dict:
    job = builder.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Unknown job")

    return {
        "status": job.status,
        "error": job.error,
        "log": job.log_lines[since:],
        "since": len(job.log_lines),
    }


@app.get("/api/build/{job_id}/manifest")
async def get_manifest(job_id: str) -> JSONResponse:
    job = builder.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Unknown job")
    try:
        manifest = builder.build_manifest(job)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err
    return JSONResponse(manifest)


@app.get("/api/build/{job_id}/files/{name}")
async def get_build_file(job_id: str, name: str) -> FileResponse:
    job = builder.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Unknown job")
    files = builder.list_output_files(job)
    if name not in files:
        raise HTTPException(status_code=404, detail="Unknown file")
    return FileResponse(files[name], media_type="application/octet-stream")


app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
