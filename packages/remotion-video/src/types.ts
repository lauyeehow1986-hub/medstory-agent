export interface MedStoryVideoScene {
  scene_index: number;
  act_key: string;
  heading: string;
  caption: string;
  start_frame: number;
  duration_frames: number;
  visual_type: string;
  highlight_stat: string;
}

export interface MedStoryVideoProps {
  composition_id: string;
  width: number;
  height: number;
  fps: number;
  duration_in_frames: number;
  locale: string;
  direction: "ltr" | "rtl";
  title: string;
  grade_certainty: string;
  review_status: string;
  icon_array_100: {
    control_events_per_denom: number;
    treatment_events_per_denom: number;
    events_prevented_per_denom: number;
    plain_delta_sentence: string;
  };
  disclaimer: string;
  source_url: string;
  scenes: MedStoryVideoScene[];
}
