# 🍌 KomaBanana 3 · Comic Studio

> **Local Multi-Panel Comic Studio Powered by Gemini Text and Image Models**  
> [English Documentation](README.en.md) | [中文说明文档](README.md)

---

## 📖 Introduction

**KomaBanana 3** is a lightweight, studio-grade **multi-panel comic studio** tailored for social media creators, meme makers, daily life chroniclers, and IP designers.

The workspace uses “分格工坊” as its Chinese masthead and KomaBanana in English, with the tagline “Turn an idea into a story, one panel at a time.” Its header and browser title use the studio's own identity without imitating a weekly publication or displaying fictional issue numbers.

The workspace combines **character references, storyboard editing, panel rendering, local lettering and series management**. Connect Google AI Studio or Vertex AI with your own API key and configure model IDs in the UI. Model availability depends on your platform access and quota.

```mermaid
flowchart LR
    A[Upload Character Selfies] --> B[Character Reference Anchors]
    C[Enter 1-Sentence Idea] --> D[LLM Storyboard: 4 / 6 / 8 / 12 Panels]
    B --> E[Image Model Renders Each Panel]
    D --> E
    E --> F[Local Lettering and Page Composition]
```

---

## ✨ Key Capabilities

1. **Multi-Reference Visual Consistency (Character Anchors)**:
   - Keep up to 12 characters with photos or approved comic portraits. Each page sends only its selected cast references.
   - Reuse character references and verbatim appearance and wardrobe constraints across panels. Inspect the final model output for consistency.
2. **Two-Stage Intelligent Workflow (Script $\to$ Render)**:
   - **Stage 1 (AI Scriptwriter)**: Expands a story prompt into a structured 4 / 6 / 8 / 12-panel storyboard with shot angles, expressions, speech bubbles, and comic onomatopoeia (SFX). Editable right in the browser.
   - **Stage 2 (Rendering and Composition)**: Sends each panel and its character references to the image model, then locally lays out speech bubbles, sound effects and borders. Supports region repairs and individual panel redraws.
3. **A workspace centered on creation**:
   - One compact masthead and an open paper grid use serif titles, actual episode/plate numbers and ink-black primary actions. Hairline rules distinguish the directory, manuscript and artwork.
   - Start with the story and square cast portraits; expand page settings when needed. Portrait photo actions appear on hover or keyboard focus, and stay visible on touch screens. Project management, backups, cleanup and deletion live in their own menus.
4. **Seamless Bilingual Switching (ZH / EN)**:
   - Fully localized interface, presets, tooltips, and status messages with zero-reload toggle.
5. **BYOK Security (Bring Your Own Key)**:
   - Works with standard Google AI Studio API Keys or GCP Gemini Platform (Vertex AI) API Keys.
   - Credentials are stored in browser `localStorage` and sent to the local Python backend to call Google APIs. Includes a connection test.

---

## 🚀 Quick Start

### 1. Requirements
- Python 3.10+
- Dependencies: FastAPI, Uvicorn, Pillow, google-genai, httpx

```bash
# Clone the source
git clone https://github.com/jayson-sheyue/KomaBanana3.git
cd KomaBanana3

# Install dependencies (if not already installed)
python3 -m pip install -r requirements.txt
```

### 2. Launch Local Server
```bash
python3 run.py
```

On macOS, double-click `启动漫画工作台.command`, or run `python3 -m app.launcher`. **Safe automatic reload is enabled by default.** Backend source changes are detected by content. A replacement must become healthy before the server waits for old responses to finish and switches workers. New requests wait during that switch; accepted generation requests are neither cancelled nor replayed. Sequential panel rendering can switch between requests and continue through composition and saving. Invalid new code leaves the old backend available; corrected code is retried automatically. An update banner shows progress or failures without refreshing the browser or touching drafts.

Port 8000 remains online while processing workers change. Backend source is watched; edits to saved work and photos do not trigger reloads. Wait for current tasks to finish before refreshing for frontend JS/CSS updates. The launcher performs a one-time graceful migration from an older server and never stops another app or workspace using the port. Keep its terminal window open. Use `python3 run.py --no-reload` to disable automatic updates; dependency changes, parent environment changes, and changes to the supervisor itself still require restarting the service. Use `http://127.0.0.1:8000/`; opening `static/index.html` as a file shows entry-point guidance instead of a working studio.

Run `python3 -m unittest discover -s tests -p 'test_safe_reload.py'` for reload checks. The opt-in real-process test, `KOMA_LIVE_RELOAD_TEST=1 python3 -m unittest discover -s tests -p 'test_safe_reload_live.py'`, uses a disposable app to check long requests, queuing, failed updates, and bytecode caches, with no model calls.

The terminal will display:
```text
🍌 KomaBanana 3 - 4-Panel Comic Generator Studio
   Powered by Nano Banana 3 / Gemini Platform Image API
================================================================
👉 Local Access URL: http://127.0.0.1:8000
👉 API Docs Swagger: http://127.0.0.1:8000/docs
================================================================
```

Open your browser and visit `http://127.0.0.1:8000`.

---

## 🛠️ Series workspace

1. Create a **series**, then use **Characters** to choose Serial or Anthology, define recurring characters and relationships, and upload reference photos once.
2. In **Story**, enter the episode idea. **Create storyboard** opens the **Storyboard** tab, where scenes, dialogue and ending notes can be edited.
3. Render the episode. Each attempt creates a separate version; use the version selector to return to an earlier render. **Import artwork** adds an existing local image as a version. Failed live requests preserve previous work and show the error.
4. Choose **Add episode** to continue. Serial mode includes up to 12 preceding episode summaries, full panels from the latest 3, and an optional preceding render as a visual reference. Anthology mode reuses the cast and world without sending earlier plots or images. References improve continuity but do not guarantee identical appearances.

In Serial mode, each entry can represent a page, with titles such as “Chapter 1 P01 | Outside the classroom.” The selected panel count defines a page layout; a chapter or scene can span many pages. The director preserves pauses, gestures, unfinished conversations and unresolved conflict without requiring a twist, joke or resolution on every page. Supply only the intended page beat rather than an entire chapter outline. Serial storyboards use neutral panel labels; Anthology retains the setup/build-up/twist/punchline structure.

5. Changes autosave after a short pause. Wait for **Saved locally** before closing. Open the **Project** menu and use **Export backup** to download a complete `.koma.json`; **Import** creates a new series without overwriting the original. If another window saved first, export the pending draft or choose **Save a copy**.

The layout keeps episodes on the left, the editor in the center and artwork on the right. The story and cast come first, with **Style & page settings** collapsed. Use the episode list’s **⋯** menu to move an episode up or down. Episodes and artwork have separate **⋯** action menus. Short version labels keep the artwork toolbar compact; **Version details** holds model and reference information. **Fit page** shows the whole strip; uncheck it to read at full width. The layout stacks on narrow screens. Chinese and English use the same saved work.

Works are stored in `data/series.sqlite3` on the computer running Python, independently of browser storage. Set `KOMA_DATA_DIR` to change the directory before launching. Creative backups exclude API settings and keys. Keep this local app bound to `127.0.0.1`; it has no multiuser login. The UI and API use the same origin.

Current limits: 100 episodes per series, 20 artwork versions per episode, 12 recurring characters, character uploads below 8 MB, imported artwork below 16 MB, and a 1 GiB project/backup limit. Recurring customers and other supporting roles should share a fixed character entry and approved portrait across pages; a temporary-role label alone supplies no visual identity anchor. Split larger works into separate series. The existing Imagen flow does not accept previous-episode images; use a Gemini image model or uncheck that reference.

Without a configured key, script and artwork generation are explicitly labeled layout examples. No AI request is made. With credentials, failures are reported rather than silently returning a sample story.

For an old page that is still open: save its artwork before closing, reselect the character photos once in the new series and use **Import artwork** for the downloaded render. The old version did not persist drafts automatically.

---

## Face anchors and character consistency

In **Characters**, choose **Set face anchor** and select one clear face from the existing photo or turnaround sheet, including its hairline, ears and chin. Drag a region or enter X / Y / W / H coordinates. Cropping runs locally without a model request and preserves the original reference. Face anchors are saved and included in creative backups.

Each panel uses only its declared visible cast. An anchored character sends both the approved face crop and full reference: the crop supplies facial geometry and apparent age; the full image supplies hair, costume and alternate angles. Style directions change rendering without recasting the face. **Version details** lists face anchors actually attached to the request.

Replacing the character image or applying a new age-stage turnaround clears the old anchor. An episode-specific photo temporarily overrides both the library photo and its face anchor, preventing an older identity from leaking into a different age stage. Resetting the episode photo restores the library anchor. Existing projects remain compatible without anchors.

An anchored visible character adds one image input, which may increase input usage without increasing the number of generation requests. A panel exceeding 14 reference inputs is rejected rather than silently dropping images. [Google documents](https://aistudio.google.com/docs/image-generation#limitations) that Gemini 2.5 Flash Image works best with up to three input images; for anchored group shots, choose a model supporting more character references in Settings. The app never switches it automatically. These are reference constraints, not a guarantee of identical faces; inspect newly generated artwork. Existing versions remain unchanged until redrawn.

Workflow references: [Runway character references](https://help.runwayml.com/hc/en-us/articles/40042718905875-Creating-with-Gen-4-Image-References), [Midjourney identity and style references](https://docs.midjourney.com/hc/en-us/articles/36285124473997-Omni-Reference), and [Google character reference assets](https://codelabs.developers.google.com/gemini-consistent-imagery-notebook). This app uses the configured Gemini integration; it does not send another provider's reference-weight parameters to Gemini.

## Panel counts, balloons and automatic sounds

- **Reorder episodes**: select an episode in the left rail, then use **↑ Move up / ↓ Move down**. Position numbers update immediately and the order is saved across reloads and backups. Titles, chapter assignments, storyboards and artwork move with the episode. Boundary moves and reordering during generation are disabled. Collected editions retain chapter order and use the updated episode order within each chapter.
- Choose **4 / 6 / 8 / 12 panels** in Story. New episodes default to 8; existing four-panel work keeps its count. Grid layouts use 2×2, 2×3, 2×4 and 3×4 arrangements. Single-column strips remain available. More panels leave less room for detail and text.
- Changing the selection takes effect when regenerating the storyboard. Existing panels and renders are retained. Rendering follows the actual storyboard count, and incorrect model counts fail explicitly.
- **Page wardrobe consistency**: storyboard generation defines one fixed outfit per character and repeats it in each appearance. Initial panel rendering, resumed rendering, and individual redraws share the same page wardrobe lock, which takes priority over conflicting scene or photo clothing. Camera angles, lighting, rain, and dirt should not cause costume changes. Older drafts use each character's first appearance and traits as shared clothing anchors; regenerate the storyboard to obtain a concrete outfit table. Existing images need rendering again, and model output still needs visual review.
- **Original appearance excerpts in every episode**: age, face, skin, build, hair, eyewear, clothing, fabric, colors, and accessories are collected as verbatim excerpts for each character, even when stated only once. This supports descriptions before or after a name, parenthetical profiles, colon lists, scattered sentences, and temporary characters. Each excerpt must occur exactly in the original prompt: formatting differences are aligned back to the source, while paraphrased or invented quotations are removed and original appearance clauses are restored locally. Quotation corrections retain already generated panels and do not call the model again. All excerpts accompany that character's visible panels and image prompts, surviving translation, saving, and individual redraws. Absent actors are not added, and dialogue remains unchanged. Regenerate existing storyboards to apply this behavior; actual model artwork still needs visual review.
- Each panel can contain multiple balloons with separate **speaker, type and actual text**. Speech tails point to speakers; cloud-shaped thought balloons use small bubble trails. Whisper and shout styles are also supported. Speaker/type metadata is explicitly excluded from visible lettering.
- Enter only actual words, without name or “inner monologue” prefixes. Common legacy prefixes are migrated into balloon metadata; original source fields remain in backups. Existing image pixels are unchanged; render a new version to apply the rules.
- Onomatopoeia is chosen automatically from scene action and ambience, with silence allowed. There is no required per-panel sound field. Select **No sound lettering** when desired.
- Final counts, balloon routing and lettering still depend on the image model. Offline previews verify layout only, not real model lettering quality.

Image requests pass an aspect ratio derived from count and layout, following the [official image-generation documentation](https://docs.cloud.google.com/gemini/platform/models/capabilities/image-generation). Model and resolution are not changed automatically.

## GCP API key authentication and troubleshooting

For a key created in GCP Console → Credentials and bound to a service account, select **Google Cloud Gemini Platform (Vertex AI API Key)** and enter the target project ID and region (for example, `global`). Check that the key's API restrictions allow `aiplatform.googleapis.com` and that the bound SA has the required IAM permissions on the target project. Enabling the API and granting SA permissions are separate requirements. Key prefixes such as `AIza` or `AQ` do not determine the platform.

For Express mode, leave the project ID blank to use the global projectless endpoint. The backend also supports `GOOGLE_CLOUD_PROJECT` / `GOOGLE_CLOUD_LOCATION`. With no project in the request or environment, neither project nor location is passed to the SDK, avoiding a `projects/None/locations/global` resource path. `.env.example` documents variables only; the launcher does not automatically load `.env`.

The connection test calls only `gemini-2.5-flash:countTokens` on the selected API. It never switches platforms or substitutes model listing for validation. A `GET /publishers/google/models ... not allowed by policy` error does not establish that the key cannot call inference methods. Failures retain the original error with hints for permissions, API restrictions, quota, models and networking. Success confirms token counting only; image model access, capability and quota are checked during generation.

Official references: [SA-bound authorization keys](https://docs.cloud.google.com/docs/authentication/api-keys#authorization-keys), [Express and project-scoped endpoints](https://docs.cloud.google.com/gemini/platform/models/start/express-mode/overview), [Google Gen AI Python SDK](https://googleapis.github.io/python-genai/).

If an independent diagnostic succeeds but the web service returns `Request to POST ... not allowed by policy`, check the server process's inherited `HTTP_PROXY` / `HTTPS_PROXY`. A restricted development environment may reject requests through a policy proxy. Run `python3 run.py` from a normal terminal while preserving any organization-required proxy settings. Do not change GCP IAM or disable security policies based only on this error. Restart the entire service after changing its parent environment; code reloads still inherit the original proxy environment.

## Region repairs, chapter covers and collected editions

API Key Settings provides separate text and image model controls. The text model input accepts suggestions or a custom model ID; it keeps the existing `gemini-2.5-flash` default and persists per browser. Both storyboard generation and director revisions pass that exact ID to the backend and SDK, without switching models. The editor displays the model for the next text task; changing it does not regenerate existing scripts. The model must support text and JSON output on the selected platform/project. The key connection test does not verify access to that model.

- **Delete episodes** using the button above the editor. Review the scope before permanently deleting the story, storyboard and all renders, without a trash bin. Export a backup first if needed. Shared cast photos and other episodes remain; at least one episode must stay. Deletion waits for generation to finish. Pages used as book style, chapter identity or approved actor references require changing or removing those references in Chapters & publishing first.
- **Bulk delete future drafts**: select the episode you are editing, then use Bulk delete drafts in the rail. Eligible later drafts are preselected; uncheck any to keep. Current/earlier episodes, pages with any render versions and reference sources stay protected. The entire selection is revalidated before permanently deleting and saving. Chapters and shared cast photos remain.

- **Whole-page director notes**: describe changes once in Storyboard, then generate a revision proposal using the script model. Review each before/after panel and apply only selected changes. Uncheck Preserve dialogue when changing spoken wording. Notes and pending proposals persist; opening them from the inbox does not call the model again. Camera fields and panel order are editable, with an optional keep-panel flag. Anonymous backgrounds, explicit narration and exact screen/sign text have separate fields under Advanced.
- Applied revisions have one undo. Later manual edits block stale proposals and unsafe undo. Changing panel count requires unlocking kept panels and reviewing the entire replacement; existing artwork remains untouched.
- **Automatically reuse approved character designs (new-page default)** prioritizes an explicitly pinned base on this page, then the chapter's approved full-page reference, then a source page of an approved chapter character design. A same-page source is redrawn; another page supplies actor continuity for the new storyboard, without repeating its scenes. Original photos and chapter actor designs remain attached. The UI previews the source and render manifests record the actual source page, version and use. Unreviewed new renders never become baselines automatically. Other ages need their own chapter approval; otherwise they use original photos and chapter designs without borrowing an adult full-page source.
- **Redraw an accepted version** also allows manually selecting satisfactory artwork from this page as its editable base. It never substitutes the latest render automatically, and omits duplicate previous/style full-page references. Output is a new version with source provenance; this is not a deterministic face lock. Inspect model output, and prefer local exact lettering for small text-only corrections.

While generation runs, navigate within the current work, edit/save other pages, inspect older render versions and open the task inbox. The source page is temporarily read-only; shared cast/style settings and switching works remain locked, with one generation at a time. Each task snapshots its inputs and saves only to its source page without replacing another page's editor or preview. Use View in the inbox to return. Reloading or closing the tab can still interrupt result reception; wait for the current task to finish before reloading for an update.

- **Approved character designs**: in Repair region, crop a single actor from an accepted page, select the character and save the design. This crops and saves locally without a model call. Subsequent requests in this chapter bind both the original photo and the approved comic adaptation to that character ID. Chapters & publishing shows thumbnails and source page/version, with a remove-lock action. Designs stay pinned, never follow the newest render automatically, and are not inherited by other chapters or ages. Covers and AI repairs use only the selected cast's designs too.
- Image rendering uses page cast scope, the reviewed storyboard and visual references, excluding the full life history and old dialogue. Per-panel recurring IDs and temporary-role lists specify exact actor counts. Render manifests separately record original photos and approved designs actually sent; these records are not face-similarity validation.
- Reference roles are labeled by character ID, following [Google's image generation guidance](https://docs.cloud.google.com/gemini/platform/models/capabilities/gemini-image-generation-best-practices). Passing a request or regression check does not prove character resemblance; inspect generated output.

- **Repair region** in the artwork toolbar opens a rectangle selector with pixel coordinates and fit/100%/200% zoom. Enter the correction; only that crop is sent for editing and pasted back. Decoded pixels outside the rectangle remain unchanged. Each repair is a new version with its source version recorded. Inspect seams and edited content. Static images up to 25 MP are supported; animated repairs are rejected.
- Selections must cover at least 16×16 original pixels; a 1×1 click cannot submit a model request. Identical returned crop pixels fail instead of creating a success version. Both the repair dialog and main preview show the new version, with a changed-pixel count; further repairs start from this result. Pixel changes alone do not prove the requested semantic correction.
- **Exact lettering** typesets the supplied text locally without calling a model. Select only the text rectangle inside a white balloon, avoiding its border, tail and artwork. The selection becomes white with exact black text; leave the text empty to erase it. Outside pixels remain unchanged. This mode does not detect balloon boundaries or restore complex backgrounds. Update the storyboard dialogue too, so a later full-page generation uses the new wording.
- **Chapters & publishing** manages chapter titles, order, book covers and chapter title pages. Existing chapter markers are inferred; individual pages can be reassigned in Story. Enter a title, optional subtitle and scene/character period. Cover versions are separate; the app typesets exact titles using local fonts. Chinese titles require PingFang or Noto Sans CJK.
- **Fixed anchors** use the earliest final book artwork for style and manually selected chapter identity designs, instead of continually drifting with the last page. Pin a preferred style version from the toolbar, or choose any existing final version as the book/chapter anchor in Publishing. No identity design is inferred automatically from unreviewed pages. Share a manually confirmed identity anchor across chapters of the same period and add linework/palette rules. Photos are primary for faces, hair and eyewear; explicit scene age and clothing take precedence. These references add image input usage and cannot guarantee identical output.
- **Collected editions** export selected chapters as self-contained offline HTML with paged/scroll modes, chapter navigation and arrow shortcuts. Missing pages block export unless explicitly skipped. Chapter and page order are retained; only selected final artwork is included, not layout previews. Optional book/chapter covers are included. No API keys, raw cast photos or script prompts are embedded. Editable backups remain `.koma.json` files.

Repairs, covers and fixed image references require the selected **Gemini image model**. The current Imagen flow cannot use these inputs and never silently changes models. Missing credentials never produce fake successful cover/repair artwork. [Official Gemini editing reference](https://docs.cloud.google.com/gemini/platform/models/capabilities/gemini-edit-images). Tasks report to the inbox. Chapters, covers, anchors and repair provenance survive project backup/import; older backups remain supported. Refresh other studio windows after updating.

New comic versions record and display the actual attached character references, including image-byte SHA-256 fingerprints in backups. This is request evidence, not proof that the model followed the image. Legacy, imported and repaired artwork has no original transmission manifest; the app does not invent one. Unreadable character photos stop generation rather than being silently omitted.

**Cast for this episode** controls original cast photos sent for storyboards, rendering and region repairs. List temporary roles separately; someone mentioned only in messages or phone calls need not be selected. Each storyboard panel has **Visible cast in this panel** checkboxes that bind exact character IDs; scenery and temporary-only panels can have no recurring cast selected. Unselected IDs and dialogue assigned to excluded recurring characters block generation while preserving the existing work. Legacy pages without a scope retain the original shared-cast behavior until reviewed. Covers have their own cast selection.

## Task inbox

The header’s **Tasks** button opens an inbox that tracks storyboard generation, image rendering, autosave, imports, copies and backup exports with stages, elapsed time and links to the relevant page. Generation is complete only after saving succeeds. Waiting stages are shown instead of invented percentages, and autosave updates are coalesced per series.

The latest 40 status records stay in this browser without credentials, full prompts or images. After a reload or close, unfinished requests are marked unconfirmed; they are never resubmitted automatically, and background execution is not guaranteed. **View** opens the related series page. **Clear finished** keeps running tasks. Export status means the file was handed to the browser; confirm it in Downloads.

## 🧪 Testing

Run the automated contract and rendering test suite:
```bash
python3 -m unittest discover -s tests -v
node --test tests/test_*ui.js tests/test_task_inbox.js tests/test_book_reader.js  # Node.js 18+, frontend and reader regression checks
```

---

## 📄 License

MIT License.

## Source and personal data

The application source is available under the MIT license. Bring your own API key; model calls may incur charges. Character photos, stories, artwork and backups stay in your local workspace and are not distributed with the source. Git ignores `data/`, environment files, databases and `.koma.json` backups. Review personal data before sharing a full workspace folder.
