import { useEffect, useRef, useState } from "react";
import { AlertCircle, Check, Loader2, Mic, Send, X } from "lucide-react";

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
      if (mediaRecorderRef.current && mediaRecorderRef.current.state === "recording") {
        mediaRecorderRef.current.stop();
      }
    };
  }, []);

  const handleTextSubmit = async () => {
    const trimmed = text.trim();
    if (!trimmed || busy || isRecording) {
      return;
    }
    setText("");
    await onSendText(trimmed);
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
    <div className="space-y-2">
      {audioError && (
        <div
          className="flex items-center justify-between p-2.5 bg-rose-950/80 border border-rose-800/80 rounded-lg text-rose-200 text-xs"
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

      <div className="p-3 bg-[#111827] border border-slate-800 rounded-2xl shadow-lg space-y-3">
        {isRecording ? (
          /* Live Voice Recording UI */
          <div className="flex items-center justify-between p-3 bg-slate-900 border border-slate-800 rounded-xl">
            <div className="flex items-center gap-3">
              <span className="relative flex h-3 w-3">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-rose-400 opacity-75" />
                <span className="relative inline-flex rounded-full h-3 w-3 bg-rose-500" />
              </span>
              <span className="text-xs font-mono text-slate-300">
                Recording audio... ({formatTimer(recordingSeconds)})
              </span>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={cancelRecording}
                className="flex items-center gap-1 px-3 py-1.5 text-xs text-slate-400 hover:text-white border border-slate-700 rounded-lg transition-colors"
                aria-label="Cancel voice recording"
              >
                <X className="w-3.5 h-3.5" />
                <span>Cancel</span>
              </button>

              <button
                type="button"
                onClick={stopAndSendRecording}
                className="flex items-center gap-1.5 px-3.5 py-1.5 text-xs font-medium bg-blue-600 hover:bg-blue-500 text-white rounded-lg shadow transition-colors"
                aria-label="Finish and send voice recording"
              >
                <Check className="w-3.5 h-3.5" />
                <span>Send Voice Turn</span>
              </button>
            </div>
          </div>
        ) : (
          /* Text Explanation Input */
          <div className="space-y-2">
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={handleKeyDown}
              disabled={busy}
              placeholder="Explain this concept in plain English. Avoid buzzwords and explain how it actually works..."
              rows={3}
              className="w-full bg-[#0E131F] text-slate-200 placeholder-slate-500 text-sm p-3 rounded-xl border border-slate-800 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 resize-none transition-colors"
              aria-label="Teacher explanation input"
            />

            <div className="flex items-center justify-between pt-1">
              <span className="text-[11px] text-slate-500">
                Press{" "}
                <kbd className="px-1 py-0.5 bg-slate-800 rounded text-slate-400 font-mono">
                  Enter
                </kbd>{" "}
                to send,{" "}
                <kbd className="px-1 py-0.5 bg-slate-800 rounded text-slate-400 font-mono">
                  Shift+Enter
                </kbd>{" "}
                for newline
              </span>

              <div className="flex items-center gap-2">
                {/* Voice Push-to-Talk Button */}
                <button
                  type="button"
                  onClick={startRecording}
                  disabled={busy}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white border border-slate-700 rounded-lg transition-colors disabled:opacity-50"
                  aria-label="Record voice explanation"
                >
                  <Mic className="w-3.5 h-3.5 text-purple-400" />
                  <span>Voice Record</span>
                </button>

                {/* Submit Text Button */}
                <button
                  type="button"
                  onClick={() => void handleTextSubmit()}
                  disabled={busy || !text.trim()}
                  className="flex items-center gap-1.5 px-4 py-1.5 text-xs font-medium bg-blue-600 hover:bg-blue-500 text-white rounded-lg transition-colors disabled:opacity-50 disabled:hover:bg-blue-600"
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
          </div>
        )}
      </div>
    </div>
  );
}
