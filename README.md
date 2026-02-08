# JSON Formatter API

A proof-of-concept API for the **API Factory** — format, validate, minify, and transform JSON data.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn app:app --host 0.0.0.0 --port 8000

# Or use Docker
docker build -t json-formatter .
docker run -p 8000:8000 json-formatter
```

Then open http://localhost:8000/static/index.html for the UI.

## API Endpoints

| Endpoint | Description | Request Body |
|----------|-------------|--------------|
| `POST /format` | Format/prettify JSON | `{"data": "{...}"}` |
| `POST /validate` | Validate JSON and return errors | `{"data": "{...}"}` |
| `POST /minify` | Compact single-line JSON | `{"data": "{...}"}` |
| `POST /transform` | Convert to YAML/CSV/JSON | `{"data": "{...}", "target_format": "yaml"}` |

## Examples

### Format JSON
```bash
curl -X POST http://localhost:8000/format \
  -H "Content-Type: application/json" \
  -d '{"data": "{\"name\":\"Alice\",\"age\":30}"}'
```

### Transform to YAML
```bash
curl -X POST http://localhost:8000/transform \
  -H "Content-Type: application/json" \
  -d '{"data": "{\"users\":[{\"id\":1}]}", "target_format": "yaml"}'
```

### Transform to CSV
```bash
curl -X POST http://localhost:8000/transform \
  -H "Content-Type: application/json" \
  -d '{"data": "[{\"name\":\"Alice\"},{\"name\":\"Bob\"}]", "target_format": "csv"}'
```

## UI Features

- Clean textarea input with syntax highlighting-ready output
- One-click actions: Format, Validate, Minify
- Transform dropdown (YAML, CSV, JSON)
- Sample data loader for quick testing
- Success/error status indicators

## Stack

- Python 3.11+
- FastAPI
- Pydantic
- PyYAML
