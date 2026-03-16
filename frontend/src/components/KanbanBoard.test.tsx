import { render, screen, within, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, beforeEach, afterEach } from "vitest";
import { KanbanBoard } from "@/components/KanbanBoard";

const mockPush = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mockPush }),
}));

const sampleBoard = {
  user_id: 1,
  board_id: 1,
  columns: [
    {
      id: 1,
      title: "Backlog",
      position: 0,
      cards: [
        { id: 1, title: "Card One", details: "Details one", position: 0 },
        { id: 2, title: "Card Two", details: "Details two", position: 1 },
      ],
    },
    { id: 2, title: "Done", position: 1, cards: [] },
    { id: 3, title: "In Progress", position: 2, cards: [] },
    { id: 4, title: "Review", position: 3, cards: [] },
    { id: 5, title: "Discovery", position: 4, cards: [] },
  ],
};

const mockFetch = vi.fn();

const ok = (data: unknown, status = 200) =>
  Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(data) });

beforeEach(() => {
  vi.stubGlobal("fetch", mockFetch);
  mockPush.mockReset();
  mockFetch.mockReset();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("KanbanBoard", () => {
  it("shows loading then renders five columns from API", async () => {
    mockFetch.mockReturnValueOnce(ok(sampleBoard));
    render(<KanbanBoard />);
    expect(screen.getByText(/loading/i)).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.getAllByTestId(/column-/i)).toHaveLength(5)
    );
  });

  it("redirects to /login on 401", async () => {
    mockFetch.mockReturnValueOnce(ok({}, 401));
    render(<KanbanBoard />);
    await waitFor(() => expect(mockPush).toHaveBeenCalledWith("/login"));
  });

  it("shows error message when board fetch fails", async () => {
    mockFetch.mockRejectedValueOnce(new Error("network error"));
    render(<KanbanBoard />);
    await waitFor(() =>
      expect(screen.getByText(/failed to load board/i)).toBeInTheDocument()
    );
  });

  it("renames a column and calls PATCH /api/columns/:id", async () => {
    mockFetch.mockReturnValueOnce(ok(sampleBoard));
    mockFetch.mockReturnValue(ok({ id: 1, title: "New Name", position: 0 }));
    render(<KanbanBoard />);
    await waitFor(() => screen.getAllByTestId(/column-/i));

    const column = screen.getAllByTestId(/column-/i)[0];
    const input = within(column).getByLabelText("Column title");
    await userEvent.clear(input);
    await userEvent.type(input, "New Name");
    expect(input).toHaveValue("New Name");

    await waitFor(() =>
      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringMatching(/\/api\/columns\/\d+/),
        expect.objectContaining({ method: "PATCH" })
      )
    );
  });

  it("adds a card via POST /api/cards and shows it", async () => {
    mockFetch.mockReturnValueOnce(ok(sampleBoard));
    mockFetch.mockReturnValueOnce(
      ok({ id: 99, column_id: 1, title: "New card", details: "Notes", position: 2 }, 201)
    );
    render(<KanbanBoard />);
    await waitFor(() => screen.getAllByTestId(/column-/i));

    const column = screen.getAllByTestId(/column-/i)[0];
    await userEvent.click(within(column).getByRole("button", { name: /add a card/i }));
    await userEvent.type(within(column).getByPlaceholderText(/card title/i), "New card");
    await userEvent.type(within(column).getByPlaceholderText(/details/i), "Notes");
    await userEvent.click(within(column).getByRole("button", { name: /add card/i }));

    await waitFor(() =>
      expect(within(column).getByText("New card")).toBeInTheDocument()
    );
    expect(mockFetch).toHaveBeenCalledWith(
      "/api/cards",
      expect.objectContaining({ method: "POST" })
    );
  });

  it("deletes a card via DELETE /api/cards/:id and removes it from UI", async () => {
    mockFetch.mockReturnValueOnce(ok(sampleBoard));
    mockFetch.mockReturnValueOnce(Promise.resolve({ ok: true, status: 204, json: () => Promise.resolve(null) }));
    render(<KanbanBoard />);
    await waitFor(() => screen.getByText("Card One"));

    const deleteBtn = screen.getByRole("button", { name: /delete card one/i });
    await userEvent.click(deleteBtn);

    await waitFor(() =>
      expect(screen.queryByText("Card One")).not.toBeInTheDocument()
    );
    expect(mockFetch).toHaveBeenCalledWith(
      expect.stringMatching(/\/api\/cards\/\d+/),
      expect.objectContaining({ method: "DELETE" })
    );
  });
});
