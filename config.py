import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("ALPACA_API_KEY")
SECRET_KEY = os.getenv("ALPACA_SECRET_KEY")

SYMBOLS = ["AAPL"]
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
