import { useState, type FormEvent } from "react";

import type { ProjectInput } from "../api/projects-api";

type ProjectFormProps = {
  initialValue?: ProjectInput;
  submitLabel: string;
  busy?: boolean;
  error?: string | null;
  resetOnSubmit?: boolean;
  onSubmit: (value: ProjectInput) => Promise<void> | void;
  onCancel?: () => void;
};

export function ProjectForm({
  initialValue,
  submitLabel,
  busy = false,
  error,
  resetOnSubmit = false,
  onSubmit,
  onCancel,
}: ProjectFormProps) {
  const [name, setName] = useState(initialValue?.name ?? "");
  const [description, setDescription] = useState(initialValue?.description ?? "");
  const [localError, setLocalError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const normalizedName = name.trim();
    if (!normalizedName) {
      setLocalError("Enter a project name.");
      return;
    }

    setLocalError(null);
    try {
      await onSubmit({
        name: normalizedName,
        description: description.trim() || null,
      });
      if (resetOnSubmit) {
        setName("");
        setDescription("");
      }
    } catch (cause) {
      if (!error) {
        setLocalError(cause instanceof Error ? cause.message : "The project could not be saved.");
      }
    }
  }

  const displayedError = localError || error;

  return (
    <form className="project-form" onSubmit={handleSubmit}>
      <label>
        Project name
        <input
          autoComplete="off"
          maxLength={120}
          value={name}
          onChange={(event) => setName(event.target.value)}
          placeholder="e.g. Research workspace"
          required
        />
      </label>
      <label>
        Description <span className="optional-label">Optional</span>
        <textarea
          maxLength={500}
          rows={2}
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          placeholder="What is this project for?"
        />
      </label>
      {displayedError && (
        <p className="form-error" role="alert">
          {displayedError}
        </p>
      )}
      <div className="form-actions">
        {onCancel && (
          <button className="button button-secondary" type="button" onClick={onCancel}>
            Cancel
          </button>
        )}
        <button className="button button-primary" type="submit" disabled={busy}>
          {busy ? "Saving…" : submitLabel}
        </button>
      </div>
    </form>
  );
}
