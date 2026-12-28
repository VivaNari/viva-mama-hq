import { useCallback, useRef, useEffect } from "react";
import EventSource from "react-native-sse";
import Toast from "react-native-toast-message";

import { CHAT_SESSION_URL } from "../constants/endpoints";
import {
  FlowType,
  IAiMessage,
  ISSEMessageData,
  MessageEventType,
  ChatAction,
} from "../types/chat.types";
import { SSE_RECONNECT_DELAY_MS, MAX_SSE_RETRIES } from "../constants/chat";
import { chatLogger } from "../utils/logger";
import { isConnectGreeting } from "../utils/messageHelpers";
import {
  AnalyticsEvent,
  latencyBucket,
  recordError,
  track,
} from "../analytics";

interface UseChatSessionProps {
  flowType: FlowType | null;
  flowSlug: string | null;
  userToken: string | null;
  dispatch: React.Dispatch<ChatAction>;
  onMessageReceived: (message: IAiMessage) => Promise<void>;
  onFlowComplete: (flowType: FlowType) => Promise<void>;
  hasExistingMessages: boolean;
  /** Her chatbot turn could not be answered (`ai_error`). */
  onTurnError?: (data: ISSEMessageData) => void;
  /** A reply gave her question back (a refused or unreadable file). */
  onQuotaChanged?: () => void;
}

interface UseChatSessionReturn {
  connect: () => void;
  disconnect: () => void;
  isConnected: boolean;
}

export const useChatSession = ({
  flowType,
  flowSlug,
  userToken,
  dispatch,
  onMessageReceived,
  onFlowComplete,
  hasExistingMessages,
  onTurnError,
  onQuotaChanged,
}: UseChatSessionProps): UseChatSessionReturn => {
  const eventSourceRef = useRef<EventSource | null>(null);
  const retryCountRef = useRef(0);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  /**
   * When the stream was opened, used to bucket how long the first AI message
   * took to arrive. Perceived slowness in the assistant is the kind of thing
   * users abandon over but never report.
   */
  const connectedAtRef = useRef<number | null>(null);
  // Read inside the SSE handler, which is not rebuilt on every new message.
  const hasExistingMessagesRef = useRef(hasExistingMessages);
  hasExistingMessagesRef.current = hasExistingMessages;


  const clearReconnectTimeout = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }
  }, []);

  const disconnect = useCallback(() => {
    clearReconnectTimeout();

    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }

    dispatch({ type: "SET_CONNECTION_STATUS", payload: "disconnected" });
    chatLogger.debug("SSE disconnected");
  }, [clearReconnectTimeout, dispatch]);

  const handleMessage = useCallback(
    async (data: ISSEMessageData) => {
      switch (data.type) {
        case MessageEventType.END_FLOW:
          // Display the end flow message if present
          if (data.text) {
            const endMessage: IAiMessage = {
              type: "ai",
              id: data.id || `end-flow-${Date.now()}`,
              flowInstanceId: data.flowInstanceId || "",
              text: data.text,
              options: [],
              timestamp: Date.now(),
              uuid: data.uuid || "",
            };
            await onMessageReceived(endMessage);
          }

          dispatch({ type: "SET_FLOW_COMPLETE", payload: true });
          if (data.flowType) {
            await onFlowComplete(data.flowType);
          }
          disconnect();
          break;

        case MessageEventType.ERROR:
          dispatch({
            type: "SET_ERROR",
            payload: data.message || "An error occurred",
          });
          Toast.show({
            type: "error",
            text1: "Error",
            text2: data.message || "An error occurred",
            position: "bottom",
          });
          break;

        case MessageEventType.AI_ERROR:
          onTurnError?.(data);
          if (data.quota) onQuotaChanged?.();
          break;

        case MessageEventType.AI_MESSAGE:
          if (!data.id || !data.text) {
            chatLogger.warn("Received incomplete AI message", data);
            return;
          }

          // BUG-001: an older server sends the greeting again on every reconnect.
          // Showing it mid-chat looked like a reset, so a repeat is dropped.
          if (hasExistingMessagesRef.current && isConnectGreeting(data)) {
            chatLogger.debug("Ignoring repeated greeting on reconnect");
            return;
          }

          const aiMessage: IAiMessage = {
            type: "ai",
            id: data.id,
            flowInstanceId: data.flowInstanceId || "chatbot",
            text: data.text,
            educationalMessage: data.educationalMessage,
            whyThisMatters: data.whyThisMatters,
            options: data.options || [],
            nodeType: data.nodeType,
            timestamp: Date.now(),
            uuid: data.uuid || "",
            sessionId: data.sessionId || "",
            conversationId: data.conversationId || "",
            suggestedExperts: data.suggestedExperts || [],
            suggestedContents: data.suggestedContents || [],
            suggestCounsellor: data.suggestCounsellor === true,
            suggestHistory: data.suggestHistory === true,
            pendingLogs: data.pendingLogs || [],
            replyTo: data.replyTo ?? null,
          };

          if (data.quota) onQuotaChanged?.();
          if (data.attachment && data.attachment.verdict !== "ANALYZED") {
            track(AnalyticsEvent.CHAT_ATTACHMENT_REJECTED, {
              reason_code: data.attachment.reasonCode || data.attachment.verdict,
            });
          }

          // A typed "yes"/"no" answered an earlier card: update it in place.
          if (data.updatedPendingLogs) {
            dispatch({ type: "UPDATE_PENDING_LOGS", payload: data.updatedPendingLogs });
          }

          // Measured from the last outbound moment we know about (stream open or
          // the previous reply), then reset so each turn is timed independently.
          if (connectedAtRef.current !== null) {
            track(AnalyticsEvent.CHAT_RESPONSE_RECEIVED, {
              flow_type: flowType ?? undefined,
              latency_bucket: latencyBucket(Date.now() - connectedAtRef.current),
            });
          }
          connectedAtRef.current = Date.now();

          await onMessageReceived(aiMessage);
          break;

        default:
          chatLogger.warn("Received unknown message type", data);
          Toast.show({
            type: "error",
            text1: "Unexpected Response",
            text2: "Please refresh and try again",
            position: "bottom",
          });
      }
    },
    [dispatch, disconnect, onFlowComplete, onMessageReceived, flowType, onTurnError, onQuotaChanged],
  );

  const connect = useCallback(() => {
    if (!flowType || !flowSlug || !userToken) {
      chatLogger.warn("Cannot connect: missing required params");
      return;
    }

    // Disconnect existing connection
    disconnect();

    dispatch({ type: "SET_CONNECTION_STATUS", payload: "connecting" });

    if (!hasExistingMessages) {
      dispatch({ type: "SET_LOADING", payload: true });
    }

    // Chatbot only. Guided flows (onboarding + check-in) go through useGuidedFlow
    // against /chat/checkin/*, and this hook is passed a null flowType for them — so
    // the old CHECKIN branch here was unreachable and pointed at a retired endpoint.
    const url = CHAT_SESSION_URL(flowSlug, userToken, flowType, hasExistingMessages);
    const eventSource = new EventSource(url);
    eventSourceRef.current = eventSource;

    eventSource.addEventListener("open", () => {
      chatLogger.debug("SSE connected");
      dispatch({ type: "SET_CONNECTION_STATUS", payload: "connected" });
      retryCountRef.current = 0;
      connectedAtRef.current = Date.now();
    });

    eventSource.addEventListener("message", async event => {
      try {
        if (!event.data) {
          return;
        }

        const data: ISSEMessageData = JSON.parse(event.data);
        await handleMessage(data);
      } catch (error) {
        chatLogger.error("Failed to parse SSE message", error);
        // A malformed frame silently drops one AI reply — the user just sees the
        // assistant not answering, so this never surfaces without a report.
        recordError(error, "useChatSession: failed to parse SSE message");
      }
    });

    eventSource.addEventListener("error", error => {
      chatLogger.error("SSE error", error);
      dispatch({ type: "SET_LOADING", payload: false });
      dispatch({ type: "SET_CONNECTION_STATUS", payload: "error" });

      if (retryCountRef.current >= MAX_SSE_RETRIES) {
        chatLogger.error("Max retries reached, giving up");
        Toast.show({
          type: "error",
          text1: "Connection Failed",
          text2: "Please check your internet connection and try again",
          position: "bottom",
        });
        // Only the terminal give-up is logged, not each retry — the SSE stream
        // does not go through the axios interceptor, so this is the one place a
        // dead chat connection becomes visible.
        track(AnalyticsEvent.CHAT_STREAM_FAILED, {
          reason: "max_retries",
          flow_type: flowType ?? undefined,
        });
        recordError(
          new Error("SSE connection failed after max retries"),
          "useChatSession: giving up on stream",
          { flow_slug: flowSlug ?? "unknown", retries: MAX_SSE_RETRIES },
        );
        retryCountRef.current = 0;
        return;
      }

      retryCountRef.current += 1;
      chatLogger.info(
        `Retrying connection (${retryCountRef.current}/${MAX_SSE_RETRIES})`,
      );

      Toast.show({
        type: "info",
        text1: "Connection lost",
        text2: "Retrying...",
        position: "bottom",
        visibilityTime: 2000,
      });

      reconnectTimeoutRef.current = setTimeout(() => {
        connect();
      }, SSE_RECONNECT_DELAY_MS);
    });
  }, [
    flowType,
    flowSlug,
    userToken,
    hasExistingMessages,
    disconnect,
    dispatch,
    handleMessage,
  ]);

  useEffect(() => {
    return () => {
      disconnect();
    };
  }, [disconnect]);

  return {
    connect,
    disconnect,
    isConnected: eventSourceRef.current !== null,
  };
};
