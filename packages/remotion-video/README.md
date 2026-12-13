# MedStory Remotion 9:16 Vertical Video Bridge

Renders a 60-second, WCAG-captioned 1080×1920 explainer video directly from the `remotion-props.json` exported by `export_remotion_video_spec`.

```bash
cd packages/remotion-video
npm install
npx remotion render src/index.ts MedStoryVertical out/medstory.mp4 --props=../../dist/demo/remotion-props.json
```
