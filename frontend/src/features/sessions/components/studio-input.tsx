import { useEffect, useRef, useState } from "react";
import { AlertCircle, Check, Loader2, Mic, Radio, Send, X } from "lucide-react";

interface StudioInputProps {
  busy?: boolean;
  onSendText: (content: string) => Promise<void>;
  onSendVoice: (audioBlob: Blob) => Promise<void>;
}

export function StudioInput({ busy = false, onSendText, onSendVoice }: StudioInputProps) {
  const [text, setText] = useState("");
  const [isRecording, setIsRecording] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [audioError, setAudioError] = useState<string | null>(null);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
      if (mediaRecorderRef.current) {
        try {
          if (mediaRecorderRef.current.state === "recording") {
            mediaRecorderRef.current.stop();
          }
        } catch {
          // ignore
        }
        try {
          mediaRecorderRef.current.stream?.getTracks().forEach((track) => track.stop());
        } catch {
          // ignore
        }
      }
    };
  }, []);

  const handleTextSubmit = async () => {
    const trimmed = text.trim();
    if (!trimmed || busy || isRecording) {
      return;
    }
    setText("");
    try {
      await onSendText(trimmed);
    } catch {
      // Preserve user's text on failed requests
      setText(trimmed);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void handleTextSubmit();
    }
  };

  const startRecording = async () => {
    setAudioError(null);
    if (!navigator.mediaDevices?.getUserMedia) {
      setAudioError("Microphone access is not supported by your browser.");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      audioChunksRef.current = [];
      const recorder = new MediaRecorder(stream);
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      recorder.start();
      setIsRecording(true);
      setRecordingSeconds(0);

      timerRef.current = window.setInterval(() => {
        setRecordingSeconds((prev) => prev + 1);
      }, 1000);
    } catch (err: unknown) {
      const errorMsg =
        err instanceof Error
          ? err.message
          : "Could not access microphone. Please check permissions.";
      setAudioError(errorMsg);
      setIsRecording(false);
    }
  };

  const stopAndSendRecording = () => {
    const recorder = mediaRecorderRef.current;
    if (!recorder) {
      return;
    }

    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }

    recorder.onstop = async () => {
      const mimeType = recorder.mimeType || "audio/webm";
      const audioBlob = new Blob(audioChunksRef.current, { type: mimeType });
      recorder.stream.getTracks().forEach((track) => track.stop());
      mediaRecorderRef.current = null;
      setIsRecording(false);
      setRecordingSeconds(0);

      if (audioBlob.size > 0) {
        await onSendVoice(audioBlob);
      }
    };

    recorder.stop();
  };

  const cancelRecording = () => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (mediaRecorderRef.current) {
      mediaRecorderRef.current.stream.getTracks().forEach((track) => track.stop());
      mediaRecorderRef.current = null;
    }
    setIsRecording(false);
    setRecordingSeconds(0);
    audioChunksRef.current = [];
  };

  const formatTimer = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  };

  return (
    <div className="space-y-3 font-sans">
      {audioError && (
        <div
          className="flex items-center justify-between p-3 bg-[var(--oil-sienna-wash)] border border-[var(--oil-sienna-border)] rounded-xl text-[var(--oil-sienna)] text-xs font-mono"
          role="alert"
        >
          <div className="flex items-center gap-2">
            <AlertCircle className="w-3.5 h-3.5 shrink-0" />
            <span>{audioError}</span>
          </div>
          <button
            type="button"
            onClick={() => setAudioError(null)}
            className="hover:opacity-75"
            aria-label="Dismiss audio error"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Single-Border Composer Pad */}
      <div
        className={`sketch-box p-3.5 transition-colors space-y-2 ${
          isRecording ? "border-[var(--oil-voice)]" : "focus-within:border-[var(--oil-primary)]"
        }`}
      >
        {isRecording ? (
          <div className="flex flex-wrap items-center justify-between gap-2 p-1.5">
            <div className="flex items-center gap-3">
              <span className="relative flex h-3.5 w-3.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[var(--oil-voice)] opacity-75" />
                <span className="relative inline-flex rounded-full h-3.5 w-3.5 bg-[var(--oil-voice)]" />
              </span>
              <span className="text-xs font-mono text-[var(--ink-primary)] flex items-center gap-2">
                <Radio className="w-3.5 h-3.5 text-[var(--oil-voice)] animate-pulse" />
                <span>Recording audio... ({formatTimer(recordingSeconds)})</span>
              </span>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={cancelRecording}
                className="btn-ink text-xs py-1.5 px-3"
                aria-label="Cancel voice recording"
              >
                <X className="w-3.5 h-3.5" />
                <span>Cancel</span>
              </button>

              <button
                type="button"
                onClick={stopAndSendRecording}
                className="btn-brush text-xs py-1.5 px-3.5"
                aria-label="Finish and send voice recording"
              >
                <Check className="w-3.5 h-3.5" />
                <span>Send Voice Turn</span>
              </button>
            </div>
          </div>
        ) : (
          <>
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={handleKeyDown}
              disabled={busy}
              placeholder="Explain this concept in plain English. Avoid buzzwords and explain how it actually works..."
              rows={3}
              className="w-full bg-transparent text-[var(--ink-primary)] placeholder:text-[var(--ink-muted)] font-serif text-[16px] leading-relaxed px-2 py-1.5 border-0 focus:outline-none focus:ring-0 resize-none"
              aria-label="Teacher explanation input"
            />

            <div className="flex items-center justify-between pt-2 border-t border-dashed border-[var(--border-hairline)]">
              <span className="text-[11px] text-[var(--ink-muted)] font-mono hidden sm:inline">
                Press{" "}
                <kbd className="px-1.5 py-0.5 bg-[var(--surface-well)] border border-[var(--border-faint)] rounded text-[var(--ink-secondary)]">
                  Enter
                </kbd>{" "}
                to send,{" "}
                <kbd className="px-1.5 py-0.5 bg-[var(--surface-well)] border border-[var(--border-faint)] rounded text-[var(--ink-secondary)]">
                  Shift+Enter
                </kbd>{" "}
                for newline
              </span>

              <div className="flex items-center gap-2 ml-auto">
                <button
                  type="button"
                  onClick={startRecording}
                  disabled={busy}
                  className="btn-ink text-sm py-1.5 px-3"
                  aria-label="Record voice explanation"
                >
                  <Mic className="w-3.5 h-3.5 text-[var(--oil-primary)]" />
                  <span>Voice</span>
                </button>

                <button
                  type="button"
                  onClick={() => void handleTextSubmit()}
                  disabled={busy || !text.trim()}
                  className="btn-brush text-sm py-1.5 px-4"
                  aria-label="Submit teaching explanation"
                >
                  {busy ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      <span>Sending...</span>
                    </>
                  ) : (
                    <>
                      <Send className="w-3.5 h-3.5" />
                      <span>Explain</span>
                    </>
                  )}
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
