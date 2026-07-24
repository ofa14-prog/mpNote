# myNote worker

FastAPI processing service: video ingest → transcript → LLM note structuring →
export. Follows Clean Architecture (see
[../../docs/ARCHITECTURE.md](../../docs/ARCHITECTURE.md)).

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
uvicorn mynote.main:app --reload
```

API docs at <http://localhost:8000/docs>.

## Test

```bash
pytest
```
