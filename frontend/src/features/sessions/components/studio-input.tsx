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
          className="flex items-center justify-between p-3 bg-rose-950/40 border border-rose-800 rounded-xl text-rose-300 text-xs font-mono"
          role="alert"
        >
          <div className="flex items-center gap-2">
            <AlertCircle className="w-3.5 h-3.5 text-rose-400" />
            <span>{audioError}</span>
          </div>
          <button
            type="button"
            onClick={() => setAudioError(null)}
            className="text-rose-400 hover:text-white"
            aria-label="Dismiss audio error"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Floating Single-Border Composer Dock: The dock IS the container */}
      <div
        className={`bg-[#121215] border rounded-2xl p-3 shadow-xl transition-colors space-y-2 ${
          isRecording ? "border-[#EF4444]/80" : "border-[#27272A] focus-within:border-[#10B981]/60"
        }`}
      >
        {isRecording ? (
          /* Live Voice Recording UI inside dock */
          <div className="flex items-center justify-between p-1.5">
            <div className="flex items-center gap-3">
              <span className="relative flex h-3.5 w-3.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#EF4444] opacity-75" />
                <span className="relative inline-flex rounded-full h-3.5 w-3.5 bg-[#EF4444]" />
              </span>
              <span className="text-xs font-mono text-[#FAFAFA] flex items-center gap-2">
                <Radio className="w-3.5 h-3.5 text-[#EF4444] animate-pulse" />
                <span>Recording audio... ({formatTimer(recordingSeconds)})</span>
              </span>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={cancelRecording}
                className="flex items-center gap-1 px-3 py-1.5 text-xs text-[#A1A1AA] hover:text-[#FAFAFA] border border-[#27272A] hover:bg-[#27272A] rounded-xl transition-colors"
                aria-label="Cancel voice recording"
              >
                <X className="w-3.5 h-3.5" />
                <span>Cancel</span>
              </button>

              <button
                type="button"
                onClick={stopAndSendRecording}
                className="flex items-center gap-1.5 px-3.5 py-1.5 text-xs font-semibold bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl shadow transition-colors active:scale-[0.98]"
                aria-label="Finish and send voice recording"
              >
                <Check className="w-3.5 h-3.5" />
                <span>Send Voice Turn</span>
              </button>
            </div>
          </div>
        ) : (
          /* Text Explanation Input with borderless transparent textarea */
          <>
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={handleKeyDown}
              disabled={busy}
              placeholder="Explain this concept in plain English. Avoid buzzwords and explain how it actually works..."
              rows={3}
              className="w-full bg-transparent text-[#FAFAFA] placeholder:text-[#71717A] text-sm px-2 py-1.5 border-0 focus:outline-none focus:ring-0 resize-none font-sans"
              aria-label="Teacher explanation input"
            />

            <div className="flex items-center justify-between pt-1 border-t border-[#18181B]">
              <span className="text-[11px] text-[#71717A] font-mono hidden sm:inline">
                Press{" "}
                <kbd className="px-1.5 py-0.5 bg-[#18181B] border border-[#27272A] rounded text-[#A1A1AA]">
                  Enter
                </kbd>{" "}
                to send,{" "}
                <kbd className="px-1.5 py-0.5 bg-[#18181B] border border-[#27272A] rounded text-[#A1A1AA]">
                  Shift+Enter
                </kbd>{" "}
                for newline
              </span>

              <div className="flex items-center gap-2">
                {/* Voice Record Button */}
                <button
                  type="button"
                  onClick={startRecording}
                  disabled={busy}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-[#18181B] hover:bg-[#27272A] border border-[#27272A] text-[#FAFAFA] rounded-xl transition-colors disabled:opacity-50"
                  aria-label="Record voice explanation"
                >
                  <Mic className="w-3.5 h-3.5 text-[#10B981]" />
                  <span>Voice</span>
                </button>

                {/* Submit Text Button */}
                <button
                  type="button"
                  onClick={() => void handleTextSubmit()}
                  disabled={busy || !text.trim()}
                  className="flex items-center gap-1.5 px-4 py-1.5 text-xs font-semibold bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl transition-colors disabled:opacity-40 disabled:hover:bg-[#10B981] active:scale-[0.98]"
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
