"""Local, transactional series snapshots. Credentials are not part of this schema."""
import base64
from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3
from datetime import datetime, timezone
from typing import Literal, Optional
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from .models import CharacterRef, ScriptResponse, ComicGenerateResponse, PanelScript, PanelCount, ApprovedDesign


def now():
    return datetime.now(timezone.utc).isoformat()


def validate_image(value):
    if value is None:
        return value
    if len(value) > 24_000_000:
        raise ValueError('Image exceeds 18 MB; resize it before importing.')
    prefix, _, payload = value.partition(',')
    if prefix not in ('data:image/png;base64', 'data:image/jpeg;base64', 'data:image/webp;base64', 'data:image/gif;base64'):
        raise ValueError('Only embedded PNG, JPEG, WebP or GIF images are supported.')
    base64.b64decode(payload, validate=True)
    return value


class SavedCharacter(CharacterRef):
    name: str = Field(max_length=200)
    role_description: str = Field(default='', max_length=20000)
    _image = field_validator('image_base64')(validate_image)
    _face = field_validator('face_image_base64')(validate_image)


class SavedResult(ComicGenerateResponse):
    panels_meta: list[PanelScript] = Field(default_factory=list)
    _image = field_validator('image_url')(validate_image)

    @field_validator('panel_artworks')
    @classmethod
    def check_panel_artworks(cls, values):
        return [validate_image(v) for v in (values or [])]


class RenderVersion(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: str = Field(default_factory=now)
    model: str = ''
    platform: str = ''
    operation: Literal['generate', 'import', 'edit', 'cover'] = 'generate'
    source_render_id: Optional[str] = None
    source_episode_id: Optional[str] = None
    edit_region: Optional[dict[str, int]] = None
    result: SavedResult


class ImageReference(BaseModel):
    episode_id: str = Field(max_length=100)
    render_id: str = Field(max_length=100)


class SavedDesign(ApprovedDesign):
    source: Optional[ImageReference] = None
    region: Optional[dict[str, int]] = None
    _image = field_validator('image_base64')(validate_image)


class CoverAsset(BaseModel):
    cast_ids: Optional[list[str]] = Field(default=None, max_length=12)
    title: str = Field(default='', max_length=200)
    subtitle: str = Field(default='', max_length=300)
    title_placement: Literal['overlay_top', 'overlay_bottom', 'none'] = 'overlay_top'
    prompt: str = Field(default='', max_length=10000)
    renders: list[RenderVersion] = Field(default_factory=list, max_length=20)
    selected_render_id: Optional[str] = None

    @model_validator(mode='after')
    def selection(self):
        ids = [v.id for v in self.renders]
        if len(ids) != len(set(ids)) or (self.selected_render_id and self.selected_render_id not in ids):
            raise ValueError('Invalid cover selection.')
        return self


class Chapter(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=100)
    title: str = Field(default='新章节', min_length=1, max_length=200)
    cover: CoverAsset = Field(default_factory=CoverAsset)
    identity_reference: Optional[ImageReference] = None
    approved_designs: list[SavedDesign] = Field(default_factory=list, max_length=12)


class RevisionDraft(BaseModel):
    base_script: ScriptResponse
    proposal: ScriptResponse
    instruction: str = Field(default='', max_length=6000)


class RevisionUndo(BaseModel):
    before: ScriptResponse
    after: ScriptResponse


class Episode(BaseModel):
    direction_notes: str = Field(default='', max_length=6000)
    pending_revision: Optional[RevisionDraft] = None
    revision_undo: Optional[RevisionUndo] = None
    image_strategy: Literal['auto', 'new', 'redraw'] = 'auto'
    base_render_id: Optional[str] = None
    cast_ids: Optional[list[str]] = Field(default=None, max_length=12)
    cast_photos: dict[str, str] = Field(default_factory=dict)
    temporary_roles: list[str] = Field(default_factory=list, max_length=20)
    chapter_id: str = Field(default='', max_length=100)
    panel_count: PanelCount = 4
    sound_effect_mode: Literal['auto', 'none'] = 'auto'
    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str = Field(default='第 1 集', max_length=200)
    idea: str = Field(default='', max_length=20000)
    ending: str = Field(default='', max_length=10000)
    script: Optional[ScriptResponse] = None
    renders: list[RenderVersion] = Field(default_factory=list, max_length=20)
    selected_render_id: Optional[str] = None
    use_previous_image: bool = True

    @model_validator(mode='after')
    def valid_selection(self):
        ids = [v.id for v in self.renders]
        if len(ids) != len(set(ids)) or (self.selected_render_id and self.selected_render_id not in ids):
            raise ValueError('Invalid render version selection.')
        if self.base_render_id and self.base_render_id not in ids:
            raise ValueError('The redraw base must be a render of this page.')
        if len(self.cast_photos) > 12:
            raise ValueError('At most 12 per-episode photos are allowed.')
        for photo in self.cast_photos.values():
            validate_image(photo)
        return self


MAX_PROJECT_BYTES = 1024 * 1024 * 1024


class SeriesProject(BaseModel):
    model_config = ConfigDict(extra='ignore')
    id: str = Field(default_factory=lambda: str(uuid4()))
    revision: int = Field(default=0, ge=0)
    name: str = Field(default='未命名作品', min_length=1, max_length=160)
    mode: Literal['serial', 'anthology'] = 'serial'
    premise: str = Field(default='', max_length=20000)
    characters: list[SavedCharacter] = Field(default_factory=list, max_length=12)
    style: str = 'manga_bw'
    layout: Literal['vertical', 'grid'] = 'vertical'
    chapters: list[Chapter] = Field(default_factory=list, max_length=100)
    cover: CoverAsset = Field(default_factory=CoverAsset)
    style_reference: Optional[ImageReference] = None
    visual_notes: str = Field(default='', max_length=10000)
    episodes: list[Episode] = Field(default_factory=lambda: [Episode()], min_length=1, max_length=100)
    updated_at: str = Field(default_factory=now)

    @model_validator(mode='after')
    def unique_ids(self):
        if len(self.model_dump_json().encode('utf-8')) > MAX_PROJECT_BYTES:
            limit_mb = MAX_PROJECT_BYTES // (1024 * 1024)
            raise ValueError(f'Project exceeds {limit_mb} MB; export and split it into separate series.')
        for collection in (self.characters, self.episodes, self.chapters):
            ids = [item.id for item in collection]
            if len(ids) != len(set(ids)):
                raise ValueError('Duplicate character or episode ID.')
        chapter_ids = {c.id for c in self.chapters}
        if any(e.chapter_id and e.chapter_id not in chapter_ids for e in self.episodes):
            raise ValueError('Episode refers to a missing chapter.')
        for ref in [self.style_reference, *[c.identity_reference for c in self.chapters]]:
            if ref and not any(e.id == ref.episode_id and any(v.id == ref.render_id for v in e.renders) for e in self.episodes):
                raise ValueError('Visual reference refers to a missing render.')
        cast_ids = {c.id for c in self.characters}
        for chapter in self.chapters:
            design_ids = [d.character_id for d in chapter.approved_designs]
            if len(design_ids) != len(set(design_ids)) or not set(design_ids).issubset(cast_ids):
                raise ValueError('Chapter design refers to a missing or duplicate character ID.')
            for design in chapter.approved_designs:
                ref = design.source
                if ref and not any(e.id == ref.episode_id and e.chapter_id == chapter.id and any(v.id == ref.render_id for v in e.renders) for e in self.episodes):
                    raise ValueError('Approved design source must exist in its own chapter.')
        for asset in [*self.episodes, self.cover, *[c.cover for c in self.chapters]]:
            selected = asset.cast_ids
            if selected is not None and (len(selected) != len(set(selected)) or not set(selected).issubset(cast_ids)):
                raise ValueError('Page or cover refers to a missing or duplicate cast ID.')
        for ep in self.episodes:
            if not set(ep.cast_photos).issubset(cast_ids):
                raise ValueError('Episode photo refers to a missing cast ID.')
        return self


class SeriesBackup(BaseModel):
    schema_version: Literal[1] = 1
    project: SeriesProject


class Conflict(Exception):
    pass


@contextmanager
def connection():
    directory = Path(os.getenv('KOMA_DATA_DIR') or Path(__file__).resolve().parent.parent / 'data')
    directory.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(directory / 'series.sqlite3', timeout=10)
    db.execute('CREATE TABLE IF NOT EXISTS projects (id TEXT PRIMARY KEY, revision INTEGER NOT NULL, name TEXT NOT NULL, updated_at TEXT NOT NULL, snapshot TEXT NOT NULL)')
    try:
        with db:
            yield db
    finally:
        db.close()


def list_projects():
    with connection() as db:
        return [dict(zip(('id','revision','name','updated_at'), row)) for row in db.execute('SELECT id,revision,name,updated_at FROM projects ORDER BY updated_at DESC')]


def get_project(project_id):
    with connection() as db:
        row = db.execute('SELECT snapshot FROM projects WHERE id=?', (project_id,)).fetchone()
    if row is None:
        raise KeyError(project_id)
    return SeriesProject.model_validate_json(row[0])


def save_project(project, create=False):
    saved = project.model_copy(deep=True)
    saved.revision = 1 if create else project.revision + 1
    saved.updated_at = now()
    with connection() as db:
        if create:
            saved.id = str(uuid4())
            db.execute('INSERT INTO projects VALUES (?,?,?,?,?)', (saved.id,saved.revision,saved.name,saved.updated_at,saved.model_dump_json()))
        else:
            result = db.execute('UPDATE projects SET revision=?, name=?, updated_at=?, snapshot=? WHERE id=? AND revision=?', (saved.revision,saved.name,saved.updated_at,saved.model_dump_json(),saved.id,project.revision))
            if result.rowcount != 1:
                raise Conflict('Another window updated this project. Export your draft or save a copy before reopening.')
    return saved


def delete_project(project_id):
    with connection() as db:
        result = db.execute('DELETE FROM projects WHERE id=?', (project_id,))
        if result.rowcount != 1:
            raise KeyError(project_id)
    return True
