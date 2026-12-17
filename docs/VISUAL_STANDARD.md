# Visual quality standard

## Output and technical floor
1920×1080, 16:9, 30 fps, H.264 (CRF 18, `medium`), BT.709 tagged, AAC 192 kbps, MP4 with faststart.
Do not upscale 24 fps material and call it 30 fps motion. Shorts are rendered natively at 1080×1920.

## Source selection and internal provenance
Choose the visual method shot by shot according to narrative need, scientific accuracy, quality and available material:
- `REAL_PHOTO`: camera image from a spacecraft, telescope or astronaut.
- `REAL_VIDEO`: authentic recorded footage.
- `PROCESSED_DATA`: measurements rendered as images, composites, maps or false-colour data.
- `SCIENTIFIC_CGI`: scientific visualization or simulation.
- `ARTIST_CONCEPT`: an artist's depiction of something not directly observed.
- `OUR_CGI`: original graphics, diagrams, charts or Blender/3D scenes.
- `GENERATED_VISUAL`: internally tracked generated illustrative image/video.

There is no fixed percentage or quota for generated visuals. Do not select a source type merely to satisfy a ratio. Generated visuals are not archival evidence: never present them as a real spacecraft/telescope photograph or direct observation. Keep provenance in episode data and asset manifests; do not show an AI-specific label in the video or add an AI-specific on-screen badge. Where context is needed, use a neutral chapter-card description such as “Illustration” or “Digital reconstruction”.

Real images, scientific data and authentic footage remain important evidence sources when they best serve the scene. A generated or reconstructed shot may be preferable when a real camera image cannot exist or when a controlled cinematic explanation is needed. State uncertainty accurately and do not invent scientific detail for visual impact.

## Cinematic quality bar
Every shot must be designed, not merely filled with an image:
- **Composition:** deliberate subject placement, readable silhouette, foreground/midground/background separation and clear visual hierarchy.
- **Lighting:** coherent key/rim/fill logic, physically plausible illumination where applicable, controlled highlights and preserved shadow detail.
- **Depth and scale:** credible scale cues, atmospheric perspective where appropriate, spatial depth and camera movement that communicates the subject.
- **Camera language:** motivated establishing shots, fly-throughs, orbits, close-ups and reveals; movement must serve the story rather than decorate it.
- **Continuity:** the same object, planet, spacecraft or environment must retain consistent shape, colour, lighting direction, scale and design across connected shots.
- **Photorealism where appropriate:** avoid plastic, toy-like, painterly or obviously synthetic appearance when a scene is meant to look photographic. Artist concepts and explanatory diagrams should remain clearly designed as such rather than falsely photorealistic.
- **Scientific integrity:** orbital geometry, relative scale, lighting, planetary features and physical behaviour must not be fabricated. If a visual is illustrative or uncertain, the narration and source notes must not imply direct observation.

A high pixel count does not rescue weak composition, incorrect lighting, implausible physics or inconsistent assets.

## Resolution and asset quality
- Stills used with camera motion: ≥ 2560 px wide (warn below), ≥ 3840 px preferred. < 1280 px is an error.
- Download the original/largest available file when licensing and access permit; do not use a small preview when a suitable original exists.
- Videos: ≥ 1080p; 30 or 60 fps preferred; clip must be at least as long as its shot (otherwise the last frame freezes).
- Panoramas are useful for deliberate wide pans. Do not crop away essential scientific context simply to fill the frame.

## Camera and transitions
- Follow the current documentary camera contract in `AGENTS.md`: constant linear motion, subtle float ≤ 0.004, hard cuts by default, dissolves only for a change of time or place.
- No shake, no `zoompan`. Parallax is limited to a single body on black space (`layer: body`); never apply it to limb/plume photos or ringed planets.
- Use a motivated focus point. Every camera move must preserve the subject and avoid exposing image edges.
- Existing mixed format remains a flexible creative guide: combine 3D fly-throughs with authentic imagery and data where the subject benefits. Do not force a shot ratio at the expense of story or evidence.

## On-screen graphics and chapter cards
- No corner labels, persistent HUDs, or AI-specific labels.
- Use the existing fading top-left chapter card only at chapter starts. It may contain the brand, chapter title, short subtitle and a small neutral source description (for example, “Photo · NASA/JPL” or “Illustration · Cosmic Storyline”); it fades out completely.
- Keep other on-screen text sparse and readable. Text must add information, not decorate the frame.

## Credits and licences
Every externally sourced asset must have its own source URL, credit and licence/reuse check. Copy required credit wording from the item's own page and set `credit_verified: true` only after checking that page. Do not imply NASA/ESA endorsement. Internal generated visuals and original CGI do not need an external archive credit, but their provenance must remain recorded in project data.
