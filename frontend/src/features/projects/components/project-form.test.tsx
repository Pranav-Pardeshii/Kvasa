import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ProjectForm } from "./project-form";

describe("ProjectForm", () => {
  it("trims input and submits an empty description as null", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockResolvedValue(undefined);

    render(<ProjectForm submitLabel="Create project" onSubmit={onSubmit} />);

    await user.type(screen.getByLabelText("Project name"), "  Starter project  ");
    await user.type(screen.getByLabelText(/Description/), "   ");
    await user.click(screen.getByRole("button", { name: "Create project" }));

    expect(onSubmit).toHaveBeenCalledWith({
      name: "Starter project",
      description: null,
    });
  });

  it("does not submit a whitespace-only project name", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();

    render(<ProjectForm submitLabel="Create project" onSubmit={onSubmit} />);

    await user.type(screen.getByLabelText("Project name"), "   ");
    await user.click(screen.getByRole("button", { name: "Create project" }));

    expect(onSubmit).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent("Enter a project name.");
  });

  it("renders an API error and disables submission while saving", () => {
    const onSubmit = vi.fn();

    render(
      <ProjectForm
        submitLabel="Save changes"
        onSubmit={onSubmit}
        busy
        error="The project could not be saved."
      />,
    );

    expect(screen.getByRole("alert")).toHaveTextContent("The project could not be saved.");
    expect(screen.getByRole("button", { name: "Saving…" })).toBeDisabled();
  });
});
