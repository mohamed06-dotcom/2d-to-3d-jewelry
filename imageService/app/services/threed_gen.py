from gradio_client import Client, handle_file
from pathlib import Path
import shutil
from typing import Iterable, Optional, Tuple
from dotenv import load_dotenv

import os
load_dotenv()


DEFAULT_TOKENS = os.getenv("HF_TOKENS").split(",")



class ThreeDService:
    def __init__(self, tokens: Optional[Iterable[str]] = None):
        self.tokens = list(tokens) if tokens is not None else list(DEFAULT_TOKENS)
        self.client_id = "microsoft/TRELLIS.2"
        self.seed = 155226486

    def generate_3d(self, image_path: Path, output_dir: Path):
        print(f"Preparing to connect to {self.client_id}...")

        for token in self.tokens:
            try:
                print(f"Starting TRELLIS.2 session with a token...")
                client = Client(
                    self.client_id,
                    headers={"Authorization": f"Bearer {token}"},
                    httpx_kwargs={"timeout": 300.0}
                )

                client.predict(api_name="/start_session")

                # we removed the rembg library because trellis.2 endpoint "/preprocessing_image" already do it

                print("Preprocessing image with TRELLIS.2 preprocessor...")
                preprocessed = client.predict(
                    input=handle_file(str(image_path)),
                    api_name="/preprocess_image"
                )

                processed_image_path = Path(preprocessed)
                if not processed_image_path.exists():
                    return None, f"Preprocessing failed: file not found at {processed_image_path}"

                local_preprocessed = output_dir / f"cut_{image_path.stem}.png"
                shutil.copy(processed_image_path, local_preprocessed)
                print(f"Preprocessed image saved at: {local_preprocessed}")

                print(f"Sending image_to_3d request to TRELLIS.2...")
                client.predict(
                    image=handle_file(str(processed_image_path)),
                    seed=self.seed,
                    resolution="1024",
                    ss_guidance_strength=7.5,
                    ss_guidance_rescale=0.7,
                    ss_sampling_steps=15,
                    ss_rescale_t=5,
                    shape_slat_guidance_strength=7.8,
                    shape_slat_guidance_rescale=0.5,
                    shape_slat_sampling_steps=15,
                    shape_slat_rescale_t=3,
                    tex_slat_guidance_strength=1.9,
                    tex_slat_guidance_rescale=0.25,
                    tex_slat_sampling_steps=15,
                    tex_slat_rescale_t=3,
                    api_name="/image_to_3d"
                )

                print("Extracting GLB file...")
                result = client.predict(
                    decimation_target=500000,
                    texture_size=4096,
                    api_name="/extract_glb"
                )

                return self._process_result(result, image_path, output_dir)

            except Exception as e:
                error_msg = str(e)
                msg_lower = error_msg.lower()
                last_error = error_msg

                if "quota" in msg_lower:
                    print(f"Token quota exceeded. Switching to the next token...")
                    continue

                print(f"TRELLIS.2 Failed with non-quota error: {error_msg}")
                import traceback
                traceback.print_exc()
                return None, error_msg

        return None, last_error or "All tokens failed due to quota restrictions."

    def _process_result(self, result, original_image_path, output_dir):
        """
        Process the result from TRELLIS.2 API.

        The /extract_glb endpoint returns a tuple of 2 elements:
        [0] filepath - The generated 3D model (.glb) for the Model3d component
        [1] filepath - The downloadable GLB file
        """
        try:
            print(f"Processing result type: {type(result)}")
            print(f"Result: {result}")

            if isinstance(result, (list, tuple)) and len(result) >= 2:
                model_file_path = result[1] if result[1] else result[0]
            elif isinstance(result, (list, tuple)) and len(result) == 1:
                model_file_path = result[0]
            else:
                model_file_path = result

            print(f"Model file path type: {type(model_file_path)}")
            print(f"Model file path content: {model_file_path}")

            source_file = None

            if isinstance(model_file_path, dict):
                print(f"Dict keys: {model_file_path.keys()}")
                for key in ['path', 'name', 'file', 'filepath', 'url', 'orig_name']:
                    if key in model_file_path and model_file_path[key]:
                        source_file = Path(model_file_path[key])
                        print(f"Found file path in key '{key}': {source_file}")
                        break

                if source_file is None:
                    for key, value in model_file_path.items():
                        if isinstance(value, str) and ('/' in value or '\\' in value or value.endswith('.glb')):
                            source_file = Path(value)
                            print(f"Found path-like value in key '{key}': {source_file}")
                            break

            elif isinstance(model_file_path, str):
                source_file = Path(model_file_path)
                print(f"Direct string path: {source_file}")

            elif isinstance(model_file_path, Path):
                source_file = model_file_path
                print(f"Direct Path object: {source_file}")

            if source_file is None:
                return None, f"Could not extract file path from: {model_file_path}"

            if not source_file.exists():
                return None, f"Generated model file not found: {source_file}"

            ext = source_file.suffix if source_file.suffix else '.glb'
            filename = f"{original_image_path.stem}_trellis{ext}"
            destination = output_dir / filename

            shutil.copy(source_file, destination)

            print(f"3D Model Saved: {destination}")
            print(f"   File size: {destination.stat().st_size / 1024:.2f} KB")

            return filename, None

        except Exception as e:
            error_msg = f"Error processing result: {str(e)}"
            print(f"{error_msg}")
            import traceback
            traceback.print_exc()
            return None, error_msg