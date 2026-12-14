import os
import logging
from typing import Dict, Any
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from urllib.parse import quote

from .models import (
    ScriptRequest, ScriptResponse,
    ComicGenerateRequest, ComicGenerateResponse,
    ValidateKeyRequest, ValidateKeyResponse,
    TurnaroundRequest, TurnaroundResponse,
    PanelGenerateRequest, PanelGenerateResponse, ComicComposeRequest
)
from .script_engine import generate_script_llm, STYLE_DESCRIPTIONS
from .comic_engine import (
    generate_comic_image, generate_character_turnaround,
    generate_single_panel, compose_comic_page
)
from .client_factory import create_genai_client, is_enterprise_key, probe_and_validate_key
from . import series_store
from .publishing import CoverRequest, CoverComposeRequest, BookRequest, generate_cover, compose_cover, export_book
from .runtime import runtime_info

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("koma_banana")

app = FastAPI(
    title="KomaBanana 3 - Comic Studio",
    description="Studio-grade multi-panel comic creator powered by Nano Banana 3 / Gemini Image models",
    version="1.1.0"
)

# UI and API share the same local origin. Do not expose saved photos via CORS.

@app.get('/api/runtime')
def api_runtime():
    return runtime_info()

@app.get("/api/series")
def api_list_series():
    return series_store.list_projects()

@app.post("/api/series", response_model=series_store.SeriesProject)
def api_create_series(project: series_store.SeriesProject):
    return series_store.save_project(project, create=True)

@app.post("/api/series/import", response_model=series_store.SeriesProject)
def api_import_series(backup: series_store.SeriesBackup):
    # Import always creates a new project; never overwrite an existing work.
    return series_store.save_project(backup.project, create=True)

@app.get("/api/series/{project_id}", response_model=series_store.SeriesProject)
def api_get_series(project_id: str):
    try:
        return series_store.get_project(project_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Project not found")

@app.get("/api/series/{project_id}/export", response_model=series_store.SeriesBackup)
def api_export_series(project_id: str):
    return series_store.SeriesBackup(project=api_get_series(project_id))

@app.put("/api/series/{project_id}", response_model=series_store.SeriesProject)
def api_save_series(project_id: str, project: series_store.SeriesProject):
    if project.id != project_id:
        raise HTTPException(status_code=400, detail="Project ID mismatch")
    try:
        return series_store.save_project(project)
    except series_store.Conflict as error:
        raise HTTPException(status_code=409, detail=str(error))


@app.delete("/api/series/{project_id}")
def api_delete_series(project_id: str):
    try:
        series_store.delete_project(project_id)
        return {"deleted": True, "id": project_id}
    except KeyError:
        raise HTTPException(status_code=404, detail="Project not found")

@app.post("/api/script/generate", response_model=ScriptResponse)
def api_generate_script(req: ScriptRequest):
    """Step 1: AI scriptwriter generates a 4-panel comedic storyboard."""
    try:
        resp = generate_script_llm(req)
        return resp
    except Exception as e:
        logger.error(f"Error generating script: {e}")
        raise HTTPException(status_code=500, detail=str(e))

def _upstream_error(exc: Exception) -> HTTPException:
    msg = str(exc)
    status = 429 if ("429" in msg or "RESOURCE_EXHAUSTED" in msg) else 500
    return HTTPException(status_code=status, detail=msg)


@app.post("/api/comic/generate", response_model=ComicGenerateResponse)
async def api_generate_comic(req: ComicGenerateRequest):
    """Step 2: Nano Banana 3 multimodal generation of the 4-panel comic strip."""
    try:
        resp = await generate_comic_image(req)
        return resp
    except Exception as e:
        logger.error(f"Error generating comic image: {e}")
        raise _upstream_error(e)


@app.post("/api/comic/panel", response_model=PanelGenerateResponse)
async def api_generate_comic_panel(req: PanelGenerateRequest):
    """Generate one standalone text-free comic panel artwork with panel-scoped reference locking."""
    try:
        return await generate_single_panel(req)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error generating comic panel: {e}")
        raise _upstream_error(e)


@app.post("/api/comic/compose", response_model=ComicGenerateResponse)
def api_compose_comic_page(req: ComicComposeRequest):
    """Assemble panel artworks into a final comic page with crisp programmatic balloons and SFX."""
    try:
        return compose_comic_page(req)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error composing comic page: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/character/turnaround", response_model=TurnaroundResponse)
async def api_generate_turnaround(req: TurnaroundRequest):
    """Generate a 3-view (front, 3/4, side profile) character turnaround sheet from a portrait photo."""
    try:
        return await generate_character_turnaround(req)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error generating character turnaround: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/auth/validate", response_model=ValidateKeyResponse)
async def api_validate_key(req: ValidateKeyRequest):
    """Tests countTokens on the selected API without switching platforms."""
    if not req.api_key or len(req.api_key.strip()) < 8:
        return ValidateKeyResponse(valid=False, message="API Key is missing or too short")
    
    clean_key = req.api_key.strip()
    valid, active_plat, message = probe_and_validate_key(
        api_key=clean_key,
        platform=req.platform,
        project=req.project_id,
        location=req.location or "global"
    )
    return ValidateKeyResponse(
        valid=valid,
        message=message,
        active_platform=active_plat
    )


@app.post('/api/cover/generate', response_model=ComicGenerateResponse)
async def api_generate_cover(req: CoverRequest):
    try:
        return await generate_cover(req)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=502, detail=str(error))


@app.post('/api/cover/compose', response_model=ComicGenerateResponse)
def api_compose_cover(req: CoverComposeRequest):
    try:
        return compose_cover(req)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


@app.post('/api/series/{project_id}/book')
def api_export_book(project_id: str, req: BookRequest):
    project = api_get_series(project_id)
    try:
        document = export_book(project, req)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    return HTMLResponse(document, headers={'Content-Disposition': "attachment; filename*=UTF-8''" + quote(project.name + '.html')})

@app.get("/api/presets")
async def api_get_presets():
    """Returns preset styles, layouts, and sample templates."""
    return {
        "panel_counts": [4, 6, 8, 12],
        "styles": [
            {"id": "realistic_bw", "name_zh": "半写实黑白漫画（推荐 · 强保真人脸）", "name_en": "Semi-Realistic B&W Comic (Best Likeness)", "badge": "Recommended"},
            {"id": "realistic_color", "name_zh": "半写实彩色漫画（强保真人脸）", "name_en": "Semi-Realistic Color Comic (Best Likeness)", "badge": "Color"},
            {"id": "manga_bw", "name_zh": "经典黑白网点（纯线条网点）", "name_en": "Classic B&W Screentone (Linework & Tone)", "badge": "Classic"},
            {"id": "colorful_webtoon", "name_zh": "彩色条漫（清透现代上色）", "name_en": "Color Webtoon (Clean Digital Color)", "badge": "Vibrant"},
            {"id": "vintage_comic", "name_zh": "复古波普网点（粗线怀旧）", "name_en": "Vintage Halftone Print (Bold Contours)", "badge": "Retro"},
            {"id": "anime_cinematic", "name_zh": "电影感赛璐璐（光影厚涂）", "name_en": "Cinematic Cel-Shaded (Dramatic Light)", "badge": "High Detail"}
        ],
        "layouts": [
            {"id": "vertical", "name_zh": "单列条漫（上下顺读）", "name_en": "Vertical strip (single column)", "ratio": "9:16"},
            {"id": "grid", "name_zh": "网格分页（按格数排版）", "name_en": "Page grid (fits panel count)", "ratio": "1:1"}
        ],
        "default_models": [
            {"id": "gemini-2.5-flash-image", "name": "Nano Banana 2.1 / Flash Image (推荐 · 快速出图)", "type": "flash"},
            {"id": "gemini-3-pro-image", "name": "Nano Banana 3 / Pro Image (画质与细节顶配)", "type": "pro"},
            {"id": "imagen-3.0-generate-002", "name": "Imagen 3.0 (高保真写实与艺术)", "type": "imagen"}
        ]
    }

# Mount static folder
static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
async def serve_index():
    index_file = os.path.join(static_dir, "index.html")
    if os.path.exists(index_file):
        # Revalidate the entry page so new visits receive updated UI scripts.
        return FileResponse(index_file, headers={'Cache-Control': 'no-cache'})
    return {"message": "KomaBanana API is running. UI frontend not yet created."}
