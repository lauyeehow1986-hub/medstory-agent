import React from "react";
import { AbsoluteFill, Sequence } from "remotion";
import type { MedStoryVideoProps } from "./types";

const MiniIconGrid: React.FC<{ ctrl: number; tx: number }> = ({ ctrl, tx }) => {
  const prevented = Math.max(0, ctrl - tx);
  const cells = Array.from({ length: 100 }, (_, i) => {
    const r = Math.floor(i / 10);
    const c = i % 10;
    const cx = 24 + c * 44;
    const cy = 24 + r * 44;
    if (i < tx) {
      return <rect key={i} x={cx - 13} y={cy - 13} width={26} height={26} fill="#a62639" stroke="#181c20" strokeWidth={2} />;
    }
    if (i < tx + prevented) {
      return <polygon key={i} points={`${cx},${cy - 15} ${cx + 15},${cy} ${cx},${cy + 15} ${cx - 15},${cy}`} fill="#0b6e4f" stroke="#181c20" strokeWidth={2} />;
    }
    return <circle key={i} cx={cx} cy={cy} r={12} fill="#dbe4ee" stroke="#404852" strokeWidth={2} />;
  });
  return (
    <svg width={460} height={460} viewBox="0 0 460 460">
      {cells}
    </svg>
  );
};

export const MedStoryVertical: React.FC<MedStoryVideoProps> = (props) => {
  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#fbf8f1",
        color: "#181c20",
        fontFamily: "system-ui, -apple-system, sans-serif",
        direction: props.direction,
        padding: 64,
        justifyContent: "space-between",
      }}
    >
      {/* Header badge */}
      <div>
        <div style={{ fontSize: 30, fontWeight: 700, color: "#0b4f8c", textTransform: "uppercase" }}>
          MedStory Patient Brief · GRADE: {props.grade_certainty}
        </div>
        <h1 style={{ fontSize: 58, lineHeight: 1.2, marginTop: 18 }}>{props.title}</h1>
      </div>

      {/* Timed Scenes */}
      {props.scenes.map((scene) => (
        <Sequence key={scene.scene_index} from={scene.start_frame} durationInFrames={scene.duration_frames}>
          <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: 64 }}>
            <div
              style={{
                width: "100%",
                backgroundColor: "#ffffff",
                border: "4px solid #0b4f8c",
                borderRadius: 28,
                padding: 48,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                gap: 28,
              }}
            >
              <div style={{ fontSize: 42, fontWeight: 700, color: "#0b4f8c", textAlign: "center" }}>
                {scene.heading}
              </div>
              {scene.visual_type === "icon_array_100" && (
                <MiniIconGrid
                  ctrl={props.icon_array_100.control_events_per_denom}
                  tx={props.icon_array_100.treatment_events_per_denom}
                />
              )}
              {scene.highlight_stat && (
                <div style={{ fontSize: 44, fontWeight: 800, color: "#0b6e4f" }}>{scene.highlight_stat}</div>
              )}
              {/* High-contrast burnt-in WCAG 2.2 AA caption bar */}
              <div
                style={{
                  width: "100%",
                  backgroundColor: "#181c20",
                  color: "#ffffff",
                  padding: "24px 32px",
                  borderRadius: 16,
                  fontSize: 38,
                  lineHeight: 1.35,
                  textAlign: "center",
                }}
              >
                {scene.caption}
              </div>
            </div>
          </AbsoluteFill>
        </Sequence>
      ))}

      {/* Footer disclaimer */}
      <div style={{ fontSize: 24, color: "#404852", borderTop: "2px solid #b8afa0", paddingTop: 18 }}>
        {props.disclaimer}
      </div>
    </AbsoluteFill>
  );
};
