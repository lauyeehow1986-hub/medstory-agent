import React from "react";
import { Composition } from "remotion";
import { MedStoryVertical } from "./MedStoryVertical";
import type { MedStoryVideoProps } from "./types";

const defaultProps: MedStoryVideoProps = {
  composition_id: "MedStoryVertical",
  width: 1080,
  height: 1920,
  fps: 30,
  duration_in_frames: 900,
  locale: "en",
  direction: "ltr",
  title: "MedStory Patient Video Preview",
  grade_certainty: "high",
  review_status: "ai_draft",
  icon_array_100: {
    control_events_per_denom: 21,
    treatment_events_per_denom: 16,
    events_prevented_per_denom: 5,
    plain_delta_sentence: "5 fewer people out of 100 had a major setback.",
  },
  disclaimer: "Plain-language study summary. Always talk with your doctor before changing treatment.",
  source_url: "https://pubmed.ncbi.nlm.nih.gov/31535829/",
  scenes: [
    {
      scene_index: 0,
      act_key: "act_vs_wait_100_people",
      heading: "Out of 100 People: Acting vs. Waiting",
      caption: "5 fewer people in 100 had a major heart setback.",
      start_frame: 0,
      duration_frames: 900,
      visual_type: "icon_array_100",
      highlight_stat: "16 vs 21 in 100",
    },
  ],
};

export const RemotionRoot: React.FC = () => (
  <Composition
    id="MedStoryVertical"
    component={MedStoryVertical}
    durationInFrames={defaultProps.duration_in_frames}
    fps={30}
    width={1080}
    height={1920}
    defaultProps={defaultProps}
    calculateMetadata={({ props }) => ({
      durationInFrames: props.duration_in_frames || 900,
      fps: props.fps || 30,
      width: props.width || 1080,
      height: props.height || 1920,
    })}
  />
);
