import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import { AiSidebar } from "@/components/AiSidebar";

const noop = vi.fn().mockResolvedValue({ answer: "" });

describe("AiSidebar", () => {
  beforeEach(() => {
    noop.mockReset();
  });

  it("renders input and disabled send button when empty", () => {
    render(<AiSidebar onSend={noop} />);
    expect(screen.getByLabelText("Chat message")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /send message/i })).toBeDisabled();
  });

  it("enables send button when input has text", async () => {
    render(<AiSidebar onSend={noop} />);
    await userEvent.type(screen.getByLabelText("Chat message"), "Hello");
    expect(screen.getByRole("button", { name: /send message/i })).toBeEnabled();
  });

  it("appends user message and clears input on send", async () => {
    noop.mockResolvedValue({ answer: "Hi there!" });
    render(<AiSidebar onSend={noop} />);
    await userEvent.type(screen.getByLabelText("Chat message"), "Hello AI");
    await userEvent.click(screen.getByRole("button", { name: /send message/i }));
    expect(screen.getByText("Hello AI")).toBeInTheDocument();
    expect(screen.getByLabelText("Chat message")).toHaveValue("");
  });

  it("shows AI response after onSend resolves", async () => {
    noop.mockResolvedValue({ answer: "The answer is 42." });
    render(<AiSidebar onSend={noop} />);
    await userEvent.type(screen.getByLabelText("Chat message"), "What is the answer?");
    await userEvent.click(screen.getByRole("button", { name: /send message/i }));
    await waitFor(() =>
      expect(screen.getByText("The answer is 42.")).toBeInTheDocument()
    );
  });

  it("shows loading indicator while waiting", async () => {
    let resolve: (v: { answer: string }) => void;
    noop.mockReturnValue(new Promise((r) => { resolve = r; }));
    render(<AiSidebar onSend={noop} />);
    await userEvent.type(screen.getByLabelText("Chat message"), "hi");
    await userEvent.click(screen.getByRole("button", { name: /send message/i }));
    expect(screen.getByLabelText("AI thinking")).toBeInTheDocument();
    resolve!({ answer: "done" });
    await waitFor(() =>
      expect(screen.queryByLabelText("AI thinking")).not.toBeInTheDocument()
    );
  });

  it("shows error text when onSend returns error", async () => {
    noop.mockResolvedValue({ answer: "", error: "AI request failed. Please try again." });
    render(<AiSidebar onSend={noop} />);
    await userEvent.type(screen.getByLabelText("Chat message"), "fail");
    await userEvent.click(screen.getByRole("button", { name: /send message/i }));
    await waitFor(() =>
      expect(screen.getByText("AI request failed. Please try again.")).toBeInTheDocument()
    );
  });

  it("sends on Enter key and not on Shift+Enter", async () => {
    noop.mockResolvedValue({ answer: "ok" });
    render(<AiSidebar onSend={noop} />);
    const input = screen.getByLabelText("Chat message");
    await userEvent.type(input, "Hello{shift>}{enter}{/shift}");
    expect(noop).not.toHaveBeenCalled();
    await userEvent.type(input, "{enter}");
    expect(noop).toHaveBeenCalledWith("Hello");
  });

  it("disables input and button while loading", async () => {
    noop.mockReturnValue(new Promise(() => {})); // never resolves
    render(<AiSidebar onSend={noop} />);
    await userEvent.type(screen.getByLabelText("Chat message"), "hi");
    await userEvent.click(screen.getByRole("button", { name: /send message/i }));
    expect(screen.getByLabelText("Chat message")).toBeDisabled();
    expect(screen.getByRole("button", { name: /send message/i })).toBeDisabled();
  });

  it("calls onSend with the correct message text", async () => {
    noop.mockResolvedValue({ answer: "got it" });
    render(<AiSidebar onSend={noop} />);
    await userEvent.type(screen.getByLabelText("Chat message"), "Move card to Done");
    await userEvent.click(screen.getByRole("button", { name: /send message/i }));
    expect(noop).toHaveBeenCalledWith("Move card to Done");
  });
});
