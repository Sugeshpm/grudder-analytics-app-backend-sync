
import subprocess

from app.config.env import PORT



# Run fastapi dev globally
subprocess.run(["fastapi", "dev", "main.py", "--port", PORT,])
