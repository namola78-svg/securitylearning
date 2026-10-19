import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { LearningStorageIndicator } from "@/components/learning-storage-indicator";
import { useLearningState, useLearningStorageMode } from "@/lib/learning-state";

const storageKey = "security-learning-state";

function StateProbe() {
  const [state, update] = useLearningState();
  const mode = useLearningStorageMode();
  return <>
    <output data-testid="state">{JSON.stringify(state)}</output>
    <output data-testid="mode">{mode}</output>
    <LearningStorageIndicator />
    <button type="button" onClick={() => update({
      completed: [...state.completed, "offline-question"],
      wrong: state.wrong.filter((id) => id !== "remove-this-wrong"),
      reviewed: [...state.reviewed, "offline-review"],
    })}>오프라인 상태 변경</button>
  </>;
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  localStorage.clear();
  render(<StateProbe />);
  cleanup();
  localStorage.clear();
});

describe("local learning state storage fallback", () => {
  it("keeps the current session usable and clearly reports memory mode when reads fail", () => {
    const originalGetItem = Storage.prototype.getItem;
    const failingGet = vi.spyOn(Storage.prototype, "getItem").mockImplementation(function (this: Storage, key: string) {
      if (key === storageKey) throw new Error("storage read denied");
      return originalGetItem.call(this, key);
    });

    render(<StateProbe />);
    expect(screen.getByTestId("mode").textContent).toBe("memory");
    expect(screen.getByText(/현재 탭 메모리에만 보관됩니다/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "오프라인 상태 변경" }));
    expect(screen.getByTestId("state").textContent).toContain("offline-question");

    failingGet.mockRestore();
    fireEvent(window, new StorageEvent("storage", { key: storageKey, newValue: localStorage.getItem(storageKey), storageArea: localStorage }));
    expect(screen.getByTestId("mode").textContent).toBe("local");
    expect(JSON.parse(localStorage.getItem(storageKey) ?? "{}").completed).toContain("offline-question");
  });

  it("retains offline additions and intentional removals when writes recover, then restores them on revisit", () => {
    const baseline = { completed: ["existing-question"], wrong: ["remove-this-wrong", "keep-this-wrong"], reviewed: [] };
    localStorage.setItem(storageKey, JSON.stringify(baseline));
    const originalSetItem = Storage.prototype.setItem;
    const failingSet = vi.spyOn(Storage.prototype, "setItem").mockImplementation(function (this: Storage, key: string, value: string) {
      if (key === storageKey) throw new Error("storage write denied");
      return originalSetItem.call(this, key, value);
    });

    const { unmount } = render(<StateProbe />);
    fireEvent.click(screen.getByRole("button", { name: "오프라인 상태 변경" }));
    expect(screen.getByTestId("mode").textContent).toBe("memory");
    expect(screen.getByTestId("state").textContent).toContain("offline-question");
    expect(localStorage.getItem(storageKey)).toBe(JSON.stringify(baseline));

    failingSet.mockRestore();
    fireEvent(window, new StorageEvent("storage", { key: storageKey, newValue: JSON.stringify(baseline), storageArea: localStorage }));
    const recovered = JSON.parse(localStorage.getItem(storageKey) ?? "{}") as typeof baseline;
    expect(recovered.completed).toEqual(["existing-question", "offline-question"]);
    expect(recovered.wrong).toEqual(["keep-this-wrong"]);
    expect(recovered.reviewed).toEqual(["offline-review"]);
    expect(screen.getByTestId("mode").textContent).toBe("local");

    unmount();
    render(<StateProbe />);
    expect(screen.getByTestId("state").textContent).toBe(JSON.stringify(recovered));
    expect(JSON.parse(localStorage.getItem(storageKey) ?? "{}").completed).toEqual(["existing-question", "offline-question"]);
  });
});
