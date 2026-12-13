# MedStory Remotion Studio Export (Optional / Superseded Default)

> **Note:** Default production MP4 generation uses the zero-new-dependency shared DOM/SVG renderer (`node scripts/render_storyboard_video.mjs`), which animates the exact same WCAG-audited PWA SVG/D3 visuals without React duplication. Keep `packages/remotion-video` only if you specifically need Remotion Studio timeline scrubbing from `remotion-props.json`.

Renders a 1080×1920 explainer video directly from `remotion-props.json` exported by `export_remotion_video_spec`.

```bash
cd packages/remotion-video
npm install
npx remotion render src/index.ts MedStoryVertical out/medstory.mp4 --props=../../dist/demo/remotion-props.json
```
