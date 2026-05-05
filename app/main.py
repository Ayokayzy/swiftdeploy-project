import os
import time
import random
import asyncio
from datetime import datetime, timezone
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

MODE        = os.getenv("MODE", "stable")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
APP_PORT    = int(os.getenv("APP_PORT", "3000"))

START_TIME = time.time()

chaos_state = {
    "mode": None,
    "duration": 0,
    "rate": 0.0,
}

app = FastAPI()


@app.middleware("http")
async def add_canary_header(request: Request, call_next):
    response = await call_next(request)

    if MODE == "canary":
        response.headers["X-Mode"] = "canary"

    return response


@app.get("/")
async def root():
    return JSONResponse({
        "message": "Welcome to SwiftDeploy API",
        "mode":    MODE,
        "version": APP_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


@app.get("/healthz")
async def healthz():
    uptime_seconds = round(time.time() - START_TIME, 2)

    return JSONResponse({
        "status": "ok",
        "uptime": uptime_seconds,
        "mode":   MODE,
    })


@app.post("/chaos")
async def chaos(request: Request):
    if MODE != "canary":
        return JSONResponse(
            {"error": "Chaos endpoint only available in canary mode"},
            status_code=403
        )

    body = await request.json()
    chaos_mode = body.get("mode")

    if chaos_mode == "slow":
        chaos_state["mode"]     = "slow"
        chaos_state["duration"] = int(body.get("duration", 2))
        return JSONResponse({"status": "chaos activated", "mode": "slow", "duration": chaos_state["duration"]})

    elif chaos_mode == "error":
        chaos_state["mode"] = "error"
        chaos_state["rate"] = float(body.get("rate", 0.5))
        return JSONResponse({"status": "chaos activated", "mode": "error", "rate": chaos_state["rate"]})

    elif chaos_mode == "recover":
        chaos_state["mode"]     = None
        chaos_state["duration"] = 0
        chaos_state["rate"]     = 0.0
        return JSONResponse({"status": "chaos deactivated"})

    else:
        return JSONResponse({"error": f"Unknown chaos mode: {chaos_mode}"}, status_code=400)


@app.middleware("http")
async def apply_chaos(request: Request, call_next):
    if MODE == "canary" and chaos_state["mode"] is not None:

        if chaos_state["mode"] == "slow":
            await asyncio.sleep(chaos_state["duration"])

        elif chaos_state["mode"] == "error":
            if random.random() < chaos_state["rate"]:
                return JSONResponse(
                    {"error": "Chaos-induced failure"},
                    status_code=500
                )

    return await call_next(request)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=APP_PORT, reload=True)