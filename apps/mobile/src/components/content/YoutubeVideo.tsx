import React from "react";
import { LayoutChangeEvent, View, ViewStyle } from "react-native";
import YoutubePlayer from "react-native-youtube-iframe";

import { AnalyticsEvent, track } from "../../analytics";

/** The 11-character YouTube id from a watch, youtu.be, embed or /v/ link, or null. */
export const extractYoutubeVideoId = (url: string): string | null => {
  const regExp =
    /^.*((youtu.be\/)|(v\/)|(\/u\/\w\/)|(embed\/)|(watch\?))\??v?=?([^#&?]*).*/;
  const match = (url ?? "").match(regExp);
  return match && match[7].length === 11 ? match[7] : null;
};

interface YoutubeVideoProps {
  url: string;
  /** Fixed height. Without it the player is 16:9 of the width it is given. */
  height?: number;
  style?: ViewStyle;
}

/**
 * A YouTube video that plays in place. Nothing autoplays: she taps the frame to start.
 * Used by the article screen and, under a suggested video card, in the chat (BUG-030).
 */
const YoutubeVideo: React.FC<YoutubeVideoProps> = ({ url, height, style }) => {
  const [playing, setPlaying] = React.useState(false);
  const [width, setWidth] = React.useState(0);
  const videoId = extractYoutubeVideoId(url);

  const onStateChange = React.useCallback(
    (state: string) => {
      if (state === "ended") {
        setPlaying(false);
        track(AnalyticsEvent.VIDEO_COMPLETED, { content_id: videoId ?? url });
      } else if (state === "playing") {
        track(AnalyticsEvent.VIDEO_STARTED, { content_id: videoId ?? url });
      }
    },
    [videoId, url],
  );

  if (!videoId) return null;

  const onLayout = (e: LayoutChangeEvent) =>
    setWidth(e.nativeEvent.layout.width);
  const shownHeight = height ?? (width ? Math.round((width * 9) / 16) : 0);

  return (
    <View
      style={[{ overflow: "hidden" }, style]}
      onLayout={onLayout}
      testID="youtube-video"
    >
      {shownHeight > 0 && (
        <YoutubePlayer
          height={shownHeight}
          play={playing}
          videoId={videoId}
          onChangeState={onStateChange}
        />
      )}
    </View>
  );
};

export default YoutubeVideo;
