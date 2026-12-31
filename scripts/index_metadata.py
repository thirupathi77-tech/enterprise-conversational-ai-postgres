import os,sys
sys.path.insert(0,"src"); sys.path.insert(0,"scripts")
from _env import load_dotenv; load_dotenv()
from app.agent.service import load_catalog,ROOT
from app.catalog.vector import index_metadata
from app.db.engine import make_engine
from app.llm.ollama_client import OllamaClient
client=OllamaClient(base_url=os.getenv("OLLAMA_BASE_URL","http://127.0.0.1:11434"),model=os.getenv("EMBED_MODEL","nomic-embed-text"),keep_alive=os.getenv("LLM_KEEP_ALIVE","30s"))
n=index_metadata(make_engine(os.environ["APP_DATABASE_URL"]),client.embed,load_catalog(),ROOT/"catalog"/"business_glossary.yaml")
print(f"indexed {n} metadata docs into app DB pgvector")
