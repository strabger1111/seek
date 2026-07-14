import sys, os
sys.path.insert(0, r"D:\codexdwendan\bid-aggregator")
os.chdir(r"D:\codexdwendan\bid-aggregator")
from waitress import serve
from app import app
import logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler("data/server.log", encoding="utf-8"), logging.StreamHandler(sys.stdout)])
serve(app, host="127.0.0.1", port=5000, threads=8)
