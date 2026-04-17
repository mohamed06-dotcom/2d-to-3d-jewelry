from fastapi import APIRouter, UploadFile, File, Request
from fastapi.responses import JSONResponse
import shutil
import uuid
from pathlib import Path

from app.services.threed_gen import ThreeDService
from app.services.inpainting import InpaintingService

router = APIRouter()

original_prompt="Using the input image as the strict reference, keep the original jewelry's design, metal color completely intact and unaltered. Completely remove all hands, background elements, and props, placing the item on a pure solid white background (#FFFFFF). Flawlessly inpaint and reconstruct only the hidden or missing parts (like the bottom band) to match the existing design, creating a fully enclosed geometric silhouette. Replace real-world skin reflections with clean, neutral studio lighting. Ultra-sharp edges, high resolution, perfect condition , Remove any black light reflection on the object like diamonds and gold,"

UPLOAD_DIR = Path("app/static/uploads")
RESULTS_DIR = Path("app/static/results")


UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = r"C:\Users\moham\PycharmProjects\imageService\model\yolov8-seg\best.pt"

threed_gen = ThreeDService()
inpainting = InpaintingService()

@router.post("/post-image")
async def upload_image(request: Request, file: UploadFile = File(...)):
    ext = file.filename.split('.')[-1]
    filename = f"{uuid.uuid4()}"
    input_path = UPLOAD_DIR / f"{filename}.{ext}"

    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    inpainted_filename = f"{filename}_segmented.png"
    inpainted_path = UPLOAD_DIR / inpainted_filename


    is_inpainted,error_message = inpainting.inpaint_image(
        image_path=input_path,
        prompt="Using the input image as the strict reference, keep the original jewelry's design, metal color completely intact and unaltered. Completely remove all hands, background elements, and props, placing the item on a pure solid white background (#FFFFFF). Flawlessly inpaint and reconstruct only the hidden or missing parts (like the bottom band) to match the existing design, creating a fully enclosed geometric silhouette. Replace real-world skin reflections with clean, neutral studio lighting. sharp edges , perfect condition ,Remove any black light reflection on the object like diamonds and gold",
        output_dir=inpainted_path
    )

    if not is_inpainted:
        return JSONResponse(
            status_code=400,
            content={"error": f"Inpainting failed: {error_message}"}
        )

    glb_filename, error_message = threed_gen.generate_3d(inpainted_path, RESULTS_DIR)

    base_url = str(request.base_url).rstrip("/")

    if glb_filename:
        return {
            "message": "3D Generation Successful",
            "image_url": f"{base_url}/static/uploads/{inpainted_filename}",
            "model_url": f"{base_url}/static/results/{glb_filename}",
        }
    else:
        return JSONResponse(
            status_code=500,
            content={
                "message": "3D Generation Failed",
                "error_details": error_message,
                "image_url": f"{base_url}/static/uploads/{inpainted_filename}",
                "model_url": None
            }
        )