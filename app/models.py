from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field, model_validator
from .dialogue import clean_balloon_text, legacy_bubbles

PanelCount = Literal[4, 6, 8, 12]

class CharacterRef(BaseModel):
    id: str = Field(..., description="Unique ID for character, e.g. char_1")
    name: str = Field(..., description="Character name, e.g. 小明 / Alice")
    role_description: str = Field(default="", description="Appearance features and persona, e.g. 戴黑框眼镜的短发程序员")
    role_description_en: str = Field(default="", max_length=4000, description="English visual description for image generation")
    image_base64: Optional[str] = Field(default=None, description="Base64 encoded image data (data:image/... or raw)")
    face_image_base64: Optional[str] = Field(default=None, max_length=12_000_000, description="User-approved single-face crop; primary identity reference paired with the character image")

    @model_validator(mode='after')
    def face_requires_reference(self):
        if self.face_image_base64 and not self.image_base64:
            raise ValueError('A face anchor requires its character reference image.')
        return self


class ApprovedDesign(BaseModel):
    character_id: str = Field(min_length=1, max_length=100)
    image_base64: str
    notes: str = Field(default='', max_length=2000)

class EpisodeRecap(BaseModel):
    number: int
    title: str
    synopsis: str = ""
    ending: str = ""
    panels: List[str] = Field(default_factory=list, max_length=12)

class SeriesContext(BaseModel):
    name: str
    mode: Literal["serial", "anthology"] = "serial"
    premise: str = Field(default="", max_length=20000)
    episode_number: int = Field(default=1, ge=1)
    previous_episodes: List[EpisodeRecap] = Field(default_factory=list, max_length=12)
    page_cast_names: Optional[List[str]] = Field(default=None, max_length=12)
    temporary_roles: List[str] = Field(default_factory=list, max_length=20)
    excluded_cast_names: List[str] = Field(default_factory=list, max_length=12)

class ScriptRequest(BaseModel):
    panel_count: PanelCount = 4
    prompt: str = Field(..., description="Core idea, joke, or situation, e.g. 今天下大雨被车溅了一身泥")
    characters: List[CharacterRef] = Field(default_factory=list, description="Characters involved in the comic")
    style: str = Field(default="manga_bw", description="Comic style: manga_bw, colorful_webtoon, chibi_cute, vintage_comic, anime_cinematic")
    language: str = Field(default="zh", description="Script dialogue language: zh or en")
    api_key: Optional[str] = Field(default=None, description="API Key (optional if server env is set)")
    platform: Optional[str] = Field(default="gemini_api", description="gemini_api or vertex_ai")
    project_id: Optional[str] = Field(default=None, description="GCP Project ID if using Vertex AI")
    location: Optional[str] = Field(default="global", description="GCP Region (global recommended for Gemini/Nano Banana)")
    model: Optional[str] = Field(default=None, description="Model to use for scriptwriting")
    series_context: Optional[SeriesContext] = None

class DialogueBubble(BaseModel):
    speaker: Optional[str] = Field(default=None, max_length=200)
    kind: Literal["speech", "thought", "whisper", "shout"] = "speech"
    text: str = Field(default="", max_length=1000)

    @model_validator(mode="after")
    def lettering_only(self):
        self.text = clean_balloon_text(self.text, self.speaker)
        return self


class PanelScript(BaseModel):
    character_appearance_quotes: Dict[str, List[str]] = Field(default_factory=dict, max_length=32, description="All original appearance/clothing excerpts for characters visible in this panel, keyed by character ID or temporary role name; copy each excerpt verbatim")
    character_labels: Dict[str, str] = Field(default_factory=dict, max_length=32, description="Verbatim source character/outfit phrases for characters visible in this panel; never paraphrase")
    character_outfits: Dict[str, str] = Field(default_factory=dict, max_length=32, description="Page-wide fixed English outfits keyed by character ID (or temporary character name); identical in every panel")
    narration: str = Field(default='', max_length=1000)
    screen_text: str = Field(default='', max_length=1000)
    background_people: str = Field(default='', max_length=1000)
    revision_locked: bool = False
    character_ids: Optional[List[str]] = Field(default=None, max_length=12)
    temporary_people: Optional[List[str]] = Field(default=None, max_length=20)
    panel_number: int = Field(..., ge=1, le=12)
    phase: str = Field(..., description="Serial: neutral page beat; anthology: Setup / Build-up / Twist / Punchline")
    shot_type: str = Field(default="Medium Shot", description="Wide Shot, Close-Up, Dynamic Action, Over-the-shoulder, etc.")
    shot_type_en: str = Field(default="", max_length=300, description="English camera shot label for image generation")
    scene_description: str = Field(..., description="Visual scene, character action, background and facial expression")
    scene_description_en: str = Field(default="", max_length=4000, description="English visual direction for image generation")
    speech_bubble: Optional[str] = Field(default=None, description="Main character dialogue inside speech bubble")
    sound_effect: Optional[str] = Field(default=None, description="Comic onomatopoeia, e.g. 哗啦！, 叮！, BAM!")
    bubbles: List[DialogueBubble] = Field(default_factory=list, max_length=6)

    @model_validator(mode="before")
    @classmethod
    def migrate_dialogue(cls, value):
        if isinstance(value, dict) and "bubbles" not in value:
            value = {**value, "bubbles": legacy_bubbles(value.get("speech_bubble"))}
        return value


def validate_panels(panels):
    if len(panels) not in (4, 6, 8, 12):
        raise ValueError("Supported panel counts: 4, 6, 8, 12.")
    if [p.panel_number for p in panels] != list(range(1, len(panels) + 1)):
        raise ValueError("Panels must be numbered in order from 1 to the selected count.")

class ScriptResponse(BaseModel):
    appearance_corrections: int = Field(default=0, ge=0, description="Source appearance quotation/format corrections performed locally without another model call")
    title: str = Field(..., description="Generated comic title")
    synopsis: str = Field(..., description="Short story summary")
    panels: List[PanelScript] = Field(..., min_length=4, max_length=12)
    character_descriptions_en: Dict[str, str] = Field(default_factory=dict)
    source: Literal["live", "demo"] = "live"

    @model_validator(mode="after")
    def ordered_panels(self):
        validate_panels(self.panels)
        return self


class ScriptRevisionRequest(ScriptRequest):
    current_script: ScriptResponse
    instruction: str = Field(min_length=1, max_length=6000)
    preserve_dialogue: bool = True

    @model_validator(mode='after')
    def locked_count(self):
        if any(p.revision_locked for p in self.current_script.panels) and self.panel_count != len(self.current_script.panels):
            raise ValueError('调整格数前请先解锁分镜。原稿未修改。')
        return self

class ComicGenerateRequest(BaseModel):
    title: str = Field(default="漫画")
    panels: List[PanelScript] = Field(..., min_length=4, max_length=12)
    panel_count: Optional[PanelCount] = None
    sound_effect_mode: Literal["auto", "none"] = "auto"
    language: Literal["zh", "en"] = "zh"
    characters: List[CharacterRef] = Field(default_factory=list)
    style: str = Field(default="manga_bw")
    layout: str = Field(default="vertical", description="vertical single-column strip or count-aware grid")
    aspect_ratio: Optional[str] = Field(default=None, description="Optional image ratio; otherwise derived from panel count and layout")
    api_key: Optional[str] = Field(default=None, description="API Key for Nano Banana 3 / Gemini")
    model: Optional[str] = Field(default="gemini-2.5-flash-image", description="Nano Banana 3 / Gemini Image Model name")
    text_model: Optional[str] = Field(default=None, description="Text model for translating visual descriptions to English")
    platform: str = Field(default="gemini_api", description="gemini_api (Google AI) or vertex_ai (GCP Gemini Platform)")
    project_id: Optional[str] = Field(default=None, description="GCP Project ID if using Vertex AI")
    location: Optional[str] = Field(default="global", description="GCP Region (global recommended for Gemini/Nano Banana)")
    series_context: Optional[SeriesContext] = None
    previous_episode_image: Optional[str] = None
    style_reference_image: Optional[str] = None
    identity_reference_image: Optional[str] = None
    approved_designs: List[ApprovedDesign] = Field(default_factory=list, max_length=12)
    base_image: Optional[str] = None
    base_mode: Literal['redraw', 'continuation'] = 'redraw'
    base_source_episode_id: str = Field(default='', max_length=100)
    base_source_render_id: str = Field(default='', max_length=100)
    visual_notes: str = Field(default='', max_length=10000)

    @model_validator(mode="after")
    def ordered_panels(self):
        validate_panels(self.panels)
        if self.panel_count is not None and self.panel_count != len(self.panels):
            raise ValueError("Panel count differs from the supplied storyboard.")
        return self

class ReferenceBinding(BaseModel):
    kind: Literal['character', 'previous', 'style', 'identity', 'design', 'base']
    character_id: str = ''
    character_name: str = ''
    reference_number: Optional[int] = None
    source_episode_id: str = ''
    source_render_id: str = ''
    usage: str = ''
    image_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')


class EditEvidence(BaseModel):
    mode: Literal['ai', 'text']
    changed_pixels: int = Field(gt=0)
    source_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    result_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')


class ComicGenerateResponse(BaseModel):
    status: str = Field(default="success")
    image_url: str = Field(..., description="Data URL (data:image/png;base64,...) or image URL")
    revised_prompt: str = Field(..., description="The comprehensive prompt assembled and passed to the model")
    panels_meta: List[Dict[str, Any]] = Field(default_factory=list)
    panel_artworks: List[str] = Field(default_factory=list, max_length=12)
    reference_manifest: List[ReferenceBinding] = Field(default_factory=list, max_length=29)
    edit_evidence: Optional[EditEvidence] = None


class PanelGenerateRequest(BaseModel):
    panel: PanelScript
    page_panels: List[PanelScript] = Field(default_factory=list, max_length=12, description="Same page snapshot for shared wardrobe anchors, including legacy storyboards")
    characters: List[CharacterRef] = Field(default_factory=list)
    style: str = Field(default="realistic_bw")
    aspect_ratio: str = Field(default="4:3")
    api_key: Optional[str] = None
    model: Optional[str] = Field(default="gemini-2.5-flash-image")
    text_model: Optional[str] = None
    platform: str = Field(default="gemini_api")
    project_id: Optional[str] = None
    location: Optional[str] = Field(default="global")

    @model_validator(mode='after')
    def unambiguous_cast(self):
        ids=[char.id for char in self.characters]
        if len(ids)!=len(set(ids)):
            raise ValueError('Character reference IDs must be unique.')
        if self.panel.character_ids is not None and not set(self.panel.character_ids).issubset(ids):
            raise ValueError('A visible character has no matching entry in the page cast.')
        return self


class PanelGenerateResponse(BaseModel):
    status: str = Field(default="success")
    panel_number: int
    image_url: str
    revised_prompt: str
    panel_meta: PanelScript
    reference_manifest: List[ReferenceBinding] = Field(default_factory=list, max_length=24)


class ComicComposeRequest(BaseModel):
    title: str = Field(default="漫画")
    panels: List[PanelScript] = Field(..., min_length=4, max_length=12)
    panel_artworks: List[str] = Field(..., min_length=4, max_length=12)
    layout: Literal["vertical", "grid"] = "grid"
    sound_effect_mode: Literal["auto", "none"] = "auto"
    language: Literal["zh", "en"] = "zh"
    style: str = Field(default="realistic_bw")
    status: Literal["success", "demo_preview"] = "success"
    reference_manifest: List[ReferenceBinding] = Field(default_factory=list, max_length=29)

    @model_validator(mode="after")
    def validate_match(self):
        validate_panels(self.panels)
        if len(self.panel_artworks) != len(self.panels):
            raise ValueError("Panel artworks count must match storyboard panel count.")
        return self

class ValidateKeyRequest(BaseModel):
    api_key: str
    platform: str = Field(default="gemini_api")
    project_id: Optional[str] = None
    location: Optional[str] = "global"

class ValidateKeyResponse(BaseModel):
    valid: bool
    message: str
    active_platform: Optional[str] = None


class TurnaroundRequest(BaseModel):
    character_id: str = Field(default="", max_length=100)
    character_name: str = Field(default="角色", max_length=200)
    role_description: str = Field(default="", max_length=20000)
    role_description_en: str = Field(default="", max_length=4000)
    age_stage: str = Field(default="same", max_length=120)
    custom_notes: str = Field(default="", max_length=1000)
    image_base64: str = Field(..., min_length=1)
    style: str = Field(default="realistic_bw")
    api_key: Optional[str] = Field(default=None)
    model: Optional[str] = Field(default="gemini-2.5-flash-image")
    text_model: Optional[str] = Field(default=None)
    platform: str = Field(default="gemini_api")
    project_id: Optional[str] = Field(default=None)
    location: Optional[str] = Field(default="global")


class TurnaroundResponse(BaseModel):
    status: str = Field(default="success")
    image_url: str
    revised_prompt: str
