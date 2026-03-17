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
  name: "My Board",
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

const sampleBoardList = [{ id: 1, name: "My Board" }];

const mockFetch = vi.fn();

const ok = (data: unknown, status = 200) =>
  Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(data) });

// Sets up mocks for the two initial fetches: /api/boards then /api/board
const setupBoardMocks = () => {
  mockFetch.mockReturnValueOnce(ok(sampleBoardList));   // GET /api/boards
  mockFetch.mockReturnValueOnce(ok(sampleBoard));        // GET /api/board
};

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
    setupBoardMocks();
    render(<KanbanBoard />);
    expect(screen.getByText(/loading/i)).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.getAllByTestId(/column-/i)).toHaveLength(5)
    );
  });

  it("redirects to /login on 401 from /api/boards", async () => {
    mockFetch.mockReturnValueOnce(ok({}, 401));
    render(<KanbanBoard />);
    await waitFor(() => expect(mockPush).toHaveBeenCalledWith("/login"));
  });

  it("shows error message when board fetch fails", async () => {
    mockFetch.mockReturnValueOnce(ok(sampleBoardList));
    mockFetch.mockRejectedValueOnce(new Error("network error"));
    render(<KanbanBoard />);
    await waitFor(() =>
      expect(screen.getByText(/failed to load board/i)).toBeInTheDocument()
    );
  });

  it("renames a column and calls PATCH /api/columns/:id", async () => {
    setupBoardMocks();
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
    setupBoardMocks();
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
    setupBoardMocks();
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

  it("opens edit modal when edit button is clicked", async () => {
    setupBoardMocks();
    render(<KanbanBoard />);
    await waitFor(() => screen.getByText("Card One"));

    const editBtn = screen.getByRole("button", { name: /edit card one/i });
    await userEvent.click(editBtn);

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /edit card/i })).toBeInTheDocument()
    );
    expect(screen.getByDisplayValue("Card One")).toBeInTheDocument();
  });

  it("saves card edits via PATCH /api/cards/:id", async () => {
    setupBoardMocks();
    mockFetch.mockReturnValueOnce(
      ok({ id: 1, column_id: 1, title: "Updated Title", details: "Updated details", position: 0 })
    );
    render(<KanbanBoard />);
    await waitFor(() => screen.getByText("Card One"));

    const editBtn = screen.getByRole("button", { name: /edit card one/i });
    await userEvent.click(editBtn);

    await waitFor(() => screen.getByRole("heading", { name: /edit card/i }));

    const titleInput = screen.getByDisplayValue("Card One");
    await userEvent.clear(titleInput);
    await userEvent.type(titleInput, "Updated Title");

    await userEvent.click(screen.getByRole("button", { name: /save changes/i }));

    await waitFor(() =>
      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringMatching(/\/api\/cards\/\d+/),
        expect.objectContaining({ method: "PATCH" })
      )
    );
  });
});
