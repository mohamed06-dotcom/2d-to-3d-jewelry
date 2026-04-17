import os
from pathlib import Path
from typing import Iterable,Optional,Tuple

from gradio_client import Client,handle_file
from PIL import Image

from dotenv import load_dotenv
load_dotenv()

DEFAULT_TOKENS = os.getenv("HF_TOKENS").split(",")

class InpaintingService:
    def __init__(
            self,
            client_id:str = "black-forest-labs/FLUX.2-dev",
            tokens: Optional[Iterable[str]] = None,
            timeout:float=300
    ):
        self.client_id = client_id
        self.tokens = list(tokens) if tokens is not None else list(DEFAULT_TOKENS)
        self.timeout = timeout


    def inpaint_image(
            self,
            image_path:Path,
            prompt:str,
            output_dir:Path
    ) -> Tuple[bool,Optional[str]]:

        image_path=Path(image_path)
        output_dir = Path(output_dir)

        if not image_path.exists():
            return False,f"Input image not found: {image_path}"

        if not self.tokens:
            return False,"No hugging face token configured."

        last_error=None

        for token in self.tokens:
            try:
                client=Client(
                    self.client_id,
                    headers={"Authorization": f"Bearer {token}"},
                    httpx_kwargs={"timeout": self.timeout},
                )

                width,height=client.predict(
                    image_list=[{"image": handle_file(str(image_path))}],
                    api_name="/update_dimensions_from_image",
                )

                result=client.predict(
                    prompt=prompt,
                    input_images=[{"image": handle_file(str(image_path))}],
                    seed=100,
                    randomize_seed=False,
                    width=width,
                    height=height,
                    num_inference_steps=60,
                    guidance_scale=5.5,
                    prompt_upsampling=True,
                    api_name="/infer"
                )

                generated_image_path=result[0]
                img=Image.open(generated_image_path)
                img.save(output_dir)

                return True,None

            except Exception as e:
                msg=str(e).lower()
                last_error=msg
                if "quota" in msg:
                    continue
                return False , msg

        return False, last_error or "All tokens failed"