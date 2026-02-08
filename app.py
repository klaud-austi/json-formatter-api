from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import json
import yaml
import csv
import io
from typing import Any, Dict, List, Optional, Union

app = FastAPI(
    title="JSON Formatter API",
    description="A proof-of-concept API for formatting, validating, minifying, and transforming JSON",
    version="1.0.0"
)

# Serve static files
app.mount("/static", StaticFiles(directory="static"), name="static")


class JsonInput(BaseModel):
    data: Union[str, Dict, List]


class TransformRequest(BaseModel):
    data: Union[str, Dict, List]
    target_format: str  # "json", "yaml", "csv"


class ApiResponse(BaseModel):
    success: bool
    result: Optional[Any] = None
    error: Optional[str] = None


def parse_input(data: Union[str, Dict, List]) -> Any:
    """Parse input data, handling both string and already-parsed JSON"""
    if isinstance(data, str):
        return json.loads(data)
    return data


def to_csv(data: Any) -> str:
    """Convert simple JSON structures to CSV"""
    output = io.StringIO()
    
    if isinstance(data, dict):
        # Single object - treat as one row
        writer = csv.DictWriter(output, fieldnames=data.keys())
        writer.writeheader()
        writer.writerow(data)
    elif isinstance(data, list) and len(data) > 0:
        if isinstance(data[0], dict):
            # Array of objects
            fieldnames = set()
            for item in data:
                if isinstance(item, dict):
                    fieldnames.update(item.keys())
            writer = csv.DictWriter(output, fieldnames=sorted(fieldnames))
            writer.writeheader()
            writer.writerows(data)
        else:
            # Simple array - single column
            writer = csv.writer(output)
            writer.writerow(["value"])
            for item in data:
                writer.writerow([item])
    else:
        raise ValueError("Cannot convert to CSV: data must be an object or array of objects")
    
    return output.getvalue()


@app.post("/format", response_model=ApiResponse)
async def format_json(input_data: JsonInput):
    """Take raw JSON and return formatted/prettified JSON"""
    try:
        parsed = parse_input(input_data.data)
        formatted = json.dumps(parsed, indent=2, ensure_ascii=False, sort_keys=True)
        return ApiResponse(success=True, result=formatted)
    except json.JSONDecodeError as e:
        return ApiResponse(success=False, error=f"Invalid JSON: {str(e)}")
    except Exception as e:
        return ApiResponse(success=False, error=str(e))


@app.post("/validate", response_model=ApiResponse)
async def validate_json(input_data: JsonInput):
    """Validate JSON and return any validation errors"""
    try:
        parse_input(input_data.data)
        return ApiResponse(success=True, result="Valid JSON")
    except json.JSONDecodeError as e:
        return ApiResponse(
            success=False,
            error=f"Invalid JSON: {str(e)}. Line {e.lineno}, Column {e.colno}: {e.msg}"
        )
    except Exception as e:
        return ApiResponse(success=False, error=str(e))


@app.post("/minify", response_model=ApiResponse)
async def minify_json(input_data: JsonInput):
    """Return compact single-line JSON"""
    try:
        parsed = parse_input(input_data.data)
        minified = json.dumps(parsed, separators=(',', ':'), ensure_ascii=False)
        return ApiResponse(success=True, result=minified)
    except json.JSONDecodeError as e:
        return ApiResponse(success=False, error=f"Invalid JSON: {str(e)}")
    except Exception as e:
        return ApiResponse(success=False, error=str(e))


@app.post("/transform", response_model=ApiResponse)
async def transform_data(request: TransformRequest):
    """Convert between JSON and other formats (YAML, CSV)"""
    try:
        parsed = parse_input(request.data)
        target = request.target_format.lower()
        
        if target == "json":
            result = json.dumps(parsed, indent=2, ensure_ascii=False, sort_keys=True)
        elif target == "yaml":
            result = yaml.dump(parsed, allow_unicode=True, sort_keys=True, default_flow_style=False)
        elif target == "csv":
            result = to_csv(parsed)
        else:
            raise ValueError(f"Unsupported target format: {target}. Use 'json', 'yaml', or 'csv'.")
        
        return ApiResponse(success=True, result=result)
    except json.JSONDecodeError as e:
        return ApiResponse(success=False, error=f"Invalid JSON input: {str(e)}")
    except Exception as e:
        return ApiResponse(success=False, error=str(e))


@app.get("/")
async def root():
    """Redirect to the UI"""
    return {"message": "Welcome to JSON Formatter API", "ui": "/static/index.html"}


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy", "service": "json-formatter-api"}


if __name__ == "__main__":
    import uvicorn
    import os
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
