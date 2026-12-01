import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export interface ReelItemProp {
  name: string;
  priceUzs: number;
  imageFile: string;
}

export interface LookReelProps {
  shopBrand: string;
  lookTitle: string;
  subtitleHook: string;
  totalPriceUzs: number;
  prepay50Uzs: number;
  themeVariant: "editorial_light" | "obsidian_gold";
  audioFile: string;
  collageFile?: string;
  items: ReelItemProp[];
}

const fmt = (n: number): string =>
  Math.round(n)
    .toString()
    .replace(/\B(?=(\d{3})+(?!\d))/g, " ");

export const LookReel: React.FC<LookReelProps> = ({
  lookTitle,
  totalPriceUzs,
  prepay50Uzs,
  audioFile,
  collageFile,
  items,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const safeItems =
    items && items.length > 0
      ? items
      : [{ name: "Kiyim", priceUzs: 400000, imageFile: "" }];

  // 1-qism (0s - 3.1s): @_tima_shop / @stylesh_shop V3.5 Flat-Lay Obzor
  const flatlayFrames = Math.min(94, Math.floor(durationInFrames * 0.38));
  const ctaFrames = Math.min(36, Math.floor(durationInFrames * 0.16));
  const itemsEndFrame = Math.max(flatlayFrames + 18, durationInFrames - ctaFrames);
  const isFlatlayPhase = frame < flatlayFrames;
  const isCtaPhase = frame >= itemsEndFrame;

  // Beat-drop qorayib o'tish effekti
  const beatDropDim = interpolate(
    frame,
    [flatlayFrames - 7, flatlayFrames, flatlayFrames + 7],
    [0, 0.82, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  const remFrames = Math.max(1, itemsEndFrame - flatlayFrames);
  const perItemFrames = Math.max(16, Math.floor(remFrames / safeItems.length));
  const activeIdx = Math.min(
    safeItems.length - 1,
    Math.max(0, Math.floor((frame - flatlayFrames) / perItemFrames))
  );
  const localItemFrame = Math.max(0, (frame - flatlayFrames) - activeIdx * perItemFrames);
  const activeItem = safeItems[activeIdx] || safeItems[0];

  const isClassic =
    (lookTitle || "").toLowerCase().includes("diplomat") ||
    (lookTitle || "").toLowerCase().includes("old money") ||
    (lookTitle || "").toLowerCase().includes("klassik");
  const topHookText = isClassic ? "RASMDA:" : "TRENDA YURGAN LOOKGA\nOBZOR";

  const flatlayZoom = interpolate(frame, [0, flatlayFrames], [0.96, 1.035], {
    extrapolateRight: "clamp",
  });

  const itemScale = spring({
    frame: localItemFrame,
    fps,
    config: { damping: 14, stiffness: 135 },
  });

  return (
    <AbsoluteFill
      style={{
        background: "linear-gradient(180deg, #343438 0%, #232326 100%)",
        fontFamily: "Inter, Segoe UI, Arial, sans-serif",
        padding: "72px 56px 64px 56px",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
      }}
    >
      {/* Haqiqiy viral zvuk / musiqa */}
      {audioFile ? (
        <Audio
          src={staticFile(audioFile)}
          volume={(f) => {
            const fadeIn = interpolate(f, [0, 10], [0.25, 0.95], {
              extrapolateRight: "clamp",
            });
            const fadeOut = interpolate(
              f,
              [Math.max(12, durationInFrames - 18), durationInFrames],
              [0.95, 0.08],
              { extrapolateLeft: "clamp" }
            );
            return Math.min(fadeIn, fadeOut);
          }}
        />
      ) : null}

      {/* Yuqori V3.5 Luxury Brand Badge + Sarlavha */}
      <div
        style={{
          paddingTop: isFlatlayPhase ? 68 : 24,
          textAlign: "center",
          zIndex: 2,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 14,
        }}
      >
        <div
          style={{
            backgroundColor: "rgba(232, 197, 107, 0.14)",
            border: "1px solid rgba(232, 197, 107, 0.45)",
            borderRadius: 999,
            padding: "8px 24px",
            color: "#E8C56B",
            fontSize: 21,
            fontWeight: 800,
            letterSpacing: 2.4,
          }}
        >
          {isFlatlayPhase
            ? "XAN SHOP • V3.5 CAPSULE"
            : isCtaPhase
              ? `TAYYOR ${safeItems.length} QISMLI OBRAZ • AVIA 5–12 KUN`
              : `QISM 0${activeIdx + 1} / 0${safeItems.length} • 100% QC TEKSHIRILGAN`}
        </div>
        <div
          style={{
            color: "#FFFFFF",
            fontSize: isFlatlayPhase ? (isClassic ? 54 : 46) : 40,
            fontWeight: 900,
            letterSpacing: 1.1,
            lineHeight: 1.2,
            whiteSpace: "pre-line",
            textShadow: "0px 4px 18px rgba(0, 0, 0, 0.72)",
          }}
        >
          {isFlatlayPhase ? topHookText : isCtaPhase ? "HOZIR 50% TO'LOV • QOLGANI KELGANDA" : lookTitle.toUpperCase()}
        </div>
      </div>

      {/* O'rta sahna: 1-qismda Barcha Kiyimlar Cutout Flat-Lay, 2-qismda Har bir kiyim yaqin planda */}
      <div
        style={{
          flex: 1,
          minHeight: 0,
          overflow: "hidden",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          position: "relative",
          margin: "24px 0",
        }}
      >
        {isFlatlayPhase || isCtaPhase ? (
          collageFile ? (
            <div
              style={{
                width: "100%",
                height: "100%",
                maxHeight: 1200,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                transform: `scale(${isCtaPhase ? 0.96 : flatlayZoom})`,
              }}
            >
              <Img
                src={staticFile(collageFile)}
                style={{
                  width: "100%",
                  height: isCtaPhase ? "86%" : "100%",
                  objectFit: "contain",
                  filter: "drop-shadow(0px 20px 28px rgba(0, 0, 0, 0.82))",
                }}
              />
              {isCtaPhase && (
                <div
                  style={{
                    marginTop: 18,
                    backgroundColor: "#E8C56B",
                    color: "#111216",
                    borderRadius: 999,
                    padding: "14px 36px",
                    fontSize: 30,
                    fontWeight: 900,
                    letterSpacing: 0.8,
                    boxShadow: "0px 10px 28px rgba(232, 197, 107, 0.35)",
                  }}
                >
                  💬 IZOHDA «+» QOLDIRING — RAZMER TANLAB BERAMIZ!
                </div>
              )}
            </div>
          ) : (
            <div
              style={{
                width: "100%",
                height: "100%",
                maxHeight: 1220,
                minHeight: 0,
                overflow: "hidden",
                display: "grid",
                gridTemplateColumns: safeItems.length === 1 ? "1fr" : "1fr 1fr",
                gridTemplateRows:
                  safeItems.length > 2
                    ? "minmax(0, 1fr) minmax(0, 1fr)"
                    : "minmax(0, 1fr)",
                gap: 24,
                transform: `scale(${flatlayZoom})`,
              }}
            >
              {safeItems.slice(0, 4).map((it, idx) => (
                <div
                  key={idx}
                  style={{
                    minHeight: 0,
                    overflow: "hidden",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    padding: 12,
                    gridColumn:
                      safeItems.length === 3 && idx === 2
                        ? "1 / span 2"
                        : undefined,
                  }}
                >
                  {it.imageFile && (
                    <Img
                      src={staticFile(it.imageFile)}
                      style={{
                        width: "100%",
                        height: "100%",
                        maxWidth: "100%",
                        maxHeight: "100%",
                        objectFit: "contain",
                        filter: "drop-shadow(0px 18px 22px rgba(0, 0, 0, 0.75))",
                      }}
                    />
                  )}
                </div>
              ))}
            </div>
          )
        ) : (
          <div
            style={{
              width: "100%",
              height: "100%",
              minHeight: 0,
              overflow: "hidden",
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              justifyContent: "center",
              transform: `scale(${0.88 + 0.14 * itemScale})`,
            }}
          >
            {activeItem.imageFile && (
              <Img
                src={staticFile(activeItem.imageFile)}
                style={{
                  width: "92%",
                  height: "84%",
                  maxWidth: "92%",
                  maxHeight: "84%",
                  objectFit: "contain",
                  filter: "drop-shadow(0px 26px 32px rgba(0, 0, 0, 0.82))",
                }}
              />
            )}
            <div
              style={{
                marginTop: 24,
                color: "#FFFFFF",
                fontSize: 38,
                fontWeight: 800,
                textShadow: "0px 3px 12px rgba(0, 0, 0, 0.7)",
              }}
            >
              {activeItem.name}
            </div>
          </div>
        )}
      </div>

      {/* Pastki ixcham, ekranni to'smaydigan minimalistik satr */}
      <div
        style={{
          flexShrink: 0,
          backgroundColor: "rgba(18, 18, 21, 0.78)",
          borderRadius: 999,
          padding: "20px 36px",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          border: "1px solid rgba(255, 255, 255, 0.14)",
          zIndex: 2,
        }}
      >
        <div style={{ color: "#F5F5F7", fontSize: 28, fontWeight: 700 }}>
          50% oldindan: <span style={{ color: "#E8C56B" }}>{fmt(prepay50Uzs)} so'm</span>
        </div>
        <div style={{ color: "#BDBDC4", fontSize: 24, fontWeight: 600 }}>
          To'liq: {fmt(totalPriceUzs)} so'm · Izohga «+»
        </div>
      </div>

      {/* Beat-drop transition overlay */}
      {beatDropDim > 0.01 ? (
        <AbsoluteFill
          style={{
            backgroundColor: `rgba(8, 8, 10, ${beatDropDim})`,
            pointerEvents: "none",
            zIndex: 5,
          }}
        />
      ) : null}
    </AbsoluteFill>
  );
};
