## Installation & Setup

###  Backend (FastAPI)
```bash
# Clone the repository
git clone https://github.com/mohamed06-dotcom/ImageTo3D-Jewelry
cd ImageTo3D-Jewelry

# Create a virtual environment and install dependencies
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run the FastAPI server
uvicorn app.main:app --host 0.0.0.0 --port 8000
