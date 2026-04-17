from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()

@router.get("/test")
async def test_model():
    return JSONResponse({
        "model_url": "http://192.168.11.117:8000/static/results/d58018bc-57a2-4f0f-a04b-cb050544950b_segmented_trellis.glb"
    })